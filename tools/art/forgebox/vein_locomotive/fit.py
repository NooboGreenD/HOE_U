import bpy as b
from mathutils.bvhtree import BVHTree
from mathutils import Vector
g=next(c for c in b.data.collections if c.name.startswith('98 Scale'))
g.hide_viewport=False;b.context.view_layer.update()
def bounds(o):
 pts=[o.matrix_world@Vector(p) for p in o.bound_box]
 return [(min(p[i] for p in pts),max(p[i] for p in pts)) for i in range(3)]
def tree(o):
 return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons])
for o in g.objects:
 a=bounds(o)
 if a[2][0]>1.45:continue
 for m in b.context.scene.objects:
  if m.type!='MESH' or m.name.startswith(('Studio','Fit')):continue
  if all(min(q[1],w[1])-max(q[0],w[0])>.00001 for q,w in zip(a,bounds(m))) and tree(o).overlap(tree(m)):print('contact',o.name,m.name)

