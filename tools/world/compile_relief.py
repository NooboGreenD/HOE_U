"""Rebuild the portable East relief draft. python compile_relief.py geo output-directory
Requires numpy, scipy, Pillow on the authoring machine. No legacy terrain, rail or PCG input.
"""
from pathlib import Path
import json, hashlib, sys, zlib
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw

def digest(data):
    return hashlib.sha256(data).hexdigest()

def require(test,code):
    if not test: raise ValueError(code)

def hermite(t):
    t = np.clip(t,0,1)
    return t*t*(3-2*t)

def build(geo,out):
    config=Path(__file__).with_name('east_relief.json')
    src=json.loads(config.read_text(encoding='utf-8'))
    atlas=json.loads((geo/'regions.json').read_text(encoding='utf-8'))
    def grid(name):
        raw=zlib.decompress((geo/(name+'.u8.z')).read_bytes())
        spec=atlas['rasters'][name]
        require(digest(raw)==spec['sha256'] and spec['step_cm']==1600,name)
        return np.frombuffer(raw,'u1').reshape(spec['height'],spec['width'])
    owner=grid('ownership')
    guard=grid('e09_guard')==1
    require(guard[owner==9].all() and guard.sum()==856472 and owner.shape==(4537,4285),'guard')
    sea=atlas['sea_z_cm']
    require(sea==-4500 and src['profiles_base_roughness_m'][9]==[0,0],'protected')
    pixels=atlas['cm_per_px'][0]/atlas['cm_per_px'][1]
    origin=np.array(atlas['origin_cm'])/pixels+atlas['anchor_px']
    # Construct one continuous surface, including offshore bathymetry. Never blur final survey heights.
    rng=np.random.default_rng(src['seed'])
    def noise(s):
        shape=tuple((d-1)//s+2 for d in owner.shape)
        coarse=rng.standard_normal(shape,dtype=np.float32)
        return nd.zoom(coarse,tuple(n/d for n,d in zip(owner.shape,shape)),order=3)
    def blend(col):
        values=np.array(src['profiles_base_roughness_m'],dtype='f')[:,col]
        m=owner[::4,::4]
        w=nd.gaussian_filter(((m>0)&(m!=9)).astype('f'),8)
        f=nd.gaussian_filter(values[m],8)/np.maximum(w,0.0001)
        return nd.zoom(f,tuple(n/d for n,d in zip(owner.shape,f.shape)),order=3)
    base=blend(0)
    rough=blend(1)
    broad=noise(65)
    fine=noise(19)
    z=base+rough*(0.6*broad+0.27*fine+0.105*noise(6)+0.031*noise(2))
    np.maximum(z,3,out=z)
    def feature(i,pts,radius,fill=False):
        at=atlas['regions']['E%02d'%i]['offset_px']
        pts=(np.array(pts)+at+0.5-origin)*(pixels/1600)
        px,py=np.rint(pts).astype(int).T
        pad=int(radius/16)+4
        x,y=max(0,px.min()-pad),max(0,py.min()-pad)
        region=np.s_[y:py.max()+pad+1,x:px.max()+pad+1]
        h,w=owner[region].shape
        m=Image.new('L',(w,h))
        draw=ImageDraw.Draw(m)
        op=draw.polygon if fill else draw.line
        op(list(zip((px-x).tolist(),(py-y).tolist())),fill=1)
        mask=np.asarray(m)>0
        require((owner[region][mask]==i).mean()>=0.98, 'feature off map: %s'%i)
        dist=nd.distance_transform_edt(~mask).astype('f')*16
        if fill:dist-=nd.distance_transform_edt(mask).astype('f')*16
        return region,dist
    # Taper the ends of the traces in world space. Province IDs never split a ridge or channel.
    crests=np.zeros_like(z)
    for i,peak,width,points in src['crests']:
        region,d=feature(i,points,3*width)
        mass=peak*np.exp(-1.6*(d/width)**1.39)
        crests[region]=np.maximum(crests[region],mass)
    z+=nd.gaussian_filter(crests,2.1)*np.clip(1+0.105*broad+0.043*fine+0.008*noise(5),0.72,1.31)
    del crests,base,rough,broad,fine
    for i,width,depth,points in src['valleys']:
        region,d=feature(i,points,3*width)
        z[region]*=1-depth*np.exp(-1.3*(d/width)**1.68)
    for p in src['rift']:
        region,d=feature(13,p,900)
        z[region]+=18*np.exp(-((d-206)/105)**2)-89*np.exp(-(d/118)**2)
    for x,y,r in src['impact_centers_px']:
        radius=r*pixels/100
        region,d=feature(12,[(x,y),(x,y)],radius*2.5)
        z[region]+=0.043*radius*np.exp(-((d-radius)/(.24*radius))**2)-.102*radius*np.exp(-(d/(radius*.68))**2)
    for p,shelf in zip(src['lake_masks'],[63,83,93]):
        region,d=feature(6,p,430,True)
        a=hermite((d-16)/360)
        z[region]=z[region]*a+(1-a)*(shelf+np.clip(d*.14,-21,6))
    z=nd.gaussian_filter(z,1.45)
    # Continuous shoreline tied to the same vertex masks as the district assignment.
    on=owner>0
    dist=nd.distance_transform_edt(on).astype('f')*16-8
    water=nd.distance_transform_edt(~on).astype('f')*16-8
    beach=(1-np.exp(-np.maximum(dist,0)/150))*12
    z=np.maximum(z,0.5)
    inland=hermite(dist/365)
    amplitude=beach+(z-12)*inland
    cap=np.maximum(.35,dist*.7)
    a=np.maximum(amplitude,.35)
    z=a/(1.0+(a/cap)**4)**0.25
    z=np.where(on,np.maximum(z,0.35),-41*(1-np.exp(-water/320)))
    # Limit slopes of the new surface before inserting measured vertices.
    # An eight-neighbour lower envelope retains the datum at river beds and the coastline.
    high=np.nonzero(np.maximum(abs(z[1:,1:]-z[:-1,1:]),abs(z[1:,1:]-z[1:,:-1]))>11)
    print('Steep cells before grade pass',len(high[0]),flush=True)
    for k in range(160):
        too_high=nd.minimum_filter(z,size=3)+11.4
        changes=z>too_high
        if not changes.any():break
        z[changes]=too_high[changes]
    else: raise ValueError('grade convergence')
    print('Grade passes',k,flush=True)
    zz=np.rint(z*100+sea).astype('<i4')
    require(np.isfinite(z).all() and np.all(zz[on]>sea) and np.all(zz[~on]<sea),'sea')
    del z,dist,water,beach
    info={'schema':'hoe.east.relief.1','source_sha256':digest(config.read_bytes()),
          'xy_sha256':digest((geo/'regions.json').read_bytes()),'width':4285,'height':4537,
          'origin_cm':atlas['origin_cm'],'step_cm':1600,'sea_z_cm':sea,'protected':int(guard.sum()),
          'profiles_m_above_sea':{},'border_cm_per_step':{},'blobs':{}}
    for i in range(1,16):
        if i==9:continue
        row=zz[(owner==i)&~guard]
        require(len(row)==atlas['regions']['E%02d'%i]['editable_vertices'],'region')
        info['profiles_m_above_sea']['E%02d'%i]={'n':len(row),'min':float((row.min()-sea)/100),
            'median':float((np.median(row)-sea)/100),'max':float((row.max()-sea)/100)}
    def edges(a,b,c,d):
        k=(a!=b)&(a!=0)&(b!=0)&(a!=9)&(b!=9)
        for i,j,delta in zip(a[k],b[k],abs(c[k]-d[k])):
            key='E%02d/E%02d'%(min(i,j),max(i,j))
            info['border_cm_per_step'][key]=max(info['border_cm_per_step'].get(key,0),int(delta))
    edges(owner[:-1],owner[1:],zz[:-1],zz[1:])
    edges(owner[:,:-1],owner[:,1:],zz[:,:-1],zz[:,1:])
    require(set(info['border_cm_per_step'])=={k for k in atlas['border_edges_px'] if 'E09' not in k},'lost border')
    print(info["border_cm_per_step"],flush=True)
    require(max(info['border_cm_per_step'].values())<1600,'excessive internal slope')
    # Serialize E09 as a hole in the elevation field. Its outer transition band uses the
    # measured boundary condition, resolved by join_survey.py on the UE workstation.
    zz[guard]=0
    out.mkdir(exist_ok=False,parents=True)
    def write(name,b):
        data=zlib.compress(b,7)
        (out/name).write_bytes(data)
        require(zlib.decompress(data)==b,'compression')
        info['blobs'][name]=dict(bytes=len(b),sha256=digest(b))
    delta=np.diff(zz.ravel(),n=2,prepend=np.zeros(2,dtype='<i4'))
    require(np.array_equal(np.cumsum(np.cumsum(delta)),zz.ravel()),'residual')
    write('elevation_delta2.i32le.z',delta.astype('<i4').tobytes())
    info['base_sha256']=digest(zz.tobytes())
    nearest=nd.distance_transform_edt(~guard,return_distances=False,return_indices=True)
    iy,ix=np.nonzero(nd.binary_dilation(guard,iterations=46)&~guard)
    near_y,near_x=nearest[:,iy,ix]
    distance=np.hypot(iy-near_y,ix-near_x)
    pick=distance<=32
    band=np.stack([(iy*4285+ix)[pick],(near_y*4285+near_x)[pick],np.rint(distance[pick]*256)],axis=1).astype('<u4')
    info['band_count']=len(band)
    write('transition.u32le.z',band.tobytes())
    (out/'terrain.json').write_text(json.dumps(info,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('14 provinces, max internal cross-border rise cm per 16 m',max(info['border_cm_per_step'].values()),'transition vertices',len(band))

if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))
