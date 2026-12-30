"""Blender 5.3.1 · House 000. Metres, street along +Y. Run with --background --factory-startup --python build.py."""
from math import *
import bpy,mathutils,random,json,gzip,runpy
from pathlib import Path
V=mathutils.Vector
D=Path(__file__).parent
rng=random.Random(41003)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
base=json.load(gzip.open(D/'source.json.gz','rt'))
colors={'Oak':'74482c','Cut':'b1804e','Beam':'412f25','Pewter':'575254','Clay':'a75538','Glaze':'457272','Wool':'23505a','Flax':'ddd0af','Wine':'88372b','Straw':'d5a261','gold':'b38540','Paver':'89817a','Lime':'d3c5a9','Slate':'454850','Clear':'58717d','Ochre':'a97b32','Glass':'4f656b','PortGreenCopper':'48796d','HarbourBrick':'944834'}
mats={}
for k,h in colors.items():
 m=bpy.data.materials.new(k);mats[k]=m
 m.diffuse_color=tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
 m.roughness=.29 if k in ('Glaze','Pewter','gold') else .78
 m.metallic=.82 if k in ('Pewter','gold') else 0
def group(name):
 global col
 col=bpy.data.collections.new(name)
 sc.collection.children.link(col)
def mesh(name,k,pts,faces,smooth=False,bev=0,sub=0):
 me=bpy.data.meshes.new(name)
 me.from_pydata(pts,[],faces);me.update()
 ob=bpy.data.objects.new(name,me);col.objects.link(ob)
 me.materials.append(mats[k])
 if smooth:
  for p in me.polygons:p.use_smooth=True
 if bev:
  mod=ob.modifiers.new('Hand eased edges','BEVEL');mod.width=bev;mod.segments=2;mod.harden_normals=True
  mod=ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL');mod.keep_sharp=True
 if sub:
  mod=ob.modifiers.new('Soft profile','SUBSURF');mod.levels=mod.render_levels=sub
 return ob
group('00 • H03 reference • excluded')
for key,scale,z in [('Shell',1.0870667838086345,-.04),('Room',1,.033)]:
 for k,(p,n,sh,t,uv) in base[key].items():
  ob=mesh(key+' / '+k,k,[(x*scale/100,y*scale/100,h*scale/100+z) for x,y,h in p],[(a,c,b) for a,b,c in t])
  ob.hide_select=True
def box(name,k,p,d,bevel=.004,rot=(0,0,0)):
 pts=[(x*d[0]/2,y*d[1]/2,z*d[2]/2) for z in (-1,1) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 ob=mesh(name,k,pts,[(3,2,1,0),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4)for j in range(4)],bev=min(bevel,min(d)*.32))
 ob.location=p;ob.rotation_euler=rot;return ob
def beam(name,k,p,q,w,h=None,bevel=.005):
 p,q=V(p),V(q)
 ob=box(name,k,(p+q)/2,((q-p).length,w,h or w),bevel)
 ob.rotation_euler=(q-p).to_track_quat('X','Z').to_euler()
 return ob
def lathe(name,k,p,profile,n=24,axis=(0,0,1),smooth=True):
 pts=[(r*cos(t*tau/n),r*sin(t*tau/n),z)for z,r in profile for t in range(n)]
 faces=[]
 for i in range(len(profile)-1):
  for j in range(n):
   a=i*n+j;b=i*n+(j+1)%n;faces.append((a,b,b+n,a+n))
 faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
 ob=mesh(name,k,pts,faces,smooth);ob.location=p;ob.rotation_euler=V(axis).to_track_quat('Z','Y').to_euler()
 for f in list(ob.data.polygons)[-2:]:f.use_smooth=False
 return ob
def pin(p,axis,r=.022,k='Pewter'):
 return lathe('Peened fastener',k,p,[(-r*.36,r*.82),(0,r),(r*.34,r*.88),(r*.54,r*.52)],8,axis,False)
def tube(name,k,pts,r=.006,loop=False,n=6):
 path=[V(a) for a in pts];vs=[];faces=[]
 for i,p in enumerate(path):
  t=(path[(i+1)%len(path) if loop else min(i+1,len(path)-1)]-path[i-1 if loop or i else 0]).normalized()
  normal=t.orthogonal().normalized() if i==0 else (normal-t*normal.dot(t)).normalized()
  binormal=t.cross(normal)
  vs.extend([p+r*(normal*cos(a*tau/n)+binormal*sin(a*tau/n))for a in range(n)])
 for j in range(len(path) if loop else len(path)-1):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n;faces.append((a,b,(b+n)%len(vs),(a+n)%len(vs)))
 if not loop:faces.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
 return mesh(name,k,vs,faces,True)
def fabric(name,k,fun,n,m,thick=.005,sub=1):
 pts=[fun(i/n,j/m) for j in range(m+1) for i in range(n+1)]
 faces=[(a,a+1,a+n+2,a+n+1)for j in range(m) for a in range(j*(n+1),j*(n+1)+n)]
 ob=mesh(name,k,pts,faces,True,sub=sub)
 if thick:
  mod=ob.modifiers.new('Turned hem','SOLIDIFY');mod.thickness=thick;mod.offset=-1
 return ob

for key in ('exterior','workshop','domestic'):
 exec(compile((D/(key+'.py')).read_text(encoding='utf-8-sig'),key,'exec'))
bpy.ops.wm.save_as_mainfile(filepath=str(D/'House000.blend'),compress=True)
runpy.run_path(str(D/'export.py'))
