import bpy as b,bmesh,math,os
from math import sin,cos,pi
from mathutils import Vector
os.chdir(os.path.dirname(os.path.abspath(__file__)))
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC'
b.context.preferences.filepaths.save_version=0
mats={}
import random,json,gzip,runpy,sys
from pathlib import Path
random.seed(802)
palette={'Oak':(.255,.107,.04),'Beam':(.092,.034,.012),'Cut':(.41,.208,.084),'Pewter':(.13,.116,.099),'Copper':(.6,.21,.069),'gold':(.77,.47,.136),'Clay':(.48,.149,.063),'Wool':(.125,.22,.215),'Wine':(.36,.028,.022),'Flax':(.76,.528,.276),'Slate':(.075,.115,.155),'Lime':(.684,.56,.395)}
for name,rgb in palette.items():
 metal=.79 if name in ('Pewter','Copper','gold') else 0
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1);m.metallic=metal;m.roughness= .282 if metal else .73
 n=m.node_tree.nodes;link=m.node_tree.links.new;p=n.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=m.roughness
 def node(kind,x):
  a=n.new('ShaderNode'+kind);a.location=(x,100);return a
 tex=node('TexCoord',-1200);v=node('VectorMath',-1000);v.operation='MULTIPLY';v.inputs[1].default_value=(1,8,7) if name in ('Oak','Beam','Cut') else (1,1,1)
 noise=node('TexNoise',-780);noise.inputs['Scale'].default_value=17 if name=='Copper' else 9 if name in ('Paver','Lime','Cut') else 78;noise.inputs['Detail'].default_value=6
 ramp=node('ValToRGB',-510)
 for e,t,mul in zip(ramp.color_ramp.elements,[.26,.74],[.6,1.24]):
  e.position=t;e.color=(*[x*mul for x in rgb],1)
 link(tex.outputs['Object'],v.inputs[0]);link(v.outputs[0],noise.inputs[0]);link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs[0])
 bump=node('Bump',-200);bump.location.y=-180;bump.inputs['Distance'].default_value= .017 if name in ("Paver","Lime","Cut") else .0007
 link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
 if name=='Amber':p.inputs['Emission Color'].default_value=(1,.39,.066,1);p.inputs['Emission Strength'].default_value=2.3
 mats[name]=m
objs=[]
def loft(rows,mat,bevel=0,loop=False):
 bm=bmesh.new();rings=[[bm.verts.new(Vector(q)*.01) for q in row] for row in rows]
 if not loop:
  bm.faces.new(rings[0]);bm.faces.new(rings[-1])
 for a,c in zip(rings,rings[1:]+rings[:int(loop)]):
  for j in range(len(a)):bm.faces.new([a[j-1],a[j],c[j],c[j-1]])
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 if bevel:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel*.01,segments=1,affect='EDGES',clamp_overlap=True)
 bmesh.ops.triangulate(bm,faces=list(bm.faces))
 assert all(e.is_manifold for e in bm.edges)
 bm.verts.index_update();base=len(verts)
 verts.extend(tuple(u.co) for u in bm.verts)
 faces.extend((mat,tuple(base+u.index for u in f.verts)) for f in bm.faces);bm.free()
def slab(poly,y,d,m,bv=.1):
 loft([[(x,Y,z) for x,z in poly] for Y in (y-d/2,y+d/2)],m,bv)
def box(x,y,z,w,d,h,m,bv=.06):
 slab([(x+a*w/2,z+c*h/2) for a,c in [(-1,-1),(1,-1),(1,1),(-1,1)]],y,d,m,bv)
def lathe(x,y,z,profile,m,axis='z',N=16):
 def pt(a,t):
  u=t*cos(a);v=t*sin(a)
  return (u,v,0) if axis=='z' else (0,u,v) if axis=='x' else (u,0,v)
 loft([[tuple(Vector((x,y,z))+Vector(pt(j*2*pi/N,t))+Vector({'z':(0,0,h),'x':(h,0,0),'y':(0,h,0)}[axis])) for j in range(N)] for h,t in profile],m)
