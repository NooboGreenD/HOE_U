import bpy as b, math
from mathutils.bvhtree import BVHTree
def tree(o):
 return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons])
obs=b.data.objects
fixed={o.name:tree(o) for o in b.data.collections['10 Fixed axle boxes'].objects if not o.parent}
contacts=set()
for j in range(24):
 obs['Axle_0'].rotation_euler.y=-math.pi/2-j*math.pi/12
 b.context.view_layer.update()
 for n in ('Wheelset_Front','Wheelset_Rear'):
  t=tree(obs[n])
  for k,tr in fixed.items():
   if tr.overlap(t):contacts.add(k)
print('Fixed housing meshes:',len(fixed),'Intersections:', sorted(contacts))
assert not contacts

