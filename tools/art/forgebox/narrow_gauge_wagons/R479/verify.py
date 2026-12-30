import bpy as b,sys,bmesh,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def extent(o):
 vs=[o.matrix_world@Vector(v) for v in o.bound_box]
 return [(min(v[i] for v in vs),max(v[i] for v in vs)) for i in range(3)]
def tree(o):
 return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons])
def near(a,d):
 assert abs(a-d)<.00001,(a,d)
for name in sys.argv[sys.argv.index('--')+1:]:
 p=Path(__file__).parent/name/(name+'.blend')
 b.ops.wm.open_mainfile(filepath=str(p));obs=b.data.objects
 meshes=[o for o in b.context.scene.objects if o.type=='MESH' and not o.name.startswith('Studio')]
 bad=[]
 for m in set(o.data for o in meshes):
  bm=bmesh.new();bm.from_mesh(m)
  if not m.uv_layers or any(not e.is_manifold for e in bm.edges):bad.append(m.name)
  bm.free()
 assert not bad,bad
 fixed={o:extent(o) for o in meshes if not o.parent}
 hits=set()
 for key in ['Axle_0','Axle_1']:
  pivot=obs[key];near(pivot.location.z,.479)
  for o in pivot.children:
   if o.name.startswith('Tread'):near(abs(o.matrix_world.translation.y),.425);near(extent(o)[2][0],0);near(extent(o)[2][1],.958);near(abs(extent(o)[1][1]-extent(o)[1][0]),.112)
   if o.name.startswith('Flange'):near(max(abs(v) for v in extent(o)[1]),.3715);near(extent(o)[2][0],-.025)
  for j in range(36):
   pivot.rotation_euler.y=math.tau*j/36;b.context.view_layer.update()
   for o in pivot.children:
    e=extent(o)
    for f,fe in fixed.items():
     if all(min(q[1],r[1])>max(q[0],r[0])+.00001 for q,r in zip(e,fe)) and tree(f).overlap(tree(o)):hits.add((o.name,f.name))
 for key in ['Link_Front','Link_Rear']:
  near(obs[key].location.z,.845);assert len(obs[key].children)==1
 for o in meshes:
  if o.name.startswith('Coupling pin'):near(o.location.z,.845)
 print(name,len(meshes),'contacts',sorted(hits)[:15],'UV/closed OK','length',round(abs(obs['Link_Front'].location.x)*2+.196,3),flush=True)
 assert not hits