def ring(x,y,z,R,r,m,N=24):
 loft([[(x+(R+r*cos(k*pi/4))*cos(j*2*pi/N),y+r*sin(k*pi/4),z+(R+r*cos(k*pi/4))*sin(j*2*pi/N)) for k in range(8)] for j in range(N)],m,loop=True)
def tube(path,r,m,N=10,closed=False):
 path=[Vector(pt) for pt in path]
 rows=[]
 for j,p in enumerate(path):
  T=(path[(j+1)%len(path) if closed else min(j+1,len(path)-1)]-path[j-1 if closed or j else 0]).normalized()
  if not j:U=T.orthogonal().normalized()
  V=T.cross(U).normalized();U=V.cross(T).normalized()
  rows.append([p+r*(U*cos(2*pi*k/N)+V*sin(2*pi*k/N)) for k in range(N)])
 loft(rows,m,loop=closed)
def rod(a,c,r,m):tube([a,c],r,m,8)

def start():
 global verts,faces
 verts=[];faces=[]
def finish(name,offset=(0,0,0)):
 d=b.data.meshes.new(name);d.from_pydata(verts,[],[f for k,f in faces]);d.update()
 o=b.data.objects.new(name,d);s.collection.objects.link(o)
 for key in dict.fromkeys(k for k,f in faces):d.materials.append(mats[key])
 for p,(k,f) in zip(d.polygons,faces):p.material_index=d.materials.find(k)
 o.location=Vector(offset)*.01
 uv=d.uv_layers.new(name='UV0')
 for p in d.polygons:
  axes=sorted(sorted(range(3),key=lambda j:abs(p.normal[j]))[:2])
  for i in p.loop_indices:
   q=d.vertices[d.loops[i].vertex_index].co
   uv.data[i].uv=[q[j]/.69 for j in axes]
 return o
def hoop(x,y,z,R,r,m,N=16):
 loft([[(x+(R+r*cos(k*pi/3))*cos(j*2*pi/N),y+(R+r*cos(k*pi/3))*sin(j*2*pi/N),z+r*sin(k*pi/3)) for k in range(6)] for j in range(N)],m,loop=True)
def pot(x,y,z,R,h,m,jug=True,handle=1):
 if jug:
  profile=[(0,.54),(.055,.6),(.094,.55),(.24,.86),(.44,1),(.62,.95),(.76,.69),(.82,.42),(.947,.4),(.985,.52),(1,.51),(1,.39),(.83,.335),(.72,.52)]
 else:profile=[(0,.46),(.09,.5),(.12,.45),(.28,.69),(.78,.97),(.93,.99),(1,1.04),(1,.94),(.75,.875),(.34,.605),(.22,.37)]
 lathe(x,y,z,[(a*h,r*R) for a,r in profile],m,N=18)
 trim={'Copper':'gold','gold':'Copper','Slate':'Flax','Clay':'Lime','Lime':'Slate'}.get(m,'gold')
 if jug:
  hoop(x,y,z+h*.60,R*.96,.58,trim)
  if handle:tube([(x+handle*R*u,y,z+h*v) for u,v in [(.37,.88),(.86,.91),(1.2,.89),(1.37,.82),(1.36,.71),(1.23,.62),(.89,.51)]],R*.095,m,7)
 else:
  hoop(x,y,z+h*.81,R*.982,.54,trim)
def cloth(x,y,z,w,m):
 for j in range(3):
  box(x,y,z+1.73+3.46*j,w-j*.58,29-j*.65,3.46,m,1.32)
 for sign in (-1,1):box(x+sign*w*.325,y,z+5.19,1.28,29.3,10.38,'Flax',.27)
