import numpy as np,gzip,json
from mathutils.bvhtree import BVHTree
for name in ['BedA','BedB','Chest','Screen']:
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


import itertools,math
from pathlib import Path
boxes={}
for o in json.loads(Path('layout.json').read_text()):
 data=json.load(gzip.open(o['mesh']+'.json.gz'))
 pts=np.concatenate([q[0] for q in data.values()])
 a=math.radians(o['yaw_deg']);c,sn=math.cos(a),math.sin(a)
 v=pts@np.array([[c,sn,0],[-sn,c,0],[0,0,1]])+o['xyz_cm']
 boxes[o['id']]=(v.min(0)[:2],v.max(0)[:2])
 assert abs(v.min(0)[2])<.001
for (a,A),(b1,B1) in itertools.combinations(boxes.values(),2):
 assert np.any(A<b1) or np.any(B1<a)
for target in [(-15,-45),(15,-45),(-110,-174),(110,-174)]:
 path=np.concatenate([np.linspace((0,-174),(0,target[1]),150),np.linspace((0,target[1]),target,140)])
 gap=min(np.linalg.norm(np.maximum(0,np.maximum(a-path,path-A)),axis=1).min() for a,A in boxes.values())
 print('approach',target,'min radius cm',gap,flush=True)
 assert gap>42
