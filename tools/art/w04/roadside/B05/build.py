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
palette={'Oak':(.255,.107,.04),'Beam':(.092,.034,.012),'Cut':(.59,.343,.16),'Pewter':(.083,.068,.058),'Copper':(.6,.21,.069),'gold':(.77,.47,.136),'Clay':(.48,.149,.063),'Wool':(.125,.22,.215),'Wine':(.36,.028,.022),'Flax':(.81,.496,.171),'Slate':(.075,.115,.155),'Lime':(.684,.56,.395)}
for name,rgb in palette.items():
 metal=.79 if name in ('Pewter','Copper','gold') else 0
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1);m.metallic=metal;m.roughness= .282 if metal else .73
 n=m.node_tree.nodes;link=m.node_tree.links.new;p=n.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=m.roughness
 def node(kind,x):
  a=n.new('ShaderNode'+kind);a.location=(x,100);return a
 tex=node('TexCoord',-1200);v=node('VectorMath',-1000);v.operation='MULTIPLY';v.inputs[1].default_value=(6,6,.68) if name in ('Oak','Beam','Cut') else (1,1,1)
 noise=node('TexNoise',-780);noise.inputs['Scale'].default_value=17 if name=='Copper' else 7 if name in ('Oak','Beam','Cut') else 41;noise.inputs['Detail'].default_value=6
 ramp=node('ValToRGB',-510)
 for e,t,mul in zip(ramp.color_ramp.elements,[.26,.74],[.6,1.24]):
  e.position=t;e.color=(*[x*mul for x in rgb],1)
 link(tex.outputs['Object'],v.inputs[0]);link(v.outputs[0],noise.inputs[0]);link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs[0])
 bump=node('Bump',-200);bump.location.y=-180;bump.inputs['Distance'].default_value= .0016 if name in ("Paver","Lime","Cut") else .0007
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
     p.append([round(v*100,6) for v in W@d.vertices[idx].co]);n.append(norm);shade.append(.86+.12*((idx//32)%5)/4 if key=='Cut' else .94);u.append(tex)
    ids.append(cache[token])
   t.append(ids[::-1])
 runpy.run_path('../../trade/repair_uv.py')['repair'](raw,False)
 with gzip.open(name+'.json.gz','wt',compresslevel=2) as file:json.dump(raw,file,separators=(',',':'),allow_nan=False)


def band(R,z,h,N=32,flare=0):
 prof=[(R-.86,0),(R-.12,0),(R,.16),(R,h-.16),(R-.12,h),(R-.86,h)]
 loft([[( (q+flare*t/h)*cos(i*2*pi/N),(q+flare*t/h)*sin(i*2*pi/N),z+t) for q,t in prof] for i in range(N)],'Pewter',loop=True)
 for i in [0,N//2]:
  # rivets on the lap seam
  a=(i+.5)*2*pi/N
  for delta in [-.062,.062]:
   t=a+delta
   loft([[((R+flare*.5+v)*cos(t)-rad*cos(k*pi/3)*sin(t),(R+flare*.5+v)*sin(t)+rad*cos(k*pi/3)*cos(t),z+h*.5+rad*sin(k*pi/3)) for k in range(6)] for v,rad in [(-.36,.71),(.19,.62),(.31,.41)]],'Pewter')
start()
N=24
for i in range(N):
 a=i*2*pi/N+.0018;c=(i+1)*2*pi/N-.0018
 h=90+random.uniform(-.72,.72) if i else 91
 rows=[]
 for z,r in [(0,33),(6,34),(23,36.8),(46,38),(66,37),(82,34.9),(h-.52,33.6),(h,33.26)]:
  rows.append([(q*cos(t),q*sin(t),z) for t,q in [(a,r),(c,r),(c,r-2.17),(a,r-2.17)]])
 loft(rows,'Oak' if i in (1,7,10,15,20) else 'Cut')
lathe(0,0,0,[(2,31.6),(4.5,31.6)],'Oak',N=24)
for y in [-22,-11,0,11,22]:box(0,y,4.51,2*math.sqrt(30.8**2-y**2),.24,.06,'Beam')
band(33.91,1,5,24,.87)
barrel=finish('Barrel')
start()
band(35.9,0,5)
hoop=finish('Hoop')
start()
N=24
variation=[random.uniform(-.94,.94) for i in range(N)]
def ring(r,z,bark=1):
 return [((r+variation[i]*bark)*cos(i*pi/12),(r+variation[i]*bark)*sin(i*pi/12),z) for i in range(N)]
loft([ring(26,0),ring(26.6,2),ring(24.2,12),ring(23.6,41),ring(24,56),ring(23.35,57)],'Beam')
lathe(0,0,0,[(56.8,21.94),(57.28,21.9)],'Cut',N=24)
for radius in [6,12.6,18.9]:
 loft([[(1.2+(radius+q)*cos(i*pi/10),-.8+(radius*.96+q)*sin(i*pi/10),h) for q,h in [(0,57.25),(.28,57.25),(.12,57.33)]] for i in range(20)],'Oak',loop=True)
for x,y in [(19,-10),(-13,17),(-21,-5)]:
 loft([[(x,y,h),(x+.54,y+.49,h),(.49*x,.49*y,h)] for h in [57.24,57.34]],'Beam')
for j in range(9):
 a=j*2*pi/9+random.uniform(-.17,.17)
 loft([[(r*cos(a+t),r*sin(a+t),z) for r,t in [(R-1.6,-.118),(R+random.uniform(.13,.9),.012*sin(z)),(R-1.6,.112)]] for R,z in [(26.8,random.uniform(0,5)),(24.8,23),(24.2,random.uniform(30,55))]],'Beam')
block=finish('Block')
b.context.view_layer.update()
for o in [barrel,hoop,block]:export(o.name,[o])
extra=hoop.copy();s.collection.objects.link(extra)
extra.scale=(1.067,1.067,1);layout=[]
for o,x,y,z,angle in [(barrel,0,0,0,0),(hoop,-80,0,0,-80),(extra,-80,0,0,-58),(block,69,0,0,0)]:
 o.location=Vector((x,y,z))*.01;o.rotation_euler.z=math.radians(angle)
 layout.append(dict(id=o.name,mesh=o.data.name,xyz_cm=[x,y,z],yaw_deg=angle,scale=[round(v,4) for v in o.scale]))
Path('layout.json').write_text(json.dumps(layout,indent=2))
exec(Path('verify.py').read_text(encoding='utf-8-sig'))
s.world=b.data.worlds.new('Studio');s.world.color=(.56,.615,.69)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.93,-.57,-.1);sun.data.energy=3.45;sun.data.angle=.21;sun.data.color=(1,.86,.68)
b.ops.object.camera_add(location=(1.68,-5,3.54))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.57
cam.rotation_euler=(Vector((-.075,0,.355))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.resolution_x=1024;s.render.resolution_y=602;s.render.resolution_percentage=100
s.render.filepath='//preview.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('B05.blend'),compress=True)
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
ground=b.data.materials.new('Studio');ground.diffuse_color=(.211,.177,.14,1);b.context.object.data.materials.append(ground)
b.ops.render.render(write_still=True)


