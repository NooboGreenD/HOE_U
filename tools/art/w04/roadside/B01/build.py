import bpy as b,bmesh,math,os
from math import sin,cos,pi
from mathutils import Vector
os.chdir(os.path.dirname(os.path.abspath(__file__)))
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC'
b.context.preferences.filepaths.save_version=0
mats=[]
for name,rgb,metal in [('Copper',(.4,.132,.048),.72),('Brass',(.66,.34,.084),.78),('Iron',(.068,.052,.04),.67),('Amber',(.78,.57,.316),0),('Paver',(.387,.304,.224),0),('Lime',(.42,.348,.277),0),('Cut',(.296,.24,.18),0)]:
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1);m.metallic=metal;m.roughness=.38 if metal else .73
 n=m.node_tree.nodes;link=m.node_tree.links.new;p=n.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=m.roughness
 def node(kind,x):
  a=n.new('ShaderNode'+kind);a.location=(x,100);return a
 tex=node('TexCoord',-1200);v=node('VectorMath',-1000);v.operation='MULTIPLY';v.inputs[1].default_value=(1,1,1)
 noise=node('TexNoise',-780);noise.inputs['Scale'].default_value=11 if name=='Copper' else 9 if name in ('Paver','Lime','Cut') else 78;noise.inputs['Detail'].default_value=6
 ramp=node('ValToRGB',-510)
 for e,t,mul in zip(ramp.color_ramp.elements,[.26,.74],[.33,1.39]):
  e.position=t;e.color=(*[x*mul for x in rgb],1)
 link(tex.outputs['Object'],v.inputs[0]);link(v.outputs[0],noise.inputs[0]);link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs[0])
 bump=node('Bump',-200);bump.location.y=-180;bump.inputs['Distance'].default_value= .011 if name in ("Paver","Lime","Cut") else .0007
 link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
 if name=='Amber':p.inputs['Emission Color'].default_value=(1,.39,.066,1);p.inputs['Emission Strength'].default_value=2.3
 mats.append(m)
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
def lamp(sign):
 x=sign*9;y=-39
 slab([(0,20),(5,15),(5,-14),(0,-20),(-5,-14),(-5,15)],-1,2,2,.22)
 box(0,-2.31,0,6.6,1,26,1,.28)
 for z in (-14,14,0):lathe(0,-2.62,z,[(-1,1.05),(-.7,1.6),(.9,1.6)],1,'y',8)
 rod((0,-2,7),(x,y,7),2.02,2)
 rod((0,-2,-10),(x,y,7),1.53,1)
 for z in (-10,7):lathe(0,-3,z,[(-2,2.52),(0,3.2),(1,3.2)],1,'y',10)
 for side in (-1,1):
  path=[]
  for j in range(28):
   a=pi*.5+j*.226;R=7.8-j*.21
   d=12+R*cos(a)
   path.append((x*(d-2)/37+side*1.6,-d,-.28+R*sin(a)))
  tube(path,.79,1,7)
 lathe(x,y,0,[(-4,.34),(.2,2.58),(2,1.49),(4,3.4),(5,3.4),(6,2.69),(10,2.69),(11,4.52),(12,4.52),(13,3.7),(16,3.8),(19,9.3),(20,9.3)],1)
 lathe(x,y,0,[(19,10.6),(21,10.6),(22,9.82)],2,N=8)
 lathe(x,y,0,[(21,9.69),(48,15.28)],3,N=8)
 for k in range(8):
  a=k*pi/4
  rod((x+9.7*cos(a),y+9.7*sin(a),21),(x+15.35*cos(a),y+15.35*sin(a),48),.82,1)
  lathe(x+16*cos(a),y+16*sin(a),0,[(47,1.17),(49,1.61),(52,.24)],1,N=8)
 lathe(x,y,0,[(47,16.3),(48,17.55),(49.4,17.55),(50,15.9)],1,N=8)
 lathe(x,y,0,[(49.4,16.4),(51,14.4),(58,6.4),(59,6.2)],0,N=8)
 for k in range(8):
  a=k*pi/4
  rod((x+16*cos(a),y+16*sin(a),49.5),(x+6*cos(a),y+6*sin(a),58),.55,1)
 lathe(x,y,0,[(58,6.61),(59.5,6.61),(60,4),(62,2),(64,2),(65,4.4),(66,4.4),(69,1.6),(72,2.13),(77,.16)],1)

