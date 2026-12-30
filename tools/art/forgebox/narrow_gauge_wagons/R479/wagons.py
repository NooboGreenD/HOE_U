from pathlib import Path
import sys
def run(file):exec(compile(Path(__file__).with_name(file+'.py').read_text('utf8'),file+'.py','exec'),globals())
args=sys.argv[sys.argv.index('--')+1:]
types=['Ore','Water','Timber','Freight','Passenger']
sheet=args[0]=='sheet'
def define():
 run('geometry')
 for name,h in [('Casting','404048'),('Track','a4a4a0'),('Journal','72706a'),('Oil','322b20'),('oak','865536'),('teal','305050'),('red','80382a'),('linen','ac9063')]:
  m=mats[name]=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=rgb(h)
  p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=rgb(h);p.inputs['Metallic'].default_value=.79 if name in ['Casting','Track','Journal','Oil'] else .1
def chassis():
 group('Frame')
 for s in (-1,1):
  box('Solebar',(0,s*.591,.802),(2*L-.264,.129,.19),'iron',.012)
  box('Buffer beam',(s*(L-.066),0,.816),(.132,1.51,.23),'edge',.014)
  box('Inner web',(0,s*.202,.673),(2*L-.2,.13,.243),'dark')
  x=L-2.001
  def off(q):return s*(q+x)
  cyl('Draft sleeve',(off(2.142),0,.845),.094,.157,'dark',X)
  box('Mount',(off(2.049),0,.845),(.095,.327,.205),'edge',.017)
  cyl('Buffer cap',(off(2.234),0,.845),.119,.046,'rim',X)
  cyl('Coupling pin',(off(2.159),0,.845),.041,.318,'brass',Y)
  par=empty('Link_Front' if s<0 else 'Link_Rear',(off(2.159),0,.845))
  pipe('Forged link',[(off(2.159),-.145,.845),(off(2.22),-.145,.584),(off(2.22),.145,.584),(off(2.159),.145,.845)],.028,'edge',par)
 for j in range(12):box('Bed board',(0,(j-5.5)*.127,.954),(2*L,.125,.088),'oak')
 for j,x in enumerate((-B,B)):
  group('Wheelset '+str(j))
  par=empty('Axle_'+str(j),(x,0,R));cyl('Axle',(x,0,R),.063,1.064,'Journal',Y,par=par)
  for s in (-1,1):
   y=s*.425
   cyl('Wheel disc',(x,y,R),R-.019,.072,'Casting',Y,par=par,N=64)
   cyl('Tread',(x,y,R),R,.112,'Track',Y,par=par,N=64)
   cyl('Flange',(x,s*.359,R),R+.025,.025,'Casting',Y,par=par,N=64)
   cyl('Dish',(x,s*.454,R),R-.037,.063,'Casting',Y,par=par,N=64)
   cyl('Boss',(x,s*.517,R),.122,.086,'Journal',Y,par=par)
   box('Axlebox',(x,s*.205,.451),(.258,.149,.271),'iron')
def roof():
 def point(y):return 2.958-.215*y*y
 for i in range(-9,10):
  y=i*.086
  box('Canopy',(0,y,point(y)),(2*L+.12,.087*sqrt(1+(.43*y)**2),.061),'iron',.003,rot=Quaternion(X,atan(-.43*y)))
 for x in [-L,L]:
  pipe('Fascia',[(x,i*.09,point(i*.09)-.037) for i in range(-9,10)],.041,'edge')
def body():
 group(kind)
 if kind=='Ore':
  box('Bin base',(0,0,1.078),(2.07,1.02,.16),'iron')
  for s in [-1,1]:
   box('Sloping cheek',(0,s*.622,1.564),(2.4,.052,1.004),'iron',rot=Quaternion(X,-s*.304))
   box('Upper lip',(0,s*.776,2.053),(2.52,.092,.081),'edge')
   box('End sheet',(s*1.14,0,1.564),(.058,1.52,1.01),'iron',rot=Quaternion(Y,s*.219))
   box('Head lip',(s*1.25,0,2.055),(.084,1.57,.084),'edge')
   for x in (-1.005,-.38,.38,1.005):
    box('Rib',(x,s*.661,1.564),(.069,.077,1.013),'edge',rot=Quaternion(X,-s*.304))
 elif kind=='Water':
  cyl('Vessel',(0,0,1.698),.651,2.52,'teal',X,.045,N=80)
  for s in [-1,1]:
   for x in [.65,1.171]:cyl('Hoop',(x*s,0,1.698),.672,.087,'edge',X,N=80)
   box('Saddle',(s*.65,0,1.111),(.174,1.211,.222),'wood')
   cyl('Dished end',(1.255*s,0,1.698),.564,.09,'teal',X,.031,N=80)
  cyl('Hatch',(0,0,2.375),.224,.17,'edge');cyl('Cap',(0,0,2.473),.25,.04,'brass')
 elif kind=='Timber':
  for x in (-1.86,-.71,.71,1.86):
   box('Bunk',(x,0,1.057),(.162,1.64,.119),'wood')
   for s in [-1,1]:
    box('Stake',(x,s*.774,1.481),(.117,.087,1.201),'oak')
    box('Socket',(x,s*.774,1.005),(.165,.13,.32),'edge')
 else:
  roof()
  for s in [-1,1]:
   for x in [-L+.064,L-.064]:
    box('Post',(x,s*.696,1.887),(.105,.092,1.84),'wood')
   for j in range(14 if kind=='Freight' else 6):
    box('End board',(s*(L-.063),0,1.063+j*.129),(.064,1.342,.126),'oak')
   if kind=='Freight':
    for j in range(14):box('Side plank',(0,s*.676,1.063+j*.129),(2*L-.16,.055,.126),'oak')
    for j in range(10):box('Door plank',((j-4.5)*.11,s*.75,1.884),(.108,.065,1.731),'wood')
    for z in [1.124,2.663]:box('Strap',(0,s*.792,z),(1.104,.046,.078),'edge')
   else:
    for side in [-1,1]:
     box('Safety rail',(side*.873,s*.684,1.358),(.902,.081,.72),'teal')
     box('Pillar',(side*.436,s*.693,1.897),(.069,.085,1.811),'edge')
    if s==1:box('Offside',(0,.684,1.358),(.865,.081,.72),'teal')
    box('Seat',(s*.912,0,1.418),(.494,.661,.119),'seat',.05)
    box('Back',(s*1.17,0,1.686),(.121,.651,.663),'seat',.04)
    box('Pedestal',(s*.933,0,1.181),(.36,.436,.364),'wood')
  if kind=="Passenger":
   for i in range(4):box('Step',(0,-1.383+.18*i,.216+.193*i),(.727,.201,.044),'edge')
   for s in [-1,1]:pipe('Handle',[(s*.408,-1.442,.24),(s*.408,-1.442,1.158),(s*.408,-.732,1.862)],.028,'brass')
