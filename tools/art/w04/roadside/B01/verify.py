import numpy as np,gzip,json
from mathutils.bvhtree import BVHTree
for name in ['Portal']:
 data=json.load(gzip.open(name+'.json.gz'))
 assert set(data)==set('Copper gold Pewter Flax Paver Lime Cut'.split())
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
 tree=BVHTree.FromPolygons(allp,allt,all_triangles=True)
 for y in [10,49,92]:
  Y=y if name=='Portal' else -y
  widths=[sum(tree.ray_cast((0,Y,z),(sign,0,0))[3] for sign in (-1,1)) for z in range(1,221)]
  top=tree.ray_cast((0,Y,0),(0,0,1))[3]
  assert abs(min(widths)-320)<.001 and abs(top-380)<.001
  print(Y,min(widths),top)
 print(name,len(allt),np.min(allp,0),np.max(allp,0),flush=True)

