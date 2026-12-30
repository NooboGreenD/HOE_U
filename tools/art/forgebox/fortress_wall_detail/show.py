start();slab(-100,100,-100,100,-3.11,-3.00,'Bed',0)
me=b.data.meshes.new('Datum');me.from_pydata(vs,[],fs);me.materials.append(mats['Bed']);obj('Datum',me,(0,0,0))
R=8*6.10/(math.pi/2)
for i in range(8):
 for part in ('Core610_Curve','Parapet610_Curve'+('B' if i%2 else 'A')):
  me=b.data.objects[part].data.copy()
  for v in me.vertices:
   x,y,z=v.co;q=round(x+(i+.5)*6.1,6)/R
   v.co=((R-y)*math.sin(q),R-(R-y)*math.cos(q),z)
  me.update()
  o=b.data.objects.new('Test_'+part,me);bend.objects.link(o);o.location=(0,0,23.4 if part.startswith('P') else 0)
bend.hide_render=True;bend.hide_viewport=True
sc.world=b.data.worlds.new('Overcast');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.812,.938,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.58
sun=b.data.lights.new('Sun','SUN');sun.energy=3.65;sun.angle=.12;sun.color=(1,.833,.664);aim(obj('Sun',sun,(-9,-7,11)),(0,0,0))
for j,(loc,tgt,power,size,col) in enumerate([((-8,-14,31),(0,0,22),2015,10,(1,.86,.72)),((12,8,35),(0,2,23),4020,12,(1,.936,.84))]):
 light=b.data.lights.new('Sky','AREA');light.energy=power;light.size=size;light.color=col
 o=obj('Light',light,loc);aim(o,tgt)
cams=[]
for n,loc,t,w in [('three',(-24,-35,31),(0,0,11.1),46),('elevation',(0,-50,11),(0,0,11),34),('plan',(0,0,60),(0,0,0),17),('profile',(-45,0,11),(0,0,11),33),('walk',(-10,-2.14,25.32),(2,-.8,23.68),0),('frieze',(-5.3,-10.9,25.7),(-.32,-3.7,23.18),7.25),('bend',(16,15.5,65),(16,15.5,0),48)]:
 cam=b.data.cameras.new(n)
 if w:cam.type='ORTHO';cam.ortho_scale=w
 else:cam.lens=25
 o=obj(n,cam,loc);aim(o,t);cams.append(o)
sc.camera=cams[0];sc.render.engine='CYCLES';sc.cycles.samples=4 if fine else 2;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_percentage=100;sc.view_settings.look='AgX - Medium High Contrast'
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active;v.region_3d.view_distance=40;v.region_3d.view_location=(0,0,11);v.region_3d.view_rotation=cams[0].rotation_euler.to_quaternion();v.shading.color_type='MATERIAL'
for o in studio.objects:o.hide_set(True)
for image in b.data.images:
 if image.source=='FILE' and image.filepath:image.pack()
sc.render.filepath='//three.png';sc.render.resolution_x=1152;sc.render.resolution_y=904
(folder/'manifest.json').write_text(json.dumps(manifest,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(folder/'Wall610.blend'))
for cam in sorted(cams,key=lambda v:args.index(v.name) if v.name in args else 100):
 n=cam.name
 if args and n not in args:continue
 tst=n=='bend';bend.hide_render=not tst;demo.hide_render=tst
 for o in studio.objects:
  if o.type=='MESH' and o.name!='Datum':o.hide_render=tst or n in ('plan','profile','frieze')
 w=(1220 if n in ('walk','three','frieze') else 890) if fine else 704
 if n=='profile':w=520 if fine else 352
 sc.render.resolution_x=w;sc.render.resolution_y=int(w*dict(three=.84,elevation=.88,plan=.58,profile=1.75,walk=.60,frieze=.68,bend=.92)[n])
 sc.camera=cam;sc.render.filepath=str(folder/(n+'.png'));b.ops.render.render(write_still=True)


