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
palette={'Oak':(.255,.107,.04),'Beam':(.092,.034,.012),'Cut':(.41,.208,.084),'Pewter':(.13,.116,.099),'Copper':(.6,.21,.069),'gold':(.77,.47,.136),'Clay':(.48,.149,.063),'Wool':(.125,.22,.215),'Wine':(.29,.042,.032),'Flax':(.81,.496,.171),'Slate':(.075,.115,.155),'Lime':(.684,.56,.395)}
for name,rgb in palette.items():
 metal=.79 if name in ('Pewter','Copper','gold') else 0
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1);m.metallic=metal;m.roughness= .282 if metal else .73
 n=m.node_tree.nodes;link=m.node_tree.links.new;p=n.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=m.roughness
 def node(kind,x):
  a=n.new('ShaderNode'+kind);a.location=(x,100);return a
 tex=node('TexCoord',-1200);v=node('VectorMath',-1000);v.operation='MULTIPLY';v.inputs[1].default_value=(1,8,7) if name in ('Oak','Beam','Cut') else (1,1,1)
 noise=node('TexNoise',-780);noise.inputs['Scale'].default_value=17 if name=='Copper' else 7 if name in ('Beam','Oak','Cut') else 65;noise.inputs['Detail'].default_value=6
 ramp=node('ValToRGB',-510)
 for e,t,mul in zip(ramp.color_ramp.elements,[.26,.74],[.6,1.24]):
  e.position=t;e.color=(*[x*mul for x in rgb],1)
 link(tex.outputs['Object'],v.inputs[0]);link(v.outputs[0],noise.inputs[0]);link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs[0])
 bump=node('Bump',-200);bump.location.y=-180;bump.inputs['Distance'].default_value= .0011 if name in ("Paver","Lime","Cut") else .0007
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
def slab(poly,y,d,m,bv=0):
 loft([[(x,Y,z) for x,z in poly] for Y in (y-d/2,y+d/2)],m,bv)
def box(x,y,z,w,d,h,m,bv=0):
 slab([(x+a*w/2,z+c*h/2) for a,c in [(-1,-1),(1,-1),(1,1),(-1,1)]],y,d,m,bv)
def lathe(x,y,z,profile,m,axis='z',N=16):
 def pt(a,t):
  u=t*cos(a);v=t*sin(a)
  return (u,v,0) if axis=='z' else (0,u,v) if axis=='x' else (u,0,v)
 loft([[tuple(Vector((x,y,z))+Vector(pt(j*2*pi/N,t))+Vector({'z':(0,0,h),'x':(h,0,0),'y':(0,h,0)}[axis])) for j in range(N)] for h,t in profile],m)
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
     p.append([round(v*100,6) for v in W@d.vertices[idx].co]);n.append(norm);shade.append(.91 if key=="Flax" else .96);u.append(tex)
    ids.append(cache[token])
   t.append(ids[::-1])
 runpy.run_path('../../trade/repair_uv.py')['repair'](raw,False)
 with gzip.open(name+'.json.gz','wt',compresslevel=2) as file:json.dump(raw,file,separators=(',',':'),allow_nan=False)

def rail(a,c,w,m):
 a,c=Vector(a),Vector(c);t=(c-a).normalized()
 u=t.orthogonal().normalized()*w/2;v=t.cross(u)
 loft([[p+u*j+v*k for j,k in [(-1,-1),(1,-1),(1,1),(-1,1)]] for p in (a,c)],m)

start()
for sign in [-1,1]:
 x=sign*76
 for side in (-1,1):
  y=side*26
  box(x,y,39,13,12,78,'Beam',.54)
  box(x,y,9,13.4,12.4,4,'Pewter')
  box(x,y+side*6,21,6,2,6,'Cut')
  lathe(x,y+side*6,69,[(-.86,1.66),(.86,1.66)],'Oak','y',8)
 box(x,0,20,10,57,12,'Oak')
 box(x,0,73,11,69,10,'Oak')
 box(0,sign*26,20,146,7,10,'Oak')
 box(0,sign*26,69,149,7,15,'Oak')
 box(sign*94,0,83,12,74,10,'Oak',.48)
for j in range(5):box(0,(j-2)*14.8,83,176,14.8,10,'Cut' if j%3 else 'Oak',.29)
for j in range(4):box(0,(j-1.5)*12,26.8,138,11.8,3.6,'Cut',.24)
for j in range(10):box(-79+j*17.3,-29,88,2.6,2.6,.04,'Beam')
box(-46,-41.8,77,43,9.6,22,'Oak',.53)
for x in [-59,-33]:lathe(x,0,76,[(-47,2.35),(-27,2.35)],'Pewter','y',8)
lathe(-46,0,76,[(-55,4),(-49,4),(-48,5),(-46,5)],'Beam','y',10)
lathe(-46,-52,76,[(-20,1.43),(-18,1.66),(-17,1.06),(10,1.06),(11,1.66),(13,1.43)],'Cut',N=8)
box(7,1,89.65,137,19,3.3,'Cut',.21)
for x in [-63,77]:box(x,1,89.2,3,7,2.6,'Beam')
for i in range(4):
 x=-33+16*i;y=17+4*cos(i*8)
 rows=[]
 for j in range(10):
  t=j*.66;r=1.96-.098*j
  rows.append([(x+r*sin(t)+dx,y+v,89.96-r*cos(t)) for dx,v in [(-.08,-1.2),(.08,-1.2),(.08,1.2),(-.08,1.2)]])
 loft(rows,'Flax')
bench=finish('Bench')
start()
box(0,0,.62,31,7.8,1.24,'Pewter',.19)
for y in [-3.44,3.44]:
 slab([(-14,1),(-10,2.5),(-5,3),(-2,6.1),(2,6.3),(7,2.4),(14,1.26),(14,.9),(-14,.9)],y,.72,'Pewter')
