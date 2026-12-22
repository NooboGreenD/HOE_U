"""Test the actual bank triangles against all W05 flow axes. Keep the shoreline off junctions."""
from w05_basin import *
channels=json.loads((D/'drainage.json').read_text())['channels']
streams=[]
for i,p in enumerate(rr+[np.array(c['line']) for c in channels]):
    p=along(p,95)
    streams.append(np.c_[p[:,:3],np.full(len(p),i),np.full(len(p),747) if i<37 else np.clip(p[:,3]*.66,349,735)])
points=np.vstack(streams)
tree=cKDTree(points[:,:2])
def overlaps(q):
    xy=q[:,:,:2]
    mid=xy.mean(axis=1)
    rad=np.max(np.linalg.norm(xy-mid[:,None],axis=-1),axis=1)
    candidates=tree.query_ball_point(mid,rad+.01)
    count=np.array([len(v) for v in candidates])
    face=np.repeat(np.arange(len(q)),count)
    idx=np.array([j for v in candidates for j in v],int)
    a,b,c=np.moveaxis(xy[face],1,0)
    def cross(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    det=cross(b-a,c-a)
    ptr=points[idx,:2]-a
    t=cross(ptr,c-a)/np.where(det==0,1,det)
    u=cross(b-a,ptr)/np.where(det==0,1,det)
    height=q[face,0,2]*(1-t-u)+q[face,1,2]*t+q[face,2,2]*u
    hit=(np.abs(det)>.01)&(t>=0)&(u>=0)&(t+u<=1)&(height>=points[idx,2]-12)
    return np.unique(face[hit]),np.unique(points[idx[hit],3].astype(int))
def trim(r,dest):
    old=(root/(r['name']+'.mesh')).read_bytes()
    buf=np.frombuffer(old,'<f4',count=r['vertices']*11).reshape(-1,11).copy()
    f=np.frombuffer(old,'<i4',offset=44*r['vertices']).reshape(-1,3)
    p=buf[:,:3]+r['center']
    d,i=tree.query(p[:,:2])
    face,reach=overlaps(p[f])
    print('SHOAL',dest,'overlaps',len(face),len(reach))
    # Blend exposed banks down into the channel without removing their dry outer edges.
    clearance=d-points[i,4]
    cut=smooth(418,0,clearance)*np.maximum(0,p[:,2]-points[i,2]+91)
    p[:,2]-=cut
    for _ in range(3):
        hit,ix=overlaps(p[f])
        if not len(hit):break
        j=np.unique(f[hit])
        p[j,2]=np.minimum(p[j,2],points[i[j],2]-180)
    assert not len(overlaps(p[f])[0])
    buf[:,2]=p[:,2]-r['center'][2]
    m=Surface()
    m.n=len(buf)
    m.buffers=[buf]
    m.tri=[f]
    m.write(dest,r['kind'],[0,0,0])
    rows[-1]['center']=r['center']
    rows[-1]['actor']=r['name']
v,=[r for r in json.loads((root/'water.json').read_text()) if r['name']=='W05_Shoals']
trim(v,'W05_Shoals_Open')
for r in json.loads((D/'silt.json').read_text()):trim(r,r['name']+'_Open')
(D/'open_banks.json').write_text(json.dumps(rows,indent=2))
print('W05_BANKS_CLEAR',len(points))
