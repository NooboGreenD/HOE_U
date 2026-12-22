"""Remove isolated fragments on the dry side of the bank. Compute connectivity across mesh seams."""
from w05_basin import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
grid[gy,gx]=np.fromfile(D/'basin.after','<f4')
plan=json.loads((D/'drainage.json').read_text())['channels']
pt=np.vstack([along(p[:,:3],195) for p in rr+[np.array(c['line']) for c in plan]])
tree=cKDTree(pt[:,:2])
parts=[]
xyz=[]
for i,r in enumerate(json.loads((D/'basin.json').read_text())['rows']):
    data=(root/(r['name']+'.mesh')).read_bytes()
    v=np.frombuffer(data,'<f4',count=r['vertices']*11).reshape(-1,11).copy()
    f=np.frombuffer(data,'<i4',offset=44*r['vertices']).reshape(-1,3)
    p=v[:,:3]+r['center']
    parts.append((r,v,f))
    xyz.append(p)
p=np.vstack(xyz)
xy,idx,inv=np.unique(np.rint(p[:,:2]),axis=0,return_index=True,return_inverse=True)
z=p[idx,2].copy()
h=ground_tri(xy)
d,j=tree.query(xy)
faces=[]
off=0
for r,v,f in parts:
    faces.append(inv[f+off])
    off+=len(v)
f=np.vstack(faces)
x=f.ravel();y=f[:,[1,2,0]].ravel()
edge,n=np.unique(np.sort(np.c_[x,y],axis=1),axis=0,return_counts=True)
rim=np.unique(edge[n==1].ravel())
rim=rim[(d[rim]>1430)&(z[rim]>w.SEA+76)&(z[rim]>h[rim]-8)&(region(xy[rim])==5)]
rim=rim[cKDTree([rr[7][-1,:2],rr[8][-1,:2]]).query(xy[rim])[0]>6000]
print('RIM',len(rim))
z[rim]=h[rim]-15
for _ in range(2):
    ok=z>h+.2
    mask=ok[x]&ok[y]
    _,label=connected_components(coo_matrix((np.ones(mask.sum()),(x[mask],y[mask])),shape=(len(z),len(z))),directed=False)
    keep=np.unique(label[ok&((d<940)|(z<=w.SEA+2))])
    detached=ok&~np.isin(label,keep)
    print('STRAY',len(np.unique(label[detached])),sum(detached))
    assert np.all(d[detached]>=940)
    z[detached]=h[detached]-19
assert not np.any(detached)
off=0
for r,v,f in parts:
    change=z[inv[off:off+len(v)]]-p[off:off+len(v),2]
    off+=len(v)
    if np.max(abs(change))<.2:continue
    print(r['name'],sum(abs(change)>.2),int(np.min(change)))
    v[:,2]+=change
    m=Surface()
    m.n=len(v)
    m.buffers=[v]
    m.tri=[f]
    m.write(r['name']+'_Edge','Flow',[0,0,0])
    rows[-1]['center']=r['center']
    rows[-1]['index']=int(r['name'][-2:])
(D/'wet_edges.json').write_text(json.dumps(rows,indent=2))