slab([(-13,1),(-13,3),(-10,8),(-12,12),(-14,13),(-14,14.4),(-10,14.4),(-7,12),(-6,9),(-8,4),(-6,2),(-6,1)],0,3.65,'Oak')
slab([(3.7,1),(-6,12),(-4.3,12),(5.4,1)],0,5.3,'Pewter')
slab([(3,4),(-2,10),(.1,10),(5,4)],0,4.32,'Cut')
lathe(10,0,0,[(1.1,2.4),(1.6,2.6),(2.3,1.36),(3.8,2.35),(5,2.51),(6.38,1.62),(6.62,.65)],'Beam',N=10)
lathe(0,0,4.5,[(-4,.85),(4,.85)],'gold','y',8)
lathe(-4,0,6.4,[(-2.2,1.2),(2.2,1.2)],'gold','y',8)
plane=finish('Plane')
start()
for x in (-112,112):
 box(x,0,5,12,63,10,'Beam',.45)
 for y in [-27,27]:box(x,y,44,8,7,88,'Beam',.3)
 for z in [37,69]:box(x,0,z,9,62,6,'Oak',.28)
for k in range(3):
 for j in range(4):
  for q in range(3):
   if k==2 and j==3 and q==0:continue
   length=264+16*sin((j*7+q*4+k)*88)
   x=4*cos(q+3*j+k);y=15*(q-1);z=[10,40,72][k]+j*5.4
   profile=[(-7.35,0),(7.35,0),(7.35,5.08),(7,5.4),(-7,5.4),(-7.35,5.08)]
   loft([[(x+dx,y+v,z+u) for v,u in profile] for dx in [-length/2,length/2]],'Cut' if (j+q+k)%3 else 'Oak')
stack=finish('Stack')
start()
for sign in [-1,1]:
 x=sign*79
 box(x,0,4,10,56,8,'Beam',.49)
 box(x,9,91,8,9,176,'Oak',.35)
 rail((x,-23,7),(x,8,49),5.6,'Beam')
 for y,z in [(-6,124),(9,158)]:
  box(x,2,z,7,33,8,'Beam',.42)
  lathe(x,y,z,[(-5,3),(5,3)],'gold','x',8)
for z in [21,103,170]:box(0,11,z,156,6,8,'Beam')
for y,z in [(-6,124),(9,158)]:lathe(0,y,z,[(-87,2.45),(87,2.45)],'Cut','x',10)
for x,m,h in [(-48,'Flax',49),(0,'Wine',28),(48,'Wool',40)]:
 lathe(x,-6,124,[(-22,8.2),(-21.5,9),(21.5,9),(22,8.2)],m,'x',16)
 for q in [-1,1]:lathe(x+q*22,-6,124,[(-.31,5),(.31,5)],'Cut','x',10)
 rows=[]
 for y,z in [(-14,125),(-15,113),(-16,88),(-16,h+12),(-16,h)]:
  row=[(x+u,y+(.05 if abs(u)<=4 else .43)*cos(u*.41),z) for u in [-21,-16,-10,-4,4,10,16,21]]
  rows.append(row+[(a,b0+.96,c) for a,b0,c in row[::-1]])
 loft(rows,m)
 alt='Flax' if m!='Flax' else 'Wine'
 for z in [h+3,h+7]:box(x,-15.86,z,42,1.3,1.6,alt)
 for u in range(-19,20,4):box(x+u,-15.86,h-1,1.13,1.16,4,alt)
 for z in range(h+20,111,20):
  offset=max(0,z-88)/25
  slab([(x-4,z),(x,z+6),(x+4,z),(x,z-6)],-16+offset,.64,alt)
lathe(0,9,158,[(-69,8.6),(-68,9.1),(68,9.1),(69,8.6)],'Wine','x',16)
for x in [-68,68]:lathe(x,9,158,[(-1,9.26),(1,9.26)],'Flax','x',16)
rolls=finish('Rolls')
b.context.view_layer.update()
for o in [bench,plane,stack,rolls]:export(o.name,[o])
layout={'120':{'Bench':[0,0,0],'Plane':[28,1,91.3],'Stack':[0,106,0]},'121':{'Rolls':[0,0,0]}}
Path('layout.json').write_text(json.dumps(layout,indent=2))
exec(Path('verify.py').read_text(encoding='utf-8-sig'))
plane.location=(.28,.01,.913);stack.location.y=1.06;rolls.location.x=5
s.world=b.data.worlds.new('Studio');s.world.color=(.6,.66,.72)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.82,-.63,-.1);sun.data.energy=3.45;sun.data.angle=.21;sun.data.color=(1,.86,.68)
b.ops.object.camera_add(location=(2,-6,3))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO'
s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=True
s.render.resolution_percentage=100
def frame(name,center,delta,width,w,h):
 cam.location=Vector(center)+Vector(delta)
 cam.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=width
 s.render.resolution_x=w;s.render.resolution_y=h;s.render.filepath='//'+name+'.png'
frame('Joinery',(0,.51,.51),(3,-6,4),3.7,1050,650)
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('B06.blend'),compress=True)
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
ground=b.data.materials.new('Studio');ground.diffuse_color=(.21,.177,.14,1);b.context.object.data.materials.append(ground)
b.ops.render.render(write_still=True)
frame('Rolls',(5,0,.9),(1.8,-6,1.71),2.33,710,710)
b.ops.render.render(write_still=True)
frame('Plane',(.28,0,.973),(.8,-2,1.1),.55,720,420)
b.ops.render.render(write_still=True)



