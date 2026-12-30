# Run on 04/VeinLocomotive_04.blend; never overwrites the editable source
import bpy as b,math
from pathlib import Path
from mathutils import Vector
from math import pi
obs=b.data.objects
names=['Axle_0','Axle_1','SideRod_-1','SideRod_1']
groups=[obs[n] for n in names]
pins=[o for o in obs if o.name.startswith('Crank pin')]
eyes=[o for o in obs if o.name.startswith('Rod end')]
assert len(pins)==len(eyes)==4
def test():
 err=0
 for i in range(73):
  a=-pi/2-i*pi/36
  groups[0].rotation_euler.y=a;b.context.view_layer.update()
  assert abs(groups[1].rotation_euler.y-a)<1e-5
  for p in pins:
   c=p.matrix_world.translation
   d=min((c.x-o.matrix_world.translation.x)**2+(c.z-o.matrix_world.translation.z)**2 for o in eyes if c.y*o.matrix_world.translation.y>0)
   err=max(err,math.sqrt(d))
 print('Max planar error m',err)
 assert err<.00001
 groups[0].rotation_euler.y=-pi/2;b.context.view_layer.update()
test()
for par,n in zip(groups,['Wheelset_Front','Wheelset_Rear','Rod_Left','Rod_Right']):
 kids=list(par.children)
 assert all(o.type=='MESH' and not o.children for o in kids)
 b.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 b.context.view_layer.objects.active=kids[0]
 dg=b.context.evaluated_depsgraph_get()
 copies=[b.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg) for o in kids]
 for o,me in zip(kids,copies):
  o.modifiers.clear();o.data=me
 new=b.data.objects.new(n,b.data.meshes.new(n));par.users_collection[0].objects.link(new);new.parent=par
 new.select_set(True);b.context.view_layer.objects.active=new
 b.ops.object.join()
 assert tuple(new.scale)==(1.,1.,1.) and new.location.length<1e-6
 print(n,len(new.data.vertices),new.location[:])
 assert len(par.children)==1
 if n in ('Wheelset_Front','Rod_Left'):nv=len(new.data.vertices)
 else:assert len(new.data.vertices)==nv
b.ops.object.select_all(action='DESELECT')
b.ops.wm.save_as_mainfile(filepath=str(Path(b.data.filepath).with_name(Path(b.data.filepath).stem+'_rigid.blend')))

