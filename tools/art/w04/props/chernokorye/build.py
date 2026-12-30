import bpy as b,bmesh,math,os
from math import sin,cos,pi
from mathutils import Vector
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC'
b.context.preferences.filepaths.save_version=0
mats={}
for k,c in dict(Oak=(.32,.142,.054),Beam=(.122,.048,.021),Cut=(.46,.233,.103),Pewter=(.087,.077,.066),Copper=(.43,.166,.059),Flax=(.71,.478,.251),Wine=(.4,.046,.026),Glaze=(1,.55,.135)).items():
 m=b.data.materials.new(k);m.diffuse_color=(*c,1);m.metallic=.74 if k in ['Pewter','Copper'] else 0;m.roughness=.38 if m.metallic else .72
 mats[k]=m
V=[];F=[];objs=[]
def loft(k,rows,bevel=0,loop=False):
 bm=bmesh.new();rings=[[bm.verts.new(Vector(p)*.01) for p in row] for row in rows]
 if not loop:bm.faces.new(rings[0]);bm.faces.new(rings[-1])
 for a,c in zip(rings,rings[1:]+rings[:int(loop)]):
  for j in range(len(a)):bm.faces.new([a[j-1],a[j],c[j],c[j-1]])
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 if bevel:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel*.01,segments=1,affect='EDGES',clamp_overlap=True)
 bmesh.ops.triangulate(bm,faces=list(bm.faces))
 assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0
 bm.verts.index_update();base=len(V)
 V.extend(tuple(v.co) for v in bm.verts)
 F.extend((k,tuple(base+v.index for v in f.verts)) for f in bm.faces)
 bm.free()
