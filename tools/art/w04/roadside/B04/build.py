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
palette={'Oak':(.255,.107,.04),'Beam':(.092,.034,.012),'Cut':(.41,.208,.084),'Pewter':(.13,.116,.099),'Copper':(.6,.21,.069),'gold':(.77,.47,.136),'Clay':(.48,.149,.063),'Wool':(.07,.184,.198),'Wine':(.282,.063,.029),'Flax':(.82,.595,.295),'Slate':(.075,.115,.155),'Lime':(.684,.56,.395)}
for name,rgb in palette.items():
 metal=.79 if name in ('Pewter','Copper','gold') else 0
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1);m.metallic=metal;m.roughness= .282 if metal else .73
 n=m.node_tree.nodes;link=m.node_tree.links.new;p=n.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=m.roughness
 def node(kind,x):
  a=n.new('ShaderNode'+kind);a.location=(x,100);return a
 tex=node('TexCoord',-1200);v=node('VectorMath',-1000);v.operation='MULTIPLY';v.inputs[1].default_value=(2,2,7) if name in ('Oak','Beam','Cut') else (1,1,1)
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


def bed(variant):
 start()
 for side in (-1,1):
  x=side*45.5
  for end,h in [(-1,57),(1,88)]:
   y=end*100.5
   box(x,y,h/2,9,9,h,'Beam',.68)
   for z in (25,43):lathe(x,y+end*4.4,z,[(-.95,1.4),(.95,1.4)],'Oak','y',6)
  box(side*42,0,26,6,194,16,'Oak',.42)
 box(0,0,30,87,193,6,'Beam')
 box(0,-100,36,85,6,26,'Oak',.5)
 for j in range(3):box(0,100,35+j*18,84,6,17.4,'Oak',.48)
 box(0,100,82,85,8,6,'Beam',.48)
 box(0,0,41,88,191,17,'Lime',3.65)
 # Cushioned linen pillow with a slightly raised back edge
 rows=[]
 for x,z in [(-32,2),(-27,6),(-16,9),(0,8),(20,9),(29,5),(32,1)]:
  rows.append([(x,75+y,52+y*.135+dz) for y,dz in [(-17,0),(-13,z),(2,z+2),(14,z),(18,1),(14,-3),(-13,-3)]])
 loft(rows,'Lime')
 # Tailored cover, folded over the mattress on both sides
 rows=[]
 ys=[-94,-90,-87,-84,-70,-52,-39,-25,-14,0,13,22,32,39,42,45]
 for j,y in enumerate(ys):
  ripple=1.09*sin(j*2.7+variant)+.65*cos(j*1.3)
  pts=[]
  for x,z in [(-49,24),(-49,43),(-46,51),(-39,53),(-25,53),(-8,53),(10,54),(27,53),(40,53),(46,51),(49,42),(49,24)]:
   pts.append((x+.73*cos(j*1.9+x*.09),y+1.3*sin(.08*x+j*.26),z+ripple+.77*cos(x*.14+j)))
  rows.append(pts)
 first=len(faces);base=len(verts)
 loft([row+[(x*.968,y,z-1.42) for x,y,z in row[::-1]] for row in rows],['Wool','Wine'][variant])
 for j in range(first,len(faces)):
  m,tri=faces[j]
  levels={(idx-base)//24 for idx in tri}
  if len(levels)==2 and min(levels) in [1,3,13]:faces[j]=('Flax',tri)
 return finish('Bed'+('B' if variant else 'A'))
def chest():
 start()
 for x in [-34,34]:
  for y in [-16,16]:box(x,y,4,8,8,8,'Beam',.45)
 for j in range(3):box(0,0,12+j*10,79,43,9.85,'Oak',.36)
 box(0,0,7,82,46,5,'Beam',.37)
 box(0,0,41,82,46,8,'Oak',.62)
 for x in [-27,27]:
  box(x,0,45,5,45.8,.93,'Pewter')
  for side in (-1,1):
   box(x,side*22.48,25.8,5,1.08,38.8,'Pewter')
   for z in [11,33,41]:lathe(x,side*23,z,[(-.48,.65),(.48,.65)],'gold','y',6)
 box(0,-22.6,34,11,1.77,14,'Pewter',.42)
 lathe(0,-23.7,34,[(-.67,2.1),(.67,2.1)],'gold','y',8)
 box(0,-24.4,33,1,.46,3,'Beam')
 return finish('Chest')
def screen():
 start()
 for i in [-1,0,1]:
  mark=len(verts)
  for sign in (-1,1):
   box(sign*23.5,0,84,4,4,168,'Beam',.34)
  for z in [11,159]:box(0,0,z,45,4,7,'Oak',.36)
  # shallow folds in the stretched screen
  loft([[(x,y+v,z) for v,z in [(-.45,12),(-.45,157),(.45,157),(.45,12)]] for x,y in [(-22,0),(-17,.78),(-10,-.68),(-4,.32),(5,-.51),(14,.69),(22,0)]],'Flax')
  for z in [23,146]:box(0,0,z,44,2.45,1.55,'Wool')
  a=-i*.54
  for j in range(mark,len(verts)):
   x,y,z=verts[j];verts[j]=(i*.258+(x+i*.255)*cos(a)-y*sin(a),.131+(x+i*.255)*sin(a)+y*cos(a),z)
 for x in [-25.65,25.65]:
  for z in [28,131]:lathe(x,13.1,z,[(-6,1.37),(6,1.37)],'Pewter',N=8)
 return finish('Screen')
A=bed(0);B=bed(1);C=chest();S=screen()
b.context.view_layer.update()
for o in [A,B,C,S]:export(o.name,[o])
C2=C.copy();s.collection.objects.link(C2)
layout=[]
for o,x,y,angle in [(A,-110,35,0),(B,110,35,0),(C,-110,-100,0),(C2,110,-100,0),(S,0,74,90)]:
 o.location=(x*.01,y*.01,0);o.rotation_euler.z=math.radians(angle)
 layout.append(dict(id=o.name,mesh=o.data.name,xyz_cm=[x,y,0],yaw_deg=angle))
Path('layout.json').write_text(json.dumps(layout,indent=2))
exec(Path('verify.py').read_text(encoding='utf-8-sig'))
s.world=b.data.worlds.new('Studio');s.world.color=(.59,.66,.73)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.65,-.48,-.1);sun.data.energy=3.35;sun.data.angle=.24;sun.data.color=(1,.87,.7)
b.ops.object.camera_add(location=(3,-7,5.7))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=5.28
cam.rotation_euler=(Vector((0,0,.54))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=True
s.render.resolution_x=1024;s.render.resolution_y=820;s.render.resolution_percentage=100
s.render.filepath='//preview.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('B04.blend'),compress=True)
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
ground=b.data.materials.new('Studio');ground.diffuse_color=(.264,.219,.174,1);b.context.object.data.materials.append(ground)
b.ops.render.render(write_still=True)
cam.location=(0,0,7);cam.rotation_euler=(0,0,0);cam.data.ortho_scale=3.92
s.render.resolution_x=900;s.render.resolution_y=900;s.render.filepath='//top.png'
b.ops.render.render(write_still=True)