def yard(y):return -203.4+.074*(590-y)+.09*max(0,-y-570)
def barrel(x,y,R,H):
 start()
 for i in range(16):
  a=i*pi/8+.005;c=(i+1)*pi/8-.005
  loft([[(radius*cos(t),radius*sin(t),h*H) for t,radius in [(a,R*r),(c,R*r),(c,R*r-2.7),(a,R*r-2.7)]] for h,r in [(0,.845),(.21,.945),(.5,1),(.79,.945),(1,.845)]],'Oak' if i%4 else 'Cut',.16)
 for h,r in [(.065,.876),(.24,.952),(.76,.952),(.935,.876)]:
  lathe(0,0,0,[(h*H-2,R*r+1.13),(h*H+2,R*r+1.13)],'Pewter')
  lathe(0,-R*r-1,h*H,[(-.64,.52),(.4,.72)],'Pewter','y',6)
 lathe(0,0,H-4,[(0,R*.8),(1.5,R*.8)],'Cut')
 for j in range(-2,3):box(0,j*R*.25,H-2.51,2*R*math.sqrt(.78**2-(j*.25)**2),.34,.1,'Beam',0)
 lathe(0,-R, H/2,[(-1,3),(1,3)],'Beam','y',10)
 finish('Cask',(x,y,yard(y)-4))
def crate(x,y,z,w,d,h):
 start()
 for k in range(5):box(0,(k-2)*d/5,h-1.6,w,d/5-.42,3.2,'Cut',.25)
 for sign in (-1,1):
  for j in range(4):
   box(0,sign*(d/2-1.5),(j+.5)*h/4,w-6,3,h/4-.35,'Oak',.21)
   box(sign*(w/2-1.5),0,(j+.5)*h/4,3,d,h/4-.35,'Oak',.21)
  for side in (-1,1):
   box(side*(w*.5-4),sign*d/2,h/2,7,5,h,'Cut',.32)
   for a in [4,h-4]:lathe(side*(w*.5-4),sign*(d/2+2.55),a,[(-.42,.84),(.42,.84)],'Pewter','y',6)
  slab([(-w/2+7,2),(-w/2+7,10),(w/2-7,h-2),(w/2-7,h-10)],sign*(d*.5+1),3,'Cut',.18)
 finish('Crate',(x,y,z))
def basket(x,y,R,H):
 start()
 lathe(0,0,0,[(0,R*.7),(H,R),(H,R-2),(3,R*.7-2)],'Cut')
 for j in range(12):hoop(0,0,(j+.5)*H/12,R*(.7+.3*(j+.5)/12),1.26,'Flax' if j%3 else 'Oak')
 for j in range(12):
  a=j*pi/6
  rod((R*.7*cos(a),R*.7*sin(a),0),(R*cos(a),R*sin(a),H),1.37,'Cut')
 tube([(R*cos(a*pi/12),0,H-1+R*1.14*sin(a*pi/12)) for a in range(13)],1.7,'Oak',8)
 finish('Basket',(x,y,yard(y)-2))
def yardset():
 barrel(1144,-822,32,89);barrel(1146,-749,29,78)
 crate(1142,-895,yard(-895)-5,66,54,53)
 crate(1141,-895,yard(-895)+48,54,48,44)
 basket(1144,-596,23,44);basket(1141,-657,19,38)
 start()
 for j in range(12):
  a=j*pi/6
  lathe(0,10*cos(a),12+10*sin(a),[(-43+random.uniform(-5,5),2.72),(44+random.uniform(-4,4),2.39)],'Cut' if j%3 else 'Oak','x',7)
 for x in [-26,26]:
  for dx in [-1,1]:tube([(x+dx,13*cos(a*pi/7),12+13*sin(a*pi/7)) for a in range(14)],1.08,'Flax',6,True)
 finish('Bundle',(1354,-695,-17.6+1.709))
 start()
 rod((0,0,0),(0,18,0),1.75,'Pewter')
 for i in range(4):tube([(13*cos(j*pi/10),3.7+i*3.25,28*sin(j*pi/10)-30) for j in range(20)],1.73,'Flax',7,True)
 tube([(3,9,-2),(8,12,-16),(10,15,-42),(13,15,-62),(9,17,-73)],1.55,'Flax',7)
 finish('Rope',(1134.2,-981.3,116))
