import bpy as b,bmesh,sys,math,random,json
from math import *
from mathutils import Vector as V,Quaternion,Matrix
from pathlib import Path
root=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]; gear5=args[0]=='5'; revision=args[0] in ('4','5');S=3 if revision else int(args[0]); folder=root/'05b' if gear5 else root/'04' if revision else root/('03b' if S==3 else f'0{S}');folder.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene; sc.unit_settings.system='METRIC';b.context.preferences.filepaths.save_version=0
def source(name):exec(compile((root/name).read_text('utf8'),name,'exec'),globals())
pal={'iron':('393b42',.79,.45),'edge':('646064',.74,.34),'dark':('18191f',.68,.46),'rim':('92867a',.91,.29),'brass':('ba8644',.83,.32),'copper':('ac5c36',.79,.35),'wood':('603621',0,.56),'seat':('3c2319',0,.52),'face':('eadab2',.05,.5),'cyan':('20bbcd',.34,.26),'root':('193039',.58,.35),'glass':('428597',.25,.25),'floor':('958777',0,.81),'guide':('b77e45',.1,.55)}
def rgb(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
mats={}
for k,(h,metal,rough) in pal.items():
 m=b.data.materials.new(k);mats[k]=m;m.use_nodes=True;m.diffuse_color=rgb(h)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=rgb(h);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if S==1 and k not in ['floor','guide','glass']:p.inputs['Metallic'].default_value=.08;p.inputs['Base Color'].default_value=rgb('9a938c' if k not in ['dark','iron'] else '686364')
 if k=='cyan':p.inputs['Emission Color'].default_value=rgb('27f3ff');p.inputs['Emission Strength'].default_value=3
C={}
def group(k):
 global col
 if k not in C:
  C[k]=b.data.collections.new(k);sc.collection.children.link(C[k])
 col=C[k]
X=(1,0,0);Y=(0,1,0);Z=(0,0,1);O=(0,0,0)
def obj(n,mesh,c,mat=None,be=0,par=None,rot=None):
 o=b.data.objects.new(n,mesh);col.objects.link(o)
 if par:o.parent=par;o.location=V(c)-V(par.location)
 else:o.location=c
 if rot:o.rotation_mode='QUATERNION';o.rotation_quaternion=rot
 if mesh and not mesh.materials:mesh.materials.append(mats[mat])
 if be:
  md=o.modifiers.new('Edge radius','BEVEL');md.width=be;md.segments=2 if S<3 else 3;md.harden_normals=True
  md=o.modifiers.new('Face normals','WEIGHTED_NORMAL');md.keep_sharp=True
 if not mesh:o.empty_display_type='PLAIN_AXES';o.empty_display_size=.085
 return o
def empty(n,c):return obj(n,None,c)
cache={}
def primitive(key,fn):
 if key not in cache:
  bm=bmesh.new();bm.loops.layers.uv.new('UVMap');fn(bm)
  me=b.data.meshes.new(key[0]);bm.to_mesh(me);bm.free();cache[key]=me
 return cache[key]
def box(n,c,d,k='iron',be=.006,par=None,rot=None):
 def make(bm):
  bmesh.ops.create_cube(bm,size=1,calc_uvs=True)
  for v in bm.verts:v.co=V([v.co[i]*d[i]for i in range(3)])
 return obj(n,primitive(('Block',tuple(d),k),make),c,k,min(be,min(d)*.24),par,rot)
def cyl(n,c,r,l,k='iron',ax=Z,be=.004,par=None,N=40,r2=None):
 def make(bm):
  bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=N,radius1=r,radius2=r2 if r2 is not None else r,depth=l,calc_uvs=True)
  for f in bm.faces:f.smooth=len(f.verts)==4 and N>10
 return obj(n,primitive(('Lathe',r,l,k,N,r2),make),c,k,min(be,l*.21,r*.24),par,V(ax).to_track_quat('Z','Y'))
def bar(n,a,d,r,k='iron',par=None,N=20):
 a=V(a);d=V(d);return cyl(n,(a+d)/2,r,(d-a).length,k,d-a,.001,par,N)
def ball(n,c,r,k='iron',par=None):
 return obj(n,primitive(('Ball',r,k),lambda bm:bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=r,calc_uvs=True)),c,k,0,par)
def mesh(n,c,verts,faces,k,be=0,par=None):
 me=b.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
 return obj(n,me,c,k,be,par)
def ring(n,c,r,w,k='iron',ax=Y,par=None):
 def make(bm):
  N=48;M=10
  vv=[bm.verts.new(((r+w*cos(j*tau/M))*cos(i*tau/N),(r+w*cos(j*tau/M))*sin(i*tau/N),w*sin(j*tau/M)))for i in range(N)for j in range(M)]
  for i in range(N):
   for j in range(M):
    f=bm.faces.new([vv[a%N*M+q%M]for a,q in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]]);f.smooth=True
 return obj(n,primitive(('Ring',r,w,k),make),c,k,0,par,V(ax).to_track_quat('Z','Y'))
