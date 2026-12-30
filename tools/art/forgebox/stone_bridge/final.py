import bpy as b,bmesh,sys,random,json,math
from pathlib import Path
from math import *
from mathutils import Vector as V,Matrix,Quaternion
root=Path(__file__).parent
args=sys.argv[sys.argv.index('--')+1:]
stage=3;fine=True
folder=root/'03_Final';folder.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene;sc.unit_settings.system='METRIC';b.context.preferences.filepaths.save_version=0
rng=random.Random(479)
def run(n):exec(compile((root/n).read_text('utf8'),n,'exec'),globals())
palette={'Ashlar':'80796c','Warm':'8b7f6d','Dove':'797670','Umber':'70685d','Mortar':'3e3931','Voussoir':'a69b88','Coping':'9d9281','Footing':'615d54','Walk':'998f7d','Setts':'766d64','DarkSetts':'635f59','BuffSetts':'897968','Curb':'978c7a','Bed':'5c5346','Guide':'9b542b','Boot':'352e2a'}
def color(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
mats={}
for k,h in palette.items():
 m=mats[k]=b.data.materials.new(k);m.use_nodes=True;m.diffuse_color=color(h)
 p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=color(h if fine or k in ['Guide','Boot','Bed','Mortar','Setts','Walk'] else '998f80')
 p.inputs['Roughness'].default_value=.84
if fine:run('pbr03.py')
parts=b.data.collections.new('01 Modular stone');sc.collection.children.link(parts)
studio=b.data.collections.new('90 Presentation only');sc.collection.children.link(studio)
manifest={};allparts={}
def begin():
 global verts,faces,slots
 verts=[];faces=[];slots=[]
def poly(v,f,k):
 a=len(verts);verts.extend(v)
 for face in f:faces.append(tuple(a+i for i in face));slots.append(k)
def loft(a,d,k):
 n=len(a);poly(a+d,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],k)
def slab(q,z,h,k):
 loft([(x,y,z) for x,y in q],[(x,y,h) for x,y in q],k)
def rect(x,y,l,w):return [(x-l*.5,y-w*.5),(x+l*.5,y-w*.5),(x+l*.5,y+w*.5),(x-l*.5,y+w*.5)]
def box(x,y,z,l,w,h,k):slab(rect(x,y,l,w),z,z+h,k)
def wall(q,y1,y2,k):
 loft([(x,y1,z) for x,z in q],[(x,y2,z) for x,z in q],k)
def stone():return rng.choice(['Ashlar']*6+['Dove']*2+['Warm','Umber'])
def emit(name,places,be=.006):
 lo=[min(p[i] for p in verts) for i in range(3)];hi=[max(p[i] for p in verts) for i in range(3)]
 mid=V([(a+d)*.5 for a,d in zip(lo,hi)])
 me=b.data.meshes.new(name);me.from_pydata([V(v)-mid for v in verts],[],faces);me.update()
 keys=list(dict.fromkeys(slots))
 for k in keys:me.materials.append(mats[k])
 for f,k in zip(me.polygons,slots):f.material_index=keys.index(k)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 assert not any(not e.is_manifold for e in bm.edges),name
 bm.to_mesh(me);bm.free()
 uv=me.uv_layers.new(name='Stone_metre')
 for f in me.polygons:
  axis=max(range(3),key=lambda j:abs(f.normal[j]))
  for i in f.loop_indices:
   p=me.vertices[me.loops[i].vertex_index].co
   uv.data[i].uv=(p[(axis+1)%3],p[(axis+2)%3])
 info=manifest[name]=dict(size_m=[round(hi[i]-lo[i],6) for i in range(3)],pivot_in_generator=list(mid),materials=keys,triangles_before_bevel=sum(len(f.vertices)-2 for f in me.polygons),instances=[])
 allparts[name]=[]
 for j,(x,y,z,t) in enumerate(places):
  o=b.data.objects.new(name+('_%02d'%j if j else ''),me);parts.objects.link(o)
  o.rotation_euler.z=t;o.location=V((x,y,z))+Matrix.Rotation(t,3,'Z')@mid
  if be:
   md=o.modifiers.new('Dressed arris','BEVEL');md.width=be if fine else min(be,.003);md.segments=1;md.harden_normals=True;md.angle_limit=.49
   o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
  info['instances'].append(dict(name=o.name,xyz_m=[round(v,6) for v in o.location],yaw_deg=degrees(t)))
  allparts[name].append(o)
def course(x0,x1,y,w,z,h,pitch,index,choose=stone):
 n=max(1,round((x1-x0)/pitch));p=(x1-x0)/n
 edges=[x0]+[x0+(i+(.45 if index%2 else 0)+rng.uniform(-.13,.13))*p for i in range(1,n)]+[x1]
 for a,d in zip(edges,edges[1:]):
  if h<.09:
   cx=(a+d)*.5
   k=choose();sw=d-a-.005
   relief=.0045 if 'Setts' in k else .003
   bottomq=rect(cx,y,sw,w)
   topq=rect(cx,y,sw-2*relief,w-2*relief)
   if 'Setts' in k:
    topq=[(u+rng.uniform(-.002,.002),v+rng.uniform(-.002,.002)) for u,v in topq]
   loft([(u,v,-.009) for u,v in bottomq],[(u,v,0) for u,v in topq],k)
  else:box((a+d)/2,y,z,d-a,w,h,choose())
