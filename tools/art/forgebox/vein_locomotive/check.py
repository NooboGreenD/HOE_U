import bpy as b,bmesh
from mathutils import Vector
obs=[o for o in b.context.scene.objects if o.type=='MESH' and not o.name.startswith(('Studio','Fit'))]
pts=[o.matrix_world@Vector(p) for o in obs for p in o.bound_box]
print('Dimensions', [round(max(v[i] for v in pts)-min(v[i] for v in pts),4) for i in range(3)])
meshes=set(o.data for o in obs)
bad=[]
for m in meshes:
 bm=bmesh.new();bm.from_mesh(m)
 if any(not e.is_manifold for e in bm.edges):bad.append(m.name)
 bm.free()
print('Objects, unique, missing UV, nonmanifold',len(obs),len(meshes),sum(not m.uv_layers for m in meshes),len(bad),bad[:6])
objects=b.data.objects
for a in (0,-1.570796,3.141593):
 objects['Axle_0'].rotation_euler.y=a;b.context.view_layer.update()
 print('Axles',a,objects['Axle_1'].rotation_euler.y,'Rod',objects['SideRod_-1'].location)
 for s in (-1,1):
  for j in (0,1):
   pin=objects['Axle_'+str(j)].matrix_world@Vector((0,s*.693,-.174))
   end=objects['SideRod_'+str(s)].matrix_world@Vector((j*1.461,0,0))
   assert (pin-end).length<.00001

