from pathlib import Path
import sys
def run(file):exec(compile(Path(__file__).with_name(file+'.py').read_text('utf8'),file+'.py','exec'),globals())
args=sys.argv[sys.argv.index('--')+1:]
draft=args[0]=='Study'
run('geometry')
for k,h in [('Track','9c9489'),('Casting','454144'),('Journal','6c6361'),('Oil','34302f'),('stone','817566'),('signal','9a3223')]:
 m=mats[k]=b.data.materials.new(k);m.use_nodes=True;m.diffuse_color=rgb(h)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=rgb(h)
if not draft:
 run('metals');run('surface')
 finish('signal','99301b','c26c2b',.46)
 t=mats['stone'].node_tree;p=t.nodes['Principled BSDF'];p.inputs['Roughness'].default_value=.84
 n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=15;n.inputs['Detail'].default_value=6
 cr=t.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=rgb('433b36');cr.color_ramp.elements[1].color=rgb('bfab8c')
 t.links.new(n.outputs[0],cr.inputs[0]);t.links.new(cr.outputs[0],p.inputs[0])
 bump=t.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.004;t.links.new(n.outputs[0],bump.inputs['Height']);t.links.new(bump.outputs[0],p.inputs['Normal'])
run('profiles')
def arc(n,ri,ro,z0,z1,a,d,k,N=5):
 vv=[];ff=[]
 for i in range(N+1):
  angle=a+(d-a)*i/N
  for r,z in [(ri,z0),(ro,z0),(ro,z1),(ri,z1)]:vv.append((r*cos(angle),r*sin(angle),z))
  if i:
   for j in range(4):ff.append(tuple(4*u+v%4 for u,v in [(i-1,j),(i-1,j+1),(i,j+1),(i,j)]))
 ff.extend([(0,3,2,1),tuple(range(4*N,4*N+4))])
 return mesh(n,O,vv,ff,k,.003)
def ann(n,r,w,z,h,k):
 for i in range(4):arc(n,r-w/2,r+w/2,z-h/2,z+h/2,i*pi/2,(i+1)*pi/2,k,40)
def parentall(c,p):
 for o in c.objects:
  if not o.parent and o!=p:
   o.parent=p;o.location-=p.location
def key(o,path,i,seq):
 for f,v in seq:
  getattr(o,path)[i]=v;o.keyframe_insert(data_path=path,index=i,frame=f)
def lift(o,prop,i,lo,hi):
 key(o,prop,i,[(60*j+f,v) for j in range(4) for f,v in [(1,lo),(10,hi),(52,hi),(61,lo)]])
def spin(o,rate,axis=2,offset=0):
 key(o,'rotation_euler',axis,[(60*j+f,offset+rate*(j+k)*pi/2) for j in range(4) for f,k in [(1,0),(13,0),(49,1),(61,1)]])
sc.frame_end=241
group('01 Pit')
cyl('Pit floor',(0,0,-1.205),3.7,.12,'stone',Z,N=128)
for j in range(5):
 for i in range(48):
  a=(i+(j%2)*.5)*tau/48
  arc('Masonry',3.25,3.664,-1.145+j*.228,-.92+j*.228,a+.0007,a+tau/48-.0007,'stone')
ann('Apron',4.38,1.43,-.084,.15,'stone')
ann('Ring support',2.45,.257,-1.012,.259,'Casting')
ann('Roller rail',2.45,.137,-.859,.05,'Track')
cyl('Pivot base',(0,0,-.872),.55,.55,'iron',N=72)
cyl('Kingpin',(0,0,-.557),.192,.43,'Journal')
group('02 Deck')
deck=empty('Deck',O)
for s in [-1,1]:
 for z in [-.536,-.035]:box('Girder flange',(0,s*.982,z),(6.036,.176,.041),'edge')
 box('Bridge web',(0,s*.982,-.288),(6.035,.059,.499),'iron')
 box('Rail bearer',(0,s*.425,-.142),(6.327,.174,.282),'Casting')
 box('Curb',(0,s*1.27,.057),(5.866,.055,.116),'edge')
for x in [-2.7,-1.97,-1.3,-.67,0,.67,1.3,1.97,2.7]:
 box('Transom',(x,0,-.213),(.134,2.52,.411),'Casting')
for i in range(-23,24):
 x=i*.135;h=min(1.3,sqrt(3.21**2-(abs(x)+.0675)**2))
 if abs(i)==21 and not draft:
  for s in (-1,1):box('Slotted deck',(x,s*(h+.278)/2,.0275),(.132,h-.278,.055),'wood',.002)
 elif h>.5:box('Oak planks',(x,0,.0275),(.132,2*h,.055),'wood',.002)
for s in [-1,1]:
 objrail=rail('Deck rail',lambda x:(x,s*.425,0),-3.2,3.2)
 for v in objrail.data.vertices:
  p=v.co+objrail.location
  if abs(p.x)>3.19:v.co.x=copysign(sqrt(3.23**2-p.y**2),p.x)-objrail.location.x
 for j in range(-7,8):plate(j*.405,s*.425,0)
cyl('Centre bearing',(0,0,-.476),.413,.223,'edge',N=72)
parentall(col,deck)
group('03 Ports')
for i in range(4):
 t=i*pi/2;u=V((cos(t),sin(t),0));w=V((-sin(t),cos(t),0))
 socket('Port_'+str(i+1),u.x*5,u.y*5,t)
 for s in [-1,1]:
  o=rail('Approach',lambda x:(x*u.x+s*.425*w.x,x*u.y+s*.425*w.y,t),3.2,5)
  for v in o.data.vertices:
   p=v.co+o.location
   if p.dot(u)<3.21:v.co+=u*(sqrt(3.23**2-p.dot(w)**2)-p.dot(u))
 for x in [3.47,3.91,4.35,4.79]:
  sleeper(x*u.x,x*u.y,t,1.58)
  for s in (-1,1):plate(x*u.x+s*.425*w.x,x*u.y+s*.425*w.y,t)
 if not draft:
  for s in [-1,1]:
   for k in (-1,1):
    box('Socket side',u*3.209+w*(s*.794+k*.059)+V((0,0,-.282)),(.132,.032,.144),'edge',rot=Quaternion(Z,t))
    box('Socket top',u*3.209+w*(s*.794)+V((0,0,-.282+k*.059)),(.132,.086,.032),'edge',rot=Quaternion(Z,t))
if not draft:run('mechanism')
run('control')
run('scale')
spin(deck,1)
sc.frame_set(1)
b.context.view_layer.update()
run('cameras')