def archroof():
 vs=[];fs=[]
 for x in [.47 if S>=2 else -.04,1.99]:
  for side in [0,1]:
   for i in range(25):
    y=(i-12)*.073;vs.append((x,y,2.77-.17*y*y-side*.055))
 for base in [0,25]:
  for i in range(24):
   a=base+i;fs.append((a,a+1,a+51,a+50))
 for base in [0,50]:
  for i in range(24):
   a=base+i;fs.append((a,a+1,a+26,a+25))
 for a in [0,24]:fs.append((a,a+25,a+75,a+50))
 mesh('Canopy',O,vs,fs,'iron',.008)
group('01 Frame')
box('Main sill',(-.48,0,1.043),(2.97,1.46,.136),'iron',.019)
for s in (-1,1):
 box('Frame web',(-.53,.256*s,.821),(2.72,.092,.37),'dark')
 box('Foot step',(1.43,.74*s,.581),(.83,.255,.065),'edge')
 box('Cab sill',(1.48,.63*s,.835),(.905,.16,.09),'iron')
 box('Entry bulkhead',(.846,.684*s,1.448),(.306,.13,.824),'iron',.023)
 for x in [(.534 if S>=2 else .12),.943,1.861]:box('Canopy post',(x,.686*s,1.946),(.064,.061,1.40),'dark')
 box('Cab back quarter',(1.839,s*.663,1.23),(.145,.116,.858),'iron')
box('Rear wall',(1.899,0,1.16),(.079,1.43,.85),'iron',.022)
box('Footwell',(1.437,0,.802),(.878,1.27,.086),'edge')
box('Control stand',(.88,0,1.419),(.225,1.272,.638),'iron',.028)
box('Buffer plank',(-1.986,0,.863),(.147,1.64,.338),'iron',.015)
box('Rear buffer',(1.964,0,.803),(.088,1.46,.21))
archroof()
group('02 Boiler')
cyl('Pressure shell',(-.873,0 if S==1 else .043,1.552),.466,2.01,'iron',X,.028,N=80)
cyl('Service hatch',(-1.922,0 if S==1 else .043,1.552),.397,.103,'dark',X,.019,N=64)
for x in [-1.83,-1.318,-.52,.053]:cyl('Boiler strap',(x,0 if S==1 else .043,1.552),.48,.059,'edge',X,.006,N=80)
cyl('Safety relief',(-1.563,0,2.134),.079,.268,'brass')
box('Exchanger',(-.786,-.491,1.591),(.46,.196,.38),'brass',.032)
group('03 Running gear')
wheels=[-1.071,.39];R=.479 if S>=2 else .499
for i,x in enumerate(wheels):
 par=empty('Axle_'+str(i),(x,0,R));cyl('Axle',(x,0,R),.087,1.242,'edge',Y,par=par)
 for s in (-1,1):
  y=(.425 if S>=2 else .501)*s
  if S==1:ring('Wheel tyre',(x,y,R),.444,.055,'rim',Y,par)
  if S==1:ring('Wheel casting',(x,y,R),.392,.046,'iron',Y,par)
  cyl('Wheel boss',(x,y,R),.125,.262,'iron',Y,.009,par)
  for j in range(10):
   a=j*tau/10
   box('Spoke',(x+.248*cos(a),y,R+.248*sin(a)),(.301,.097,.069),'iron',.009,par,Quaternion(Y,-a))
for s in (-1,1):
 pivot=empty('SideRod_'+str(s),(wheels[0],s*.693,R-.174))
 box('Side rod',(-.3405,s*.693,R-.174),(1.461,.074,.079),'rim',.014,pivot)
 for x in wheels:cyl('Rod end',(x,s*.693,R-.174),.093,.101,'edge',Y,.007,pivot)
group('04 Vein reservoir')
jar=(.155,-.572,1.823) if S==1 else (.154,-.666,1.823)
cyl('Glass sleeve',jar,.286,1.068,'glass',Z,.006,N=80)
for z in [1.274,2.366]:cyl('Bronze collar',(*jar[:2],z),.331,.117,'brass',Z,.011,N=80)
for j in range(6):
 a=tau*j/6
 bar('Guard',(jar[0]+.297*cos(a),jar[1]+.297*sin(a),1.32),(jar[0]+.297*cos(a),jar[1]+.297*sin(a),2.32),.018,'brass')
if S>=2:source('detail3.py' if S>=3 else 'detail.py')
if S>=3:source('finish.py')
if revision:source('revision.py')
if gear5:source('bearings.py')
source('views.py')
