import numpy as np,gzip,json
from mathutils.bvhtree import BVHTree
for name in ['Counter','Rack']:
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

 dims=np.array([240,130,245] if name=='Counter' else [130,75,105])
 assert np.allclose(np.ptp(allp,axis=0),dims,atol=.0001)
 assert np.allclose(np.min(allp,0),[-dims[0]/2,-dims[1]/2,0],atol=.0001)