spans=[(x,0,0,0) for x in [-6,0,6]]
piers=[(x,0,0,0) for x in [-3,3]]
banks=[(9,0,0,0),(-9,0,0,pi)]
begin()
box(0,0,-.25,6,6.32,.03,'Mortar')
box(0,0,-.22,6,6.4,.144,'Coping')
if fine:
 box(0,0,-.076,6,6.4,.067,'Mortar')
 for j in range(32):
  y=(j-15.5)*.12
  course(-3,3,y,.115,-.047,.047,.205,j,lambda:rng.choice(['Setts']*7+['DarkSetts','BuffSetts']))
else:box(0,0,-.076,6,3.84,.076,'Setts')
for s in (-1,1):
 for j in range(2):course(-3,3,s*(2.315+.46*j),.454,-.076,.076,.6,j,lambda:'Walk')
 course(-3,3,s*2.002,.156,-.076,.076,.75,0,lambda:'Curb')
 box(0,s*3.1,-.009,6,.2,.009,'Coping')
emit('Deck',spans,0)
begin()
r=2.34;R=2.765;bottom=-3.25
def point(radius,a):return (radius*cos(a),bottom+radius*sin(a))
# Staggered barrel courses and radial face stones.
N=21
for j in range(N):
 a=j*pi/N;d=(j+1)*pi/N
 for s in (-1,1):
  rad=2.895 if j==N//2 else R
  q=[point(r,a),point(rad,a),point(rad,d),point(r,d)]
  finish=3.2 if rad>R else 3.167+rng.uniform(.001,.012)
  wall(q,*sorted((s*2.869,s*3.139)),'Mortar')
  vq=[point(r+.005,a+.0026),point(rad-.006,a+.0026),point(rad-.006,d-.0026),point(r+.005,d-.0026)]
  wall(vq,*sorted((s*3.139,s*finish)),('Coping','Voussoir','Warm','Voussoir','Coping','Voussoir','Ashlar')[j%7] if rad==R else 'Voussoir')
 count=(10+j%2) if fine else 1
 for m in range(count):
  y=-2.869+m*5.738/count
  wall([point(r,a),point(R,a),point(R,d),point(r,d)],y,y+5.738/count,'Ashlar' if not fine else stone())
# Exact outer voussoir contour, clipped to horizontal beds.
profile=[point(R,j*pi/N) for j in range(11)]
def runx(z):
 for (x0,z0),(x1,z1) in zip(profile,profile[1:]):
  if z<=z1+1e-8:return x0+(x1-x0)*(z-z0)/(z1-z0)
 return profile[-1][0]
def edgeq(z0,z1):
 return [(runx(z0),z0)]+[(x,z) for x,z in profile if z0+1e-5<z<z1-1e-5]+[(runx(z1),z1)]
peak=profile[-1][1]
for side in [-1,1]:
 for j in range(11):
  z0=bottom+(peak-bottom)*j/11;z1=bottom+(peak-bottom)*(j+1)/11
  edge=edgeq(z0,z1)
  last=3.;units=max(1,round((3-edge[0][0])/.48)) if fine else 1
  for k in range(units):
   end=3-(3-edge[0][0])*(k+1)/units
   inner=edge if k==units-1 else [(end,z0),(end,z1)]
   q=[(side*x,z) for x,z in inner+[(last,z1),(last,z0)]]
   depth=3.114+rng.uniform(-.004,.005)
   wall(q,-depth,depth,stone());last=end
# Stepped recess around crown keystone
kx=profile[-1][0];kz=bottom+2.895*sin(10*pi/21)
for side in (-1,1):
 q=[(side*kx,peak),(side*2.895*cos(10*pi/21),kz),(side*3,kz),(side*3,peak)]
 wall(q,-3.119,3.119,'Ashlar')
box(0,0,peak,kx*2,5.738,kz-peak,'Ashlar')
box(0,0,kz,6,6.238,-.25-kz,'Ashlar')
emit('ArchSpan',spans,.006)
begin()
for j in range(4):
 course(-3,3,0,.172,j*.224,.224,.52,j)
course(-3,3,0,.2,.896,.204,.68,0,lambda:'Coping')
emit('Parapet',[(x,s*3.1,0,0) for x in [-6,0,6] for s in (-1,1)],.011)
begin()
box(0,0,0,.446,.338,.086,'Coping')
for j in range(2):box(0,0,.086+j*.145,.383,.317,.145,'Ashlar')
box(0,0,.376,.476,.392,.078,'Coping')
emit('LampPedestal',[(x,s*3.196,1.1,0) for x in [-9,-3,3,9] for s in (-1,1)],.007)
run('pier03.py')
run('view03.py')

