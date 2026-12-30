import bpy as b
from pathlib import Path
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent/'02_Final'
b.ops.wm.open_mainfile(filepath=str(root/'RetainingQuay_02.blend'))
sc=b.context.scene;dg=b.context.evaluated_depsgraph_get();v=[];f=[]
for o in sc.collection.objects:
 t=o.evaluated_get(dg);m=t.data
 f.extend([tuple(i+len(v) for i in p.vertices) for p in m.polygons]);v.extend([t.matrix_world@q.co for q in m.vertices])
tree=BVHTree.FromPolygons(v,f);n=0
for i in range(-599,600):
 for y in [.51,.8,1.33,1.87,2.49]:
  hit=tree.ray_cast((i/100,y,4),(0,0,-1))[0]
  assert hit and abs(hit.z-2.4)<.009,(i,y,hit)
  n+=1
for x in [-6,-2,2,6]:
 for z in [.21,.66,1.2,2.19]:
  for dx in [-.001,0,.001]:
   hit=tree.ray_cast((x+dx,-1,z),(0,1,0))[0]
   assert hit and hit.y<=-.39999
for name in ['Wall','Wet']:
 for nd in b.data.materials[name].node_tree.nodes:
  if nd.type=='TEX_IMAGE':
   src=nd.inputs[0].links[0].from_node
   assert nd.projection=='BOX' and src.operation=='ADD' and src.inputs[0].links[0].from_socket.name=='Position'
o=b.data.objects['Wall']
for h in [1.5,2,3]:
 o.scale.z=h/2;o.location.z=.2+h/2;b.context.view_layer.update()
 assert abs(o.dimensions.z-h)<.0001 and abs(o.location.z-h/2-.2)<1e-5
print('OK walk',n,'wall seam 48, BOX Position, H 1.5/2/3 local checks')