def shop(i,origin):
 start()
 if i==0:
  for j,x in enumerate([-90,-47,0,47,90]):
   if j==1:
    pot(x,0,0,17,22,'Slate',False);continue
   pot(x,0,0,15,48+j%3*13,['Clay','Slate','Lime'][j%3],True,1 if j<3 else -1)
 elif i==1:
  for j,x in enumerate((-89,-46,-3)):
   for k in range(4+j):cloth(x,0,10.53*k,41,['Wine','Wool','Lime','Clay'][(k+j)%4])
  pot(43,0,0,17,57,'Slate',True,-1);pot(89,0,0,16,45,'Clay',True,-1)
 elif i==2:
  for j,(x,R,h) in enumerate([(-91,15,51),(-44,16,55),(4,18,79),(52,14,55),(93,13,39)]):
   if j==3:
    pot(x,0,0,17,24,'gold',False);continue
   pot(x,0,0,R,h,'Copper' if j%2==0 else 'gold',True,1 if j<3 else -1)
   if j in (0,2,4):lathe(x,0,h,[(0,R*.53),(1,R*.59),(4,3.8),(5,1.66),(7,2.4),(8,1)],'gold')
 else:
  for j,m in enumerate(['Wine','Clay','Flax','Wool','Wine','Slate']):
   x=-100+j*20;h=53+j%3*9
   lathe(x,0,0,[(0,9),(h,9),(h+1,8),(h+1,3),(h-2,3)],m,N=12)
   for u in (9,40):lathe(x,0,u,[(0,9.3),(2,9.3)],'Flax',N=12)
  for k in range(3):cloth(35,0,10.53*k,43,['Wine','Flax','Wool'][k])
  pot(86,0,0,16,56,'Copper',True,-1)
 finish('Shop'+str(i),origin)
anchors=[(-1548.2,1855,164),(-236.3,2059,-15.7),(-882.6,1919.7,91.1),(-1604.6,557.5,184)]
for i,q in enumerate(anchors):shop(i,q)
yardset()
crate(1370,-627,-17.6,51,48,39)
start()
for i in range(5):hoop(0,0,1.343+i*2.35,14+i%2,1.55,'Flax')
tube([(14,0,10),(17,7,6),(15,17,2),(9,20,1.6),(-3,19,1.6)],1.49,'Flax',7)
finish('Coil',(1325,-631,-17.6))
b.context.view_layer.update()
objects=list(s.objects)
def export(name,group):
 raw={}
 for obj in group:
  d=obj.data;W=obj.matrix_world
  cache={}
  for f in d.polygons:
   key=d.materials[f.material_index].name
   p,n,shade,t,u=raw.setdefault(key,[[],[],[],[],[]])
   ids=[]
   for j in f.loop_indices:
    idx=d.loops[j].vertex_index
    norm=tuple(round(q,7) for q in f.normal)
    tex=tuple(round(q,8) for q in d.uv_layers.active.data[j].uv)
    token=key,idx,norm,tex
    if token not in cache:
     cache[token]=len(p)
     p.append([round(v*100,6) for v in W@d.vertices[idx].co]);n.append(norm);shade.append(.96);u.append(tex)
    ids.append(cache[token])
   t.append(ids[::-1])
 runpy.run_path('../../trade/repair_uv.py')['repair'](raw,False)
 with gzip.open(name+'.json.gz','wt',compresslevel=2) as file:json.dump(raw,file,separators=(',',':'),allow_nan=False)
for label,group in [('Shops',[o for o in objects if o.name.startswith('Shop')]),('Yard',[o for o in objects if not o.name.startswith('Shop')]),('Props',objects)]:export(label,group)
exec(Path('verify.py').read_text(encoding='utf-8-sig'))
s.world=b.data.worlds.new('Studio');s.world.color=(.5,.57,.67)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(1.11,-.38,-.1);sun.data.energy=3.5;sun.data.angle=.22;sun.data.color=(1,.86,.68)
b.ops.object.camera_add(location=(1,-4,2))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO'
s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=True
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('B02.blend'),compress=True)
exec(Path('preview.py').read_text(encoding='utf-8-sig'))


