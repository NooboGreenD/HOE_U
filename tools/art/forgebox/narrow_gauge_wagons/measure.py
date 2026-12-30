import bpy as b
from mathutils import Vector
for o in b.context.scene.objects:
 if o.name.startswith(('Machined tyre','Coupling pin','Buffer cap','Front link pivot','Rear link pivot')):
  p=[o.matrix_world@Vector(v) for v in o.bound_box]
  print(o.name,tuple(round(q,4) for q in o.matrix_world.translation),[round(min(v[i] for v in p),4) for i in range(3)],[round(max(v[i] for v in p),4) for i in range(3)])