def build(t):
 global kind,L,B,R
 kind=t;L=[1.31,1.465,2.263,1.66,1.389][types.index(t)];B=min(L*.587,L-.612);R=.479
 chassis();body()
 if not sheet:run('finish');run('adapt')
def setup(n,loc,at,width):
 cam=b.data.cameras.new(n);cam.type='ORTHO';cam.sensor_fit='HORIZONTAL';cam.ortho_scale=width
 o=b.data.objects.new(n,cam);col.objects.link(o);o.location=loc;aim(o,at);return o
def save(name,cams,res):
 folder=root/name;folder.mkdir(exist_ok=True)
 sc.render.engine='CYCLES';sc.cycles.samples=3 if sheet else 8;sc.cycles.max_bounces=4;sc.cycles.use_denoising=True
 sc.render.resolution_x,sc.render.resolution_y=res;sc.render.resolution_percentage=100;sc.camera=cams[0]
 sc.view_settings.look='AgX - Medium High Contrast'
 for area in b.context.screen.areas:
  if area.type=='VIEW_3D':
   v=area.spaces.active;v.region_3d.view_distance=20 if sheet else 6.7;v.region_3d.view_location=(0,0,0 if sheet else 1.28);v.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion();v.shading.color_type='MATERIAL'
 for o in col.objects:o.hide_set(True)
 sc.render.filepath='//three.png';b.ops.wm.save_as_mainfile(filepath=str(folder/(name+'.blend')))
 if 'buildonly' in args:return
 for cam in cams:
  if cam.name=='open':
   for o in sc.objects:
    if o.name.startswith('Entry bar'):o.rotation_euler.y=pi/2*o['lift_Y_sign']
  floor.hide_render=cam.name in ('side','front');sc.camera=cam;sc.render.filepath=str(folder/(cam.name+'.png'));b.ops.render.render(write_still=True)
if sheet:
 define()
 for j,t in enumerate(types):
  build(t)
  bundle=b.data.collections.new(t+' outline')
  for c in C.values():sc.collection.children.unlink(c);bundle.children.link(c)
  C.clear()
  for i,(x,theta,tilt) in enumerate([(-3.78,-.57,.32),(1.57,0,0),(5.53,-pi/2,0)]):
   inst=b.data.objects.new(t+str(i),None);sc.collection.objects.link(inst);inst.instance_type='COLLECTION';inst.instance_collection=bundle
   inst.rotation_mode='QUATERNION';inst.rotation_quaternion=Quaternion(X,tilt)@Quaternion(Z,theta)
   inst.location=(x,0,5.72-j*3.59)
 run('studio');floor.hide_render=True
 for o in col.objects:
  if o.type=='LIGHT':o.location*=2.6;o.data.energy*=6.76;o.data.size*=2.6
 save('00_Family',[setup('orthographic',(0,-30,0),(0,0,0),13.3)],(1664,2340))
else:
 for t in [a for a in args if a in types]:
  define();build(t);run('studio')
  w=max(6.25 if kind=="Passenger" else 5.53,2*L+1.01)
  save(kind,[setup(n,p,(0,0,1.74 if kind in types[3:] else 1.31),w) for n,p in [('three',(-5,-9,4.7)),('side',(0,-10,1.74 if kind in types[3:] else 1.31)),('front',(-10,0,1.74 if kind in types[3:] else 1.31))]]+([setup('open',(1.72,-9,3.8),(0,0,1.57),6.12)] if kind=='Passenger' else []),(1200,820))

