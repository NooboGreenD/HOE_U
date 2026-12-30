def obj(n,data,p):
 o=b.data.objects.new(n,data);studio.objects.link(o);o.location=p;return o
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
def body(n,a,d,r,k):
 p=V(a);v=V(d)-p;bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=12,radius1=r,radius2=r*.89,depth=v.length)
 me=b.data.meshes.new(n);bm.to_mesh(me);bm.free();o=obj(n,me,p+v/2);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();me.materials.append(mats[k])
for x,y,h in [(1.12,1.12,2.4)]:
 for s in [-1,1]:
  body('Boot',(x+s*.161,y+s*.104,h),(x+s*.161,y+s*.104,h+.133),.081,'Boot')
  body('Leg',(x+s*.161,y+s*.104,h+.12),(x,y+s*.089,h+.928),.083,'Boot')
  body('Arm',(x,y+s*.185,h+1.394),(x-s*.13,y+s*.218,h+.879),.055,'Guide')
 body('Scale 1.80',(x,y,h+.853),(x,y,h+1.485),.194,'Guide')
 body('Collar',(x,y,h+1.455),(x,y,h+1.598),.076,'Boot')
 body('Head',(x,y,h+1.564),(x,y,h+1.8),.112,'Guide')
start();box(0,0,-.052,170,170,.1,'Bed')
me=b.data.meshes.new('Datum');me.from_pydata(vs,[],fs);me.materials.append(mats['Bed']);obj('Datum',me,(0,0,.002))
sc.world=b.data.worlds.new('Overcast');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.68,.765,.9,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.59
for j,(loc,tgt,power,size,col) in enumerate([((-5,-9,12),(0,0,-2),2480,9,(1,.84,.68)),((8,5,8),(2,0,-2),2140,8,(1,.924,.78)),((0,-7,-2.6),(0,0,-3.3),236,6,(.76,.86,1))]):
 light=b.data.lights.new('Softbox','AREA');light.energy=power;light.size=size;light.color=col
 o=obj('Softbox',light,loc);aim(o,tgt)
sun=b.data.lights.new('Winter sun','SUN');sun.energy=1.8;sun.angle=.14;sun.color=(1,.906,.79);aim(obj('Sun',sun,(-9,-7,11)),(0,0,0))
cams=[]
for n,loc,t,w in [('three',(-11,-18,9),(0,.66,1.42),16.7),('side',(0,-30,1.4),(0,0,1.4),15.3),('top',(0,1,30),(0,1,0),15.3),('joint',(-1,-6,3.8),(2,-.25,1.56),4.8),('quay',(10,-18,10),(0,.72,1.44),16.8)]:
 cam=b.data.cameras.new(n)
 if w:cam.type='ORTHO';cam.ortho_scale=w
 else:cam.lens=25
 o=obj(n,cam,loc);aim(o,t);cams.append(o)
sc.camera=cams[0];sc.render.engine='CYCLES';sc.cycles.samples=4 if fine else 2;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.render.resolution_x=1024 if fine else 640;sc.render.resolution_y=int(sc.render.resolution_x*.576);sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active;v.region_3d.view_distance=9;v.region_3d.view_location=(0,0,1.9);v.region_3d.view_rotation=cams[0].rotation_euler.to_quaternion();v.shading.color_type='MATERIAL'
for o in studio.objects:o.hide_set(True)
water.hide_render=True
for ob in sc.collection.objects:
 if ob.name.startswith('Bollard'):ob.hide_render=True
for image in b.data.images:
 if image.source=='FILE' and image.filepath:
  image.pack()
sc.render.filepath='//three.png'
(folder/'manifest.json').write_text(json.dumps(manifest,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(folder/('RetainingQuay_0%d.blend'%stage)))
for cam in cams:
 if len(args)>0 and cam.name not in args:continue
 for ob in sc.collection.objects:ob.hide_render=ob.name.startswith('Bollard') and cam.name not in ['quay','joint','top']
 water.hide_render=cam.name not in ['quay','joint','top']
 sc.camera=cam;sc.render.filepath=str(folder/(cam.name+'.png'));b.ops.render.render(write_still=True)