def sq(x,y,z,w,d):return [(x+i*w/2,y+j*d/2,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
def box(k,x,y,z,w,d,h,bv=.1):loft(k,[sq(x,y,z+t*h/2,w,d) for t in [-1,1]],bv)
def turn(k,x,y,prof,n=16,bv=0):
 loft(k,[[(x+r*cos(j*2*pi/n),y+r*sin(j*2*pi/n),z) for j in range(n)] for z,r in prof],bv)
def rod(k,a,c,r,n=8):
 a,c=Vector(a),Vector(c);t=(c-a).normalized();u=t.orthogonal().normalized();v=t.cross(u)
 loft(k,[[p+r*(u*cos(j*2*pi/n)+v*sin(j*2*pi/n)) for j in range(n)] for p in [a,c]])
def finish(key,x):
 name='SM_W04_CH_'+key;d=b.data.meshes.new(name);d.from_pydata(V,[],[f for k,f in F]);d.update()
 for k in dict.fromkeys(k for k,f in F):d.materials.append(mats[k])
 for p,(k,f) in zip(d.polygons,F):p.material_index=d.materials.find(k)
 o=b.data.objects.new(name,d);s.collection.objects.link(o);objs.append(o)
 b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
 b.ops.object.shade_smooth_by_angle(angle=.64)
 b.ops.object.mode_set(mode='EDIT');b.ops.mesh.select_all(action='SELECT')
 b.ops.uv.smart_project(angle_limit=.98,island_margin=.004)
 b.ops.object.mode_set(mode='OBJECT')
 b.ops.export_scene.fbx(filepath=os.path.abspath(name+'.fbx'),use_selection=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Y',axis_up='Z',bake_anim=False)
 o.location=(x,0,.68 if key=='Pendant' else 0)
 V.clear();F.clear()
# Cooper's tapered open pail
N=16
for j in range(N):
 a=j*2*pi/N+.003;c=(j+1)*2*pi/N-.003
 loft('Cut' if j%4==0 else 'Oak',[[(q*cos(t),q*sin(t),z) for t,q in [(a,r),(c,r),(c,r-1.6),(a,r-1.6)]] for z,r in [(0,13),(29,16.5),(30,16.28)]],.12)
turn('Oak',0,0,[(1.2,12),(2.6,12.1)])
for z in [3,24]:
 r=13+z*3.5/29
 loft('Pewter',[[(q*cos(j*2*pi/N),q*sin(j*2*pi/N),h) for q,h in [(r-.3,z),(r+.54,z),(r+.81,z+2.6),(r,z+2.6)]] for j in range(N)],loop=True)
for t in [-1,1]:rod('Pewter',(t*15,0,25),(t*18,0,25),1.34)
loft('Pewter',[[( (17.45+.45*cos(j*pi/3))*cos(i*pi/16),.45*sin(j*pi/3),25+(17.45+.45*cos(j*pi/3))*sin(i*pi/16)) for j in range(6)] for i in range(17)])
finish('Pail',-1.9)
# Three legged joiner's stool
turn('Oak',0,0,[(40,16),(41,17.4),(44.4,17.4),(45,16.8)],20)
def leg(i,z):
 a=i*2*pi/3+.21;r=16-z*.134
 return (r*cos(a),r*sin(a),z)
for i in range(3):
 loft('Beam',[[(leg(i,z)[0]+r*cos(j*pi/4),leg(i,z)[1]+r*sin(j*pi/4),z) for j in range(8)] for z,r in [(0,2.1),(3,2.36),(4,1.96),(37,2.83),(41,2.83)]])
 rod('Oak',leg(i,15),leg(i+1,15),1.24)
 x,y,_=leg(i,40);turn('Cut',x,y,[(44.8,1.2),(45.02,1.2)],8)
finish('Stool',-1.34)
# Low bench by the draper
for t in [-1,1]:
 box('Oak',0,t*9,43,132,17.94,5,.44)
 box('Beam',0,t*13,36.5,114,4,8,.27)
 for q in [-1,1]:
  loft('Oak',[sq(51*t,16*q,0,6.6,6.6),sq(47*t,11*q,41,7.6,7.6)],.35)
  rod('Pewter',(47.5*t,13*q,36),(47.5*t,15.7*q,36),1.04)
 box('Beam',49.5*t,0,15,4,30,6,.22)
box('Cut',0,0,15,105,4,5,.21)
finish('Bench',-.32)
# Sealed linen parcel
box('Flax',0,0,11.4,42,29,22,1.86)
box('Beam',0,0,11.4,1.1,29.74,22.8)
box('Beam',0,0,11.4,42.66,1.1,22.78)
for t in [-1,1]:
 rod('Beam',(0,0,22.81),(5*t,3*t,22.89),.39,6)
 rod('Beam',(5*t,3*t,22.89),(0,1.2*t,23.21),.39,6)
turn('Wine',0,0,[(22.77,2.33),(23.55,2.19),(23.74,1.82)],12)
finish('Parcel',.77)
# Pendant with origin inside suspension ring
loft('Pewter',[[( (3.4+.55*cos(k*pi/4))*cos(j*pi/10),.55*sin(k*pi/4),(3.4+.55*cos(k*pi/4))*sin(j*pi/10)) for k in range(8)] for j in range(20)],loop=True)
turn('Copper',0,0,[(-15,15),(-13.6,15),(-12.9,12.8),(-7,4.6),(-6.3,4.6),(-5.4,2.2),(-3.1,1.65)],6)
turn('Glaze',0,0,[(-38,8.35),(-15,12.4)],6)
turn('Pewter',0,0,[(-45,1.1),(-41,3.2),(-40.5,8),(-39,9.85),(-37,9.85)],6)
turn('Copper',0,0,[(-40.1,9.3),(-38.9,10.4),(-38.4,10.4)],6)
for i in range(6):
 a=i*pi/3
 def pt(r,z):return r*cos(a),r*sin(a),z
 rod('Pewter',pt(8.42,-38),pt(12.55,-14),.68)
 rod('Pewter',pt(14.6,-14),pt(4.4,-6.8),.47)
turn('Pewter',0,0,[(-15.46,15.36),(-14.6,15.36)],6)
finish('Pendant',1.33)
b.ops.object.select_all(action='DESELECT')
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_distance=5
  area.spaces.active.region_3d.view_location=(-.3,0,.3)
  area.spaces.active.shading.color_type='MATERIAL'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Chernokorye.blend'),compress=True)
for o in objs:
 b.ops.import_scene.fbx(filepath=os.path.abspath(o.name+'.fbx'))
 copy=b.context.selected_objects[0];d=copy.data
 assert len(d.uv_layers)==1 and len(d.polygons)==len(o.data.polygons) and d.has_custom_normals
 assert (copy.dimensions-o.dimensions).length<.00001
 assert max((copy.matrix_world@u.co-v.co).length for u,v in zip(d.vertices,o.data.vertices))<.00001
 uv=d.uv_layers.active.data
 assert all(abs((uv[j+1].uv-uv[j].uv).cross(uv[j+2].uv-uv[j].uv))>1e-12 for j in range(0,len(uv),3))
 print('CHECK',o.name,[round(t*100,3) for t in copy.dimensions],len(d.polygons),flush=True)
 b.data.objects.remove(copy,do_unlink=True)