import random,json,gzip,runpy
from pathlib import Path
random.seed(801)
r=random.uniform
verts=[];faces=[]
lamp(-1)
verts=[((x+.09)*.73-1.823,y*.73-.059,z*.73+1.85) for x,y,z in verts]
# Masonry. Centimetres. Front relief and full-depth voussoirs.
for sign in (-1,1):
 for j,(a,h) in enumerate(zip([0,41,76,114,148,183],[41,76,114,148,183,220])):
  box(sign*204.25,50,(h+a)/2,16.5,100,h-a,5,.44)
  front=-6 if j==5 else r(-7,-4)
  if j==0:front=-9
  box(sign*178,(100+front)/2,(h+a)/2,36,100-front,h-a,4 if j%3 else 6,r(.64,1.26))
 for z,h in [(40,4),(215,10)]:
  box(sign*179,-6,z,38,9,h,4,.72)
 # forged wall tie
 x=sign*204
 slab([(x,278),(x+3,271),(x+2,247),(x+6,243),(x+2,239),(x+3,216),(x,209),(x-3,216),(x-2,239),(x-6,243),(x-2,247),(x-3,271)],-1.1,2.4,2,.19)
 for z in [220,243,268]:lathe(x,-2.3,z,[(-1.6,1.35),(-1,2.04),(.5,2.04)],2,'y',8)
 box(x,-2.6,243,14,1.5,2.5,2,.2)
# backing below the lamp
box(-182.3,-3,185,10,6.6,36,2,.36)
N=17;step=pi/N
def point(a,R):return (R*cos(a),220+R*sin(a))
def boundary(a):return point(a,min(212.5/max(abs(cos(a)),1e-8),230/max(sin(a),1e-8)))
corner=math.atan2(230,212.5)
for i in range(N):
 a=i*step;c=a+step
 keystone=i==8
 R=160/cos(step/2)
 front=-13 if keystone else r(-7,-4)
 poly=[point(a,R),point(c,R),point(c,196),point(a,196)]
 slab(poly,(100+front)/2,100-front,4 if i%4!=1 else 6,r(.62,1.08))
 contour=[boundary(a)]+[boundary(k) for k in (corner,pi-corner) if a<k<c]+[boundary(c)]
 slab([point(a,196),point(c,196)]+contour[::-1],50,100,5,.42)
 if keystone:
  slab([(-12,386),(12,386),(19,431),(-19,431)],-12,7,4,1.25)
  slab([(-7,411),(0,420),(7,411),(0,402)],-15.5,2.6,6,.45)
  lathe(0,-17,411,[(-1,1.72),(0,2.7),(1,2.7)],1,'y',8)
# Source with one object per material, tile UV in metres.
raw={}
for mid,material in enumerate(mats):
 key=['Copper','gold','Pewter','Flax','Paver','Lime','Cut'][mid]
 mapping={};fs=[]
 for m,f in faces:
  if m==mid:fs.append([mapping.setdefault(j,len(mapping)) for j in f])
 d=b.data.meshes.new(key);d.from_pydata([verts[j] for j in mapping],[],fs);d.update()
 o=b.data.objects.new('B01A_'+key,d);s.collection.objects.link(o);d.materials.append(material)
 uv=d.uv_layers.new(name='UV0')
 p,n,shade,t,u=raw[key]=[[],[],[],[],[]]
 cache={}
 for f in d.polygons:
  normal=f.normal
  axes=sorted(range(3),key=lambda j:abs(normal[j]))[:2];axes.sort()
  indices=[]
  for j in f.loop_indices:
   idx=d.loops[j].vertex_index;q=d.vertices[idx].co
   tex=[round(q[k]/1.36,8) for k in axes]
   uv.data[j].uv=tex
   norm=tuple(round(x,6) for x in normal)
   h=(idx,norm,*tex)
   if h not in cache:
    cache[h]=len(p);p.append([round(x*100,5) for x in q]);n.append(norm);shade.append(round(.85+.13*((idx//24)%7)/6,4));u.append(tex)
   indices.append(cache[h])
  t.append(indices[::-1])
runpy.run_path('../../trade/repair_uv.py')['repair'](raw,False)
with gzip.open('Portal.json.gz','wt') as f:json.dump(raw,f,separators=(',',':'),allow_nan=False)
exec(Path('verify.py').read_text(encoding='utf-8-sig'))
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
ground=b.data.materials.new('Studio');ground.diffuse_color=(.14,.11,.08,1);b.context.object.data.materials.append(ground)
s.world=b.data.worlds.new('Sky');s.world.color=(.42,.51,.66)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.79,-.56,-.1);sun.data.energy=3.1;sun.data.angle=.14;sun.data.color=(1,.86,.68)
b.ops.object.light_add(type='POINT',location=(-2,-.34,2.1))
b.context.object.data.energy=35;b.context.object.data.color=(1,.38,.09)
b.ops.object.camera_add(location=(3.25,-11,3.8))
cam=b.context.object;s.camera=cam;cam.data.lens=64
cam.rotation_euler=(Vector((0,.4,2.22))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.resolution_x=970;s.render.resolution_y=850;s.render.resolution_percentage=100
s.render.filepath='//preview.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('B01.blend'))
b.ops.render.render(write_still=True)


