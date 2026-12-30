group('99 Studio')
floor=box('Studio ground',(0,0,-.045),(160,160,.08),'floor',0)
sc.world=b.data.worlds.new('Studio');sc.world.color=(.64,.7,.8);sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.68,.74,.85,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.55
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
for i,(c,power,size,color) in enumerate([((-3,-4,6),750,4,(1,.84,.69)),((2,3,5),1100,3,(.8,.89,1)),((4,-2,3),340,2,(1,.84,.68)),((-5,2,2),220,2,(1,1,1))]):
 d=b.data.lights.new('Softbox','AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
 o=b.data.objects.new('Softbox',d);col.objects.link(o);o.location=c;aim(o,(0,0,1.1))
if gear5:
 for o in list(col.objects):
  if o.type=='LIGHT':
   o.data.energy*=.5
   clone=o.copy();col.objects.link(clone);clone.location.y*=-1;aim(clone,(0,0,1.1))
cams={}
for n,c,t,scale in [('three',(-5.3,-10.7,3.54),(-.1,0,1.38),0),('side',(-.08,-10,1.4),(-.08,0,1.4),5.35),('front',(-10,0,1.4),(0,0,1.4),5.35),('cab',(3.32,-3.19,2.52),(1.04,-.11,1.46),0),('section',(-2.01,-3,.82),(-1.07,0,.54),1.69),('fit',(1.63,-3.04,1.77),(1.36,0,1.551),2.88),('right',(-.08,10,1.4),(-.08,0,1.4),5.35),('rear',(10,0,1.4),(0,0,1.4),5.35),('top',(-.08,0,10),(-.08,0,0),5.35)]:
 cam=b.data.cameras.new(n);cam.lens=83 if n=='three' else 56
 if scale:cam.type='ORTHO';cam.ortho_scale=scale
 o=b.data.objects.new(n,cam);col.objects.link(o);o.location=c;aim(o,t);cams[n]=o
sc.camera=cams['three'];sc.render.engine='CYCLES';sc.cycles.samples=[0,5,6,9][S];sc.cycles.max_bounces=5;sc.cycles.use_denoising=True
sc.render.resolution_x=[0,900,1080,1250][S];sc.render.resolution_y=int(sc.render.resolution_x*.64);sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='PNG';sc.render.filepath='//three.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_distance=6.9;area.spaces.active.region_3d.view_location=(0,0,1.3);area.spaces.active.region_3d.view_rotation=cams['three'].rotation_euler.to_quaternion();area.spaces.active.shading.color_type='MATERIAL'
for o in col.objects:o.hide_set(True)
if not revision:del cams['fit']
b.ops.wm.save_as_mainfile(filepath=str(folder/('VeinLocomotive_0%d.blend'%(5 if gear5 else 4 if revision else S))))
for n in args[1:] or (list(cams) if S==3 else list(cams)[:4]):
 if revision:guide.hide_render=n!='fit';guide.hide_viewport=n!='fit'
 if gear5:
  for o in b.data.objects:
   if o.parent and o.parent.name.startswith(('Axle_','SideRod_')) and o.matrix_world.translation.y<-.31:o.hide_render=n=='section'
 sc.camera=cams[n];sc.render.filepath=str(folder/(n+'.png'));b.ops.render.render(write_still=True)
