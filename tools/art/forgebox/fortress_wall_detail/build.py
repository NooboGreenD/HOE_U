import bpy as b,bmesh,sys,math,json,random
from mathutils import Vector as V
from pathlib import Path
root=Path(__file__).parent
def run(f):exec((root/f).read_text(encoding='utf-8-sig'),globals())
args=sys.argv[sys.argv.index('--')+1:]
fine=args.pop(0)=='2'
folder=root/('02_Detail' if fine else '01_Gray');folder.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True);b.context.preferences.filepaths.save_version=0
sc=b.context.scene;manifest={};mats={}
def group(n):
 co=b.data.collections.new(n);sc.collection.children.link(co);return co
studio=group('Studio');kit=group('Local modules');demo=group('Assembly');bend=group('Bend test')
for k,c in dict(Ashlar=.36,Foot=.224,Dress=.415,Crown=.51,Paving=.4,Metal=.095,Bed=.18,Boot=.052,Guide=.29).items():
 m=mats[k]=b.data.materials.new(k);m.diffuse_color=(c,c*.974,c*.92,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs[0].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=.79
 if fine and k not in ('Bed','Boot','Guide'):run('surface.py')
def start():
 global vs,fs,ms,shifts
 vs=[];fs=[];ms=[];shifts=[]
def extrusion(a,d,poly,k,axis=0):
 n=len(poly);r=len(vs);off=(random.random(),random.random())
 for x in [a,d]:
  for y,z in poly:vs.append((x,y,z) if not axis else (y,x,z))
 fs.extend([tuple(range(r,r+n)),tuple(range(r+n,r+2*n))])
 for j in range(n):
  l=r+j;q=r+(j+1)%n;fs.append((l,q,q+n,l+n))
 ms.extend([k]*(n+2));shifts.extend([off]*(n+2))
def slab(a,d,y,Y,z,Z,k='Dress',e=.009):
 # chamfered section, flat mating ends
 if e:
  poly=[(y+e,z),(Y-e,z),(Y,z+e),(Y,Z-e),(Y-e,Z),(y+e,Z),(y,Z-e),(y,z+e)]
 else:poly=[(y,z),(Y,z),(Y,Z),(y,Z)]
 extrusion(a,d,poly,k)
def masonry(a,d,y,Y,z,Z,count,k,seed):
 rg=random.Random(seed);L=(d-a)/count
 div=[a]+[a+(i+rg.uniform(-.19,.19))*L for i in range(1,count)]+[d]
 for i,(l,r) in enumerate(zip(div,div[1:])):
  e=rg.uniform(.006,.014)
  poly=[(l,z),(r,z),(r,Z),(l,Z)]
  if i<count-1:poly[1:3]=[(r-e,z),(r,z+e),(r,Z-e),(r-e,Z)]
  if i>0:poly=[(l,z+e),(l+e,z)]+poly[1:-1]+[(l+e,Z),(l,Z-e)]
  extrusion(y,Y,poly,k,1)
def emit(name,curve,rule):
 me=b.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 keys=list(dict.fromkeys(ms))
 for j in keys:me.materials.append(mats[j])
 uv=me.uv_layers.new(name='UV0')
 for f,key,(u,v) in zip(me.polygons,ms,shifts):
  f.material_index=keys.index(key);d=max(range(3),key=lambda j:abs(f.normal[j]))
  for i in f.loop_indices:
   x,y,z=me.vertices[me.loops[i].vertex_index].co
   a,h=((x,y) if d==2 else (x,z) if d==1 else (y,z))
   if key in ['Ashlar','Foot']:st=((a+3.05)/6.1,h/4)
   elif key=='Paving':st=((x+3.05)/6.1,(y+3.24)/6.48)
   else:st=(a/1.53+u,h/1.53+v)
   uv.data[i].uv=st
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 if curve:
  for i in range(1,24):
   x=6.10*(i/24-.5)
   bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000003,plane_co=(x,0,0),plane_no=(1,0,0))
 bm.normal_update();assert all(e.is_manifold for e in bm.edges)
 bm.to_mesh(me);bm.free();me.update()
 o=b.data.objects.new(name,me);kit.objects.link(o);o.hide_render=True;o.hide_set(True)
 manifest[name]=dict(materials=keys,anchor=rule,forward='X',size_m=[round(max(p[i] for p in vs)-min(p[i] for p in vs),6) for i in range(3)],instances=[])
