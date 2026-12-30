from pathlib import Path
import bpy as b, math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent/'02_Final'
b.ops.wm.open_mainfile(filepath=str(root/'SteamPipe_02.blend'))
sc=b.context.scene;sc.view_layers[0].update()
verts=[];faces=[]
for o in sc.collection.objects:
 faces.extend([tuple(i+len(verts) for i in f.vertices) for f in o.data.polygons])
 verts.extend([o.matrix_world@v.co for v in o.data.vertices])
tree=BVHTree.FromPolygons(verts,faces)
route=[(-4.01,0,1.1),(2.2,0,1.1)]+[(2.2+.95*math.sin(i*math.pi/48),.95-.95*math.cos(i*math.pi/48),1.1) for i in range(1,25)]+[(3.15,5.36,1.1)]
for z in [0,.268,-.268]:
 for p,q in zip(route,route[1:]):
  d=V(q)-V(p)
  assert tree.ray_cast(V(p)+V((0,0,z)),d,d.length)[0] is None
for p,axis in [((-1,0,1.1),0),((2,0,1.1),0),((3.15,1.15,1.1),1),((3.15,2.35,1.1),1)]:
 for step in [-.002,.002]:
  for j in range(16):
   x=V(p);x[axis]+=step;d=V((0,0,math.cos(j*math.pi/8)));d[1-axis]=math.sin(j*math.pi/8)
   hit=tree.ray_cast(x,d)[3]
   assert hit and abs(hit-.274)<.00001,(p,hit)
print('OK 128 radial tests at 4 interfaces, 3 bore paths, objects',len(sc.collection.objects))
