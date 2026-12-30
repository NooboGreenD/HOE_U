from pathlib import Path
src=Path(__file__).with_name('wagons.py').read_text()
exec(src[:src.index('\nif sheet:')])
define()
for j,t in enumerate(types):
 with b.data.libraries.load(str(root/t/(t+'.blend')),link=False) as (source_data,target):
  target.collections=[n for n in source_data.collections if n!='99 Studio']
 bundle=b.data.collections.new(t+' assembled')
 for c in target.collections:bundle.children.link(c)
 for i,(x,theta,tilt) in enumerate([(-3.78,-.57,.32),(1.57,0,0),(5.53,-pi/2,0)]):
  inst=b.data.objects.new(t+str(i),None);sc.collection.objects.link(inst);inst.instance_type='COLLECTION';inst.instance_collection=bundle
  inst.rotation_mode='QUATERNION';inst.rotation_quaternion=Quaternion(X,tilt)@Quaternion(Z,theta)
  inst.location=(x,0,5.54-j*3.64)
run('studio');floor.hide_render=True
b.data.objects.remove(floor,do_unlink=True)
for o in col.objects:
 if o.type=='LIGHT':o.location*=2.6;o.data.energy*=6.76;o.data.size*=2.6
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.max_bounces=4;sc.cycles.use_denoising=True
sc.render.resolution_x=1728;sc.render.resolution_y=2430;sc.render.resolution_percentage=100
sc.camera=setup('Overview',(0,-30,0),(0,0,0),13.65)
sc.view_settings.look='AgX - Medium High Contrast'
for o in col.objects:o.hide_set(True)
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
sc.render.filepath='//family.png'
b.ops.wm.save_as_mainfile(filepath=str(root/'Family.blend'))
b.ops.render.render(write_still=True)