def module(name,x=0,y=0,z=0):
 o=b.data.objects.new('Demo_'+name,b.data.objects[name].data);demo.objects.link(o);o.location=(x,y,z);manifest[name]['instances'].append([x,y,z,0]);return o
a=-3.05;d=3.05
def core():
 start()
 # continuous structural solid, weather belt, inward frieze, flush pavement
 profile=[(-3.84,-3),(-3.84,.55),(-3.78,.61),(-3.78,1.42),(-3.62,1.58),(-3.62,22.89),(-3.84,22.89),(-3.81,22.97),(-3.81,23.09),(-3.84,23.12),(-3.84,23.4)]
 extrusion(a,d,profile+[(-y,z) for y,z in profile[::-1]],'Ashlar')
 for i in range(22):
  j=min(i,20-i);ms[2+i]='Paving' if i==10 else 'Foot' if j<=2 else 'Ashlar' if j==4 else 'Dress'
 for s in [-1,1]:
  for j in range(6):
   x=a+(j+.5)*6.1/6
   pts=[(3.62,22.0),(3.654,22.0),(3.66,22.13),(3.729,22.22),(3.753,22.42),(3.818,22.53),(3.818,22.71),(3.84,22.74),(3.84,22.89),(3.62,22.89)]
   extrusion(x-.212,x+.212,[(s*y,z) for y,z in pts],'Dress')
run('chisel.py')
if fine:masonry=chisels
def para(variant):
 global slab
 orig=slab
 if fine:slab=lambda l,r,y,Y,z,Z,k='Dress',e=.013:cut(l,r,y,Y,z,Z,k,min(e,.02))
 start()
 for side,s in enumerate([-1,1]):
  y,Y=sorted((s*3.24,s*3.84))
  for j in range(3):
   masonry(a,d,y+.009,Y-.009,.25*j,.25*j+.25,[10,9,11][j],'Dress',80*variant+side*9+j)
  masonry(a,d,y,Y,.75,.9,10,'Crown',23+side+variant*3)
  for j in range(5):
   x=-2.44+j*1.22
   slit=(j in ([1,3] if variant==0 else [0,2,4]))
   for t in range(2):
    z=.9+.27*t;Z=z+.27
    if slit:
     for sign in [-1,1]:
      b0,b1=sorted((x+sign*.347,x+sign*.042));slab(b0,b1,y+.016,Y-.016,z,Z)
    else:slab(x-.347,x+.347,y+.016,Y-.016,z,Z)
   slab(x-.36,x+.36,y,Y,1.44,1.6,'Crown',.026)
 slab=orig
for suffix,curve in [('Straight',False),('Curve',True)]:
 random.seed(610);core();emit('Core610_'+suffix,curve,'base')
 for j in range(2):
  random.seed(900+j);para(j);emit('Parapet610_'+suffix+('B' if j else 'A'),curve,'walk')
start();slab(a,d,-3.84,3.84,-18,0,'Foot',0);emit('Foundation610',True,'core_bottom')
start()
for i in [-1,1]:
 slab(-.142,.142,-.209,0,i*.104-.012,i*.104+.012,'Metal',.003)
 slab(i*.13-.012,i*.13+.012,-.209,0,-.092,.092,'Metal',.003)
slab(-.118,.118,-.019,0,-.092,.092,'Metal',0)
emit('Scupper',False,'wall_face')
for i in range(-2,3):
 module('Core610_Straight',i*6.1);module('Parapet610_Straight'+('B' if i%2 else 'A'),i*6.1,0,23.4)
for x in [-10.2,-1.51,7.44]:module('Scupper',x,-3.62,21.3)
run('stain.py')
run('studio.py')


