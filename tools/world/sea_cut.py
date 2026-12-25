"""Slice the saved Province_West surfaces at sea level. Requires numpy, shapely >=2.1."""
import json
import struct
from pathlib import Path
import numpy as np
import shapely as geo

saved=Path(__file__).resolve().parents[2]/'HOE/Saved'
out=saved/'Sea'
origin=np.array([3500000.,-1200000.])
radius=10000000.
level=-4500.

def eastern():
    # Reassemble the shared lattice, including the submerged skirts at province seams.
    src=saved/'EastSurface'
    rows=json.loads((src/'surface.json').read_text())
    assert len(rows)==15
    z=np.full((1326,1201),-7000.,dtype=np.float32)
    step=2.5924/4*100000/24
    x=(np.arange(1201,dtype='f')*2+1459)*step
    y=(np.arange(1326,dtype='f')*2-1758)*step
    for r in rows:
        v=np.fromfile(src/(r['code']+'.bin'),'<f4',count=r['vertices']*9).reshape(-1,9)
        i=np.rint(((v[:,0]+r['x'])/step-1459)/2).astype(int)
        j=np.rint(((v[:,1]+r['y'])/step+1758)/2).astype(int)
        assert np.max(abs(x[i]-v[:,0]-r['x']))<2 and np.max(abs(y[j]-v[:,1]-r['y']))<2
        z[j,i]=v[:,2]
    return x,y,z

def landscape(name):
    with (out/(name+'.raw')).open('rb') as f:
        w,h,x,y,dx,dy,z,dz=struct.unpack('<ii6d',f.read(56))
        heights=np.fromfile(f,'<u2').reshape(h,w)
    return x+np.arange(w)*dx,y+np.arange(h)*dy,heights.astype('f')*dz+z

def coast(name,grid):
    x,y,z=grid
    # Clip only cells crossing the shoreline. The diagonal is NW to SE.
    dry=z>level
    if dry[0].any() or dry[-1].any() or dry[:,0].any() or dry[:,-1].any():
        # Some eastern cliffs are trimmed by the outer mesh boundary itself.
        x=np.r_[float(x[0])-1,x,float(x[-1])+1]
        y=np.r_[float(y[0])-1,y,float(y[-1])+1]
        z=np.pad(z,1,constant_values=level-100)
        dry=z>level
    a,b,c,d=dry[:-1,:-1],dry[1:,:-1],dry[1:,1:],dry[:-1,1:]
    j,i=np.nonzero((a!=b)|(a!=c)|(a!=d))
    k=np.stack([j,j+1,j+1,j],axis=-1)[:,[0,1,2,2,3,0]].reshape(-1,3)
    l=np.stack([i,i,i+1,i+1],axis=-1)[:,[0,1,2,2,3,0]].reshape(-1,3)
    t=np.stack([x[l],y[k],z[k,l]-level],axis=-1)
    # A consistent tie break for vertices exactly at sea level.
    t[:,:,2]=np.where(t[:,:,2]==0,-.005,t[:,:,2])
    r,s=np.nonzero((t[:,:,2]>0)!=(np.roll(t[:,:,2],1,axis=1)>0))
    p,q=t[r,s],t[r,s-1]
    seg=np.round((p[:,:2]*q[:,2:]-q[:,:2]*p[:,2:])/(q[:,2:]-p[:,2:]),3).reshape(-1,2,2)
    land=geo.build_area(geo.node(geo.multilinestrings(seg)))
    # Inland basins and lakes have their own water. Keep only the outer coasts.
    land=geo.union_all([geo.Polygon(p.exterior) for p in geo.get_parts(land)])
    print(name,len(seg),land.area/1e10,land.bounds,flush=True)
    assert land.area>1e8 and land.is_valid
    return land

def cut():
    land=geo.union_all([coast('east',eastern()),coast('west',landscape('Landscape')),coast('isles',landscape('Landscape_Isles'))])
    # Keep errors below a footstep. Snap both the physics and mesh outlines to
    # the same local float positions that the static mesh stores.
    land=geo.simplify(land,10,preserve_topology=True)
    land=geo.transform(land,lambda a:(a-origin).astype('f').astype('d')+origin)
    land=geo.set_precision(geo.make_valid(land),1)
    sea=geo.box(*(origin-radius),*(origin+radius)).difference(land)
    assert sea.geom_type=='Polygon' and sea.is_valid and len(sea.interiors)>=3
    assert sea.contains(geo.Point(-496877,995104)) and not sea.contains(geo.Point(0,0))
    rings=[np.array(r.coords) for r in sea.interiors]
    edges=np.vstack([np.stack([r[:-1],r[1:]],axis=1) for r in rings])
    # Subdivide before triangulation to avoid very long slivers across the strait.
    tris=[]
    for i in range(-10,10):
        for j in range(-10,10):
            x,y=origin+np.array([i,j])*1e6
            region=geo.box(x,y,x+1e6,y+1e6).intersection(sea)
            if not region.area:continue
            part=geo.constrained_delaunay_triangles(region)
            tris.append(geo.get_coordinates(part).reshape(-1,4,2)[:,:3])
    tris=np.vstack(tris)-origin
    u,v=tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]
    areas=u[:,0]*v[:,1]-v[:,0]*u[:,1]
    assert abs(abs(areas).sum()*.5-sea.area)<1.e3 and (areas!=0).all()
    tris[areas>0]=tris[areas>0,::-1]
    verts,idx=np.unique(tris.reshape(-1,2),axis=0,return_inverse=True)
    verts.astype('<f4').tofile(out/'verts.bin')
    idx.astype('<i4').tofile(out/'faces.bin')
    edges.astype('<f8').tofile(out/'edges.bin')
    print('SEA READY',len(rings),len(edges),len(verts),len(tris),sea.area/1e10)

if __name__=='__main__':cut()
