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
palette={'Oak':(.255,.107,.04),'Beam':(.092,.034,.012),'Cut':(.41,.208,.084),'Pewter':(.13,.116,.099),'Copper':(.6,.21,.069),'gold':(.77,.47,.136),'Clay':(.48,.149,.063),'Wool':(.125,.22,.215),'Wine':(.36,.028,.022),'Flax':(.81,.496,.171),'Slate':(.075,.115,.155),'Lime':(.684,.56,.395)}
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
def counter(W,D,H,y):
 for side in (-1,1):
  x=side*(W/2-8)
  for t in (-1,1):
   box(x,y+t*(D/2-8),(H-5)*.5,10,10,H-5,'Beam',.36)
   box(x,y+t*(D/2-8),6,10.5,10.5,4,'Pewter')
  box(x,y,22,6,D-12,7,'Oak')
  box(x,y,H-12,7,D-8,14,'Oak')
  box(0,y+side*(D/2-8),H-11,W-14,6,12,'Cut')
 box(0,y,22,W-16,6,6,'Beam')
 for i in range(5):box(0,y+(i-2)*D/5,H-2.5,W,D/5-(0 if i in (0,4) else .18),5,'Oak' if i%2 else 'Cut',.38)
def parcel(x,y,z,w,d,h,m):
 box(x,y,z+h/2,w,d,h,m,1.3)
 twine='Beam' if m=='Flax' else 'Flax'
 box(x,y,z+h/2,1.38,d+.56,h+.66,twine)
 box(x,y,z+h/2,w+.58,1.28,h+.52,twine)
 for t in (-1,1):
  rail((x,y,z+h+.31),(x+t*4,y+t*3,z+h+.3),.82,twine)
 lathe(x,y,z+h+.21,[(0,1.91),(.79,1.63)],'Wine',N=8)
def canopy():
 for sign in (-1,1):
  x=sign*111
  for y,h in [(-51,197),(58,238)]:
   box(x,y,h/2,7,7,h,'Beam')
   box(x,y,h-12,7.6,7.6,5,'Pewter')
   box(x,y,13,7.7,7.7,7,'Pewter')
   rail((x,y,h-39),(x,y+(-27 if y>0 else 28),h+(-19 if y>0 else 4)),5,'Oak')
  rail((x,-62,191),(x,61,233),5,'Oak')
 for y,h in [(-59,195),(59,238)]:box(0,y,h,236,5,5,'Beam')
 for i in range(12):
  x=-120+20*i
  rows=[]
  for y,z in [(-65,199),(-30,208),(6,219),(38,232),(65,245)]:
   rows.append([(x,y,z),(x+20,y,z),(x+20,y,z-1.6),(x,y,z-1.6)])
  loft(rows,'Flax')
  slab([(x,199),(x+20,199),(x+20,187),(x+16,183),(x+10,181),(x+4,183),(x,187) ],-63.89,2,'Flax')
  slab([(x,190),(x+5,186),(x+10,185),(x+15,186),(x+20,190),(x+20,188),(x+15,184),(x+10,183),(x+5,184),(x,188)],-64.91,.16,'Clay')

def drape(x,w,m,length):
 profile=[(8,87),(-53,87),(-57,84),(-59,82),(-59,82-length),(-57,82-length),(-57,81),(-52,85),(8,85)]
 loft([[(u,y,z) for y,z in profile] for u in [x-w/2,x+w/2]],m)
 for v in (4,8):box(x,-59,82-length+v,w,2.4,1.3,'Flax')
 for k in range(9):box(x+w*(k-4)/9,-58,81-length,1.24,1.1,4,'Flax')
start()
counter(210,88,85,-11)
for j in range(12):box((j-5.5)*15,-43,49,14.7,3,54,'Oak' if j%3 else 'Cut')
box(0,-46,24,188,5,6,'Beam')
canopy()
for i,m in enumerate(['Wine','Wool','Clay']):
 x=-76+i*47
 drape(x,40,m,[41,55,33][i])
 for j in range(3+i):
  box(x,-19,90+6*j,38-j*.45,34,6,['Lime','Wool','Wine','Flax','Clay'][(j+i)%5],1.84)
for j,m in enumerate(['Wool','Flax','Wine','Lime','Clay']):
 x=51+j%3*20;y=12-(j//3)*26;h=53+(j*13)%26
 lathe(x,y,85,[(0,9.5),(h,9.5),(h,3.8),(h-3,3.8)],m,N=10)
 for z in (10,h-10):lathe(x,y,85+z,[(0,9.8),(2,9.8)],'Beam' if m=='Flax' else 'Flax',N=10)
cloth=finish('Counter')
start()
for sign in (-1,1):
 x=sign*60.6
 for poly in [[(-37.5,0),(-30.5,0),(13,105),(6,105)],[(30.5,0),(37.5,0),(13,105),(6,105)]]:
  loft([[(u,y,z) for y,z in poly] for u in (x-4,x+4)],'Beam',.42)
 for y in (-33,33):box(x,y,3,7.94,9,6,'Pewter')
 lathe(x,9,99,[(-4.4,2.1),(4.4,2.1)],'Pewter','x',8)
for i in range(3):
 y=-13+i*12;h=14+i*34
 box(0,y,h-2.1,121,37,4.2,'Oak',.4)
 box(0,y-18,h+.7,117,3,7,'Cut',.34)
 box(0,y+17,h+3,115,3,9,'Beam')
 for j in range(3):
  parcel(36*(j-1),y,h+.33,32-j,25+(i+j)%3,21.67 if i==2 and j==0 else 15+(j+i)%3*2,['Flax','Cut','Lime','Flax'][(i+j)%4])
post=finish('Rack')
b.context.view_layer.update()
for o in [cloth,post]:export(o.name,[o])
exec(Path('verify.py').read_text(encoding='utf-8-sig'))
cloth.location.x=-.83
post.location=(1.34,-.32,0)
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
ground=b.data.materials.new('Studio');ground.diffuse_color=(.21,.185,.16,1);b.context.object.data.materials.append(ground)
s.world=b.data.worlds.new('Studio');s.world.color=(.54,.59,.65)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.88,-.54,-.1);sun.data.energy=3.3;sun.data.angle=.22;sun.data.color=(1,.86,.68)
b.ops.object.camera_add(location=(3,-9,4.16))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=5.28
cam.rotation_euler=(Vector((0,0,1.26))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.use_denoising=True
s.render.resolution_x=1160;s.render.resolution_y=756;s.render.resolution_percentage=100
s.render.filepath='//preview.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('B03.blend'),compress=True)
b.ops.render.render(write_still=True)



