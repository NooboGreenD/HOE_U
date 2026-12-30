import bpy as b,bmesh,sys,json,random,math
from mathutils import Vector as V
from pathlib import Path
random.seed(90)
stage=int(sys.argv[-1]);fine=stage==2
folder=Path(__file__).parent/('02_Final' if fine else '01_Form');folder.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene;studio=b.data.collections.new('Studio');sc.collection.children.link(studio)
manifest={};mats={};args=sys.argv[sys.argv.index("--")+1:-1];b.context.preferences.filepaths.save_version=0
for k,c in dict(Wood=(.34,.219,.12),Oak=(.235,.143,.076),End=(.27,.156,.085),Stone=(.24,.232,.199),Moss=(.126,.14,.075),Iron=(.084,.062,.047),Bed=(.141,.135,.11),Guide=(.31,.206,.103),Boot=(.08,.067,.05)).items():
 m=mats[k]=b.data.materials.new(k);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs[0].default_value=(*c,1)
 if fine and k not in ('Bed','Guide','Boot'):exec((folder.parent/'surface.py').read_text(encoding='utf-8-sig'))
def start():
 global vs,fs,ms,axes
 vs=[];fs=[];ms=[];axes=[]
def prism(poly,y,w,k='Oak',axis=0):
 i=len(vs);n=len(poly);r=list(range(i,i+n));u=[j+n for j in r]
 vs.extend((x,y+dy,z) for dy in (-w/2,w/2) for x,z in poly)
 fs.extend([r,u[::-1]]+[(r[j],u[j],u[j-1],r[j-1]) for j in range(n)])
 ms.extend([k]*(n+2));axes.extend([(axis,random.random(),random.random())]*(n+2))
def box(x,y,z,l,w,h,k='Oak',a=None):
 prism([(x+i*l/2,z+j*h/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],y,w,k,[l,w,h].index(max(l,w,h)) if a==None else a)
def pin(x,y,z,r=.026):
 if fine:prism([(x+r*math.cos(i*math.pi/3),z+r*math.sin(i*math.pi/3)) for i in range(6)],y,.024,'Iron')
def beam(x,X,y,z,Z,h,w,k='Oak'):
 prism([(x,z-h/2),(X,Z-h/2),(X,Z+h/2),(x,z+h/2)],y,w,k,math.atan2(Z-z,X-x))
def save(name,rule,places):
 me=b.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 keys=list(dict.fromkeys(ms+(['End'] if any(j in ms for j in ['Wood','Oak']) else [])))
 for j in keys:me.materials.append(mats[j])
 uv=me.uv_layers.new()
 for f,key,(a,du,dv) in zip(me.polygons,ms,axes):
  d=max(range(3),key=lambda j:abs(f.normal[j]))
  wood=key in ('Wood','Oak')
  if wood and a==d and type(a)==int:key='End'
  f.material_index=keys.index(key)
  for i in f.loop_indices:
   p=me.vertices[me.loops[i].vertex_index].co
   if wood and key!='End':
    if type(a)==float:u=p.x*math.cos(a)+p.z*math.sin(a);v=p.y if d!=1 else p.z*math.cos(a)-p.x*math.sin(a)
    else:u=p[a];v=p[3-d-a]
    u/=2;v/=.8
   else:u=p[(d+1)%3];v=p[(d+2)%3]
   uv.data[i].uv=(u+du,v+dv)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 for i,(x,y,z,rot) in enumerate(places):
  o=b.data.objects.new(name,me);sc.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler.z=math.radians(rot)
  mod=o.modifiers.new('Edges','BEVEL');mod.width=.006 if fine else .003;mod.segments=2 if fine else 1;mod.use_clamp_overlap=False;mod.harden_normals=True
 manifest[name]=dict(rule=rule,instances_xyz_m_yaw_deg=places,materials=keys,size_m=[round(max(p[i] for p in vs)-min(p[i] for p in vs),6) for i in range(3)])
C='SpanCenter';A='AllBoundaries';I='InteriorBoundary';S='Start';E='End'
centers=[(x,0,0,0) for x in (-2,2)];edges=[(x,0,0,0) for x in (-4,0,4)]
start()
for i in range(20):
 x=-1.9+i*.2
 box(x,0,-.075,.2,2.4,.15,random.choice(['Wood']*4+['Oak']))
for y in [-.9,0,.9]:box(0,y,-.33,4,.26,.36)
save('Span',C,centers)
start()
for s in [-1,1]:
 for x in [-1,1]:
  for z in [.49,.983]:box(x,s*1.1,z,1.82,.118,.123,'Wood')
save('Panels',C,centers)
for name,role,places in [('MidPost',C,centers),('JointPost',A,edges)]:
 start()
 for s in [-1,1]:
  box(0,s*1.1,.55,.18,.2,1.1,'Wood')
  box(0,s*1.213,.02,.113,.026,.29,'Iron')
  for z in [-.068,.107,.49,.98]:pin(0,s*(1.238 if z<.2 else 1.212),z,.032)
 save(name,role,places)
start()
box(0,0,-.63,.43,2.36,.24)
for s in [-1,1]:
 y=s*.9
 for i in range(3):
  w=.9-.095*i
  for dx in [-1,1]:
   for dy in [-1,1]:box(dx*w/4,y+dy*w/4,-2.31+i*.18,w/2,w/2,.18,'Stone' if i else 'Moss')
 box(0,y,-1.305,.37,.37,1.11)
 for t in [-1,1]:
  poly=[(.185,-1.62), (1.295,-.51),(.995,-.51),(.185,-1.32)]
  prism([(x*t,z) for x,z in poly],y,.29)
  box(t*.117,s*1.103,-1.327,.13,.036,.32,'Iron')
  pin(t*.117,s*1.133,-1.416)
  pin(t*.117,s*1.133,-1.244)
 box(0,s*1.047,-.33,.81,.034,.14,'Iron')
 for x in [-.326,-.122,.122,.326]:pin(x,s*1.076,-.33)
save('Trestle',I,[(0,0,0,0)])
start()
for j in range(9):
 n=3+j%2;w=(2.6-.02*j)/n
 for i in range(n):box(.32,(i-(n-1)/2)*w,-2.295+j*.21,.64,w,.21,'Stone' if j else 'Moss')
save('Bank',S,[(-4,0,0,0),(4,0,0,180)])
manifest['Bank']['rules']=[S,E];manifest['Bank']['rule']='Start + End'
start()
for i in range(6):
 x=-1.65+i*.3;z=-.85+.17*i
 box(x,0,z-.045,.3,2,.09,'Wood')
 box(x-.115,0,z-.13,.07,2,.08)
for s in [-1,1]:
 y=s*1.1
 prism([(-1.8,-1.157),(0,-.137),(0,0),(-.09,0),(-.09,.132),(-1.8,-.837)],y,.2,'Oak',math.atan2(1.02,1.8))
 prism([(-1.67,-.763333333),(-1.49,-.661333333),(-1.49,.21),(-1.67,.21)],y,.2,'Wood',2)
 for z in [.49,.983]:beam(-1.49,-.09,y,z-.844,z-.051,.12,.12,'Wood')
 box(-1.57,s*1.214,-.875,.38,.028,.092,'Iron')
 for x in [-1.7,-1.47]:pin(x,s*1.24,-.875)
 for z in [-.39,.084]:pin(-1.58,s*1.212,z)
save('Steps',S,[(-4,0,0,0)])


exec((folder.parent/'view.py').read_text(encoding='utf-8-sig'))


