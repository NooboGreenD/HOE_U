import numpy as np,gzip,json
from mathutils.bvhtree import BVHTree
total=0
for name in ['Bench','Plane','Stack','Rolls']:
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


 total+=len(allt)
 assert abs(np.min(allp,0)[2])<.001
print('TOTAL',total,flush=True)
assert total<=6000
from pathlib import Path
layout=json.loads(Path('layout.json').read_text())
def bounds(name):
 pts=np.concatenate([q[0] for q in json.load(gzip.open(name+'.json.gz')).values()])
 pts+=layout['120'][name]
 return pts.min(0),pts.max(0)
a,c=bounds('Plane')
assert abs(a[2]-91.3)<.001 and a[0]>-61.5 and c[0]<75.5 and a[1]>-8.5 and c[1]<10.5
assert bounds('Stack')[0][1]>bounds('Bench')[1][1]
print('Plane on stock, separation cm',bounds('Stack')[0][1]-bounds('Bench')[1][1])
