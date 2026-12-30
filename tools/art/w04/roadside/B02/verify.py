import numpy as np,gzip,json
from mathutils.bvhtree import BVHTree
for name in ['Shops','Yard','Props']:
 data=json.load(gzip.open(name+'.json.gz'))
 assert set(data)<=set('Oak Beam Cut Paver Pewter gold Copper Clay Wine Wool Flax Lime Slate Glaze Straw'.split())
 allp=[];allt=[]
 for k,(p,n,shade,t,u) in data.items():
  assert len(p)==len(n)==len(shade)==len(u)
  p,n,t,u=map(np.array,(p,n,t,u))
  allt.extend((t+len(allp)).tolist());allp.extend(p.tolist())
  a,b0,c=p[t].transpose(1,0,2)
  f=np.cross(c-a,b0-a);l=np.linalg.norm(f,axis=1)
  assert l.min()>1e-9 and abs(np.linalg.norm(n,axis=1)-1).max()<1e-4
  assert ((f[:,None,:]*n[t]).sum(axis=2)/l[:,None]).min()>.001
  for v in (u,u.astype('f2').astype(float)):
   a,b0,c=v[t].transpose(1,0,2)
   assert abs((b0-a)[:,0]*(c-a)[:,1]-(b0-a)[:,1]*(c-a)[:,0]).min()>1e-12
  print(k,len(p),len(t))

 print(name,len(allt),np.min(allp,0),np.max(allp,0),flush=True)
 if name=='Props':
  groups={}
  for obj in objects:
   pts=np.array([list(obj.matrix_world@v.co) for v in obj.data.vertices])*100
   groups[obj.name]=[pts.min(0).round(3).tolist(),pts.max(0).round(3).tolist(),len(obj.data.polygons)]
   print(obj.name,groups[obj.name],flush=True)
   if obj.name.startswith('Shop'):
    q=pts-anchors[int(obj.name[-1])]
    assert max(abs(q[:,0]))<=112.5 and max(abs(q[:,1]))<=20 and min(q[:,2])>-.001 and max(q[:,2])<136
   else:assert min(pts[:,0])>1100
   if obj.name in ('Crate.002','Bundle','Coil'):
    assert max(abs(pts[:,0]-1354))<52 and max(abs(pts[:,1]+659))<68 and abs(min(pts[:,2])+17.6)<.003
   if obj.name.startswith(('Basket','Cask','Crate')) and obj.name!='Crate.002':assert max(pts[:,0])<1180
  Path('bounds.json').write_text(json.dumps(groups,indent=2))
