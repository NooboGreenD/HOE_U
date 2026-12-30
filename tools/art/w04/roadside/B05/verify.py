import numpy as np,gzip,json
from mathutils.bvhtree import BVHTree
total=0
for name in ['Barrel','Hoop','Block']:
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


 assert abs(np.min(allp,0)[2])<.001
 total+=len(allt)*(2 if name=='Hoop' else 1)
print('total',total,flush=True)
assert total<=4000
from pathlib import Path
bounds=[]
for item in json.loads(Path('layout.json').read_text()):
 data=json.load(gzip.open(item['mesh']+'.json.gz'))
 pts=np.concatenate([q[0] for q in data.values()])*item['scale']
 a=np.radians(item['yaw_deg']);c=np.cos(a);sn=np.sin(a)
 v=pts@np.array([[c,sn,0],[-sn,c,0],[0,0,1]])+item['xyz_cm']
 assert abs(v[:,2].min())<.001
 bounds.append(v)
assert max(bounds[1][:,0].max(),bounds[2][:,0].max())<bounds[0][:,0].min()
assert bounds[0][:,0].max()<bounds[3][:,0].min()
assert np.linalg.norm(bounds[1][:,:2]+[80,0],axis=1).max()<np.linalg.norm(bounds[2][:,:2]+[80,0],axis=1).min()*np.cos(np.pi/32)
v=np.concatenate(bounds)
print('assembly cm',v.min(0),v.max(0),np.ptp(v,axis=0),flush=True)
