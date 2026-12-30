"""Blender 5.3.1 · Trade. Metres, street along +Y. Run with --background --factory-startup --python build.py."""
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
colors={'Oak':'74482c','Cut':'b1804e','Beam':'412f25','Pewter':'575254','Clay':'a75538','Glaze':'457272','Wool':'23505a','Flax':'ddd0af','Wine':'88372b','Straw':'d5a261','gold':'b38540','Paver':'89817a','Lime':'d3c5a9','Slate':'454850','Clear':'58717d','Ochre':'a97b32','Glass':'4f656b','PortGreenCopper':'48796d','HarbourBrick':'944834'}
mats={}
for k,h in colors.items():
 m=bpy.data.materials.new(k);mats[k]=m
 m.diffuse_color=tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
 m.roughness=.29 if k in ('Glaze','Pewter','gold') else .78
 m.metallic=.82 if k in ('Pewter','gold') else 0
 m.use_nodes=True
 shader=m.node_tree.nodes.get('Principled BSDF')
 shader.inputs['Base Color'].default_value=m.diffuse_color
 shader.inputs['Roughness'].default_value=m.roughness
 shader.inputs['Metallic'].default_value=m.metallic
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
  mod=ob.modifiers.new('Hand eased edges','BEVEL');mod.width=bev;mod.segments=1;mod.harden_normals=True
  mod=ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL');mod.keep_sharp=True
 if sub:
  mod=ob.modifiers.new('Soft profile','SUBSURF');mod.levels=mod.render_levels=sub
 return ob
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

def desk(x,y,w,d,h,k):
 for t in (1,-1):
  for j in (1,-1):
   a=x+t*(w/2-.117);b=y+j*(d/2-.105)
   box('Mortised leg','Beam',(a,b,(h-.105)/2),(.132,.134,h-.105))
   for z in (.097,h-.191):box('Foot block','Oak',(a,b,z),(.168,.163,.114),.009)
   pin((a,b+.083,h-.191),(0,1,0),.021,'gold')
  box('End rail','Oak',(a,y,.217),(.103,d-.14,.131))
  box('Apron','Beam',(x,b,h-.209),(w-.265,.083,.194))
 for j in range(5):box('Slab','Oak' if j!=4 else 'Cut',(x,y+d*((j+.5)/5-.5),h-.053),(w,d/5-.002,.106),.009)
 n=round(w/.69)
 for j in range(n):
  a=(w-.388)/n;X=x-(w-.388)/2+a*(j+.5);Y=y+d/2-.093
  box('Panel','Oak',(X,Y,.489),(a-.004,.071,.746))
  box('Framed inset',k,(X,Y+.041,.496),(a-.073,.03,.566),.008)
  for t in (-1,1):
   box('Bead','Cut',(X+t*(a/2-.062),Y+.063,.496),(.019,.016,.548))
   box('Bead','Cut',(X,Y+.063,.496+t*.261),(a-.111,.016,.019))
  box('Lozenge','gold',(X,Y+.071,.496),(.119,.021,.119),.003,(0,pi/4,0))
  pin((X,Y+.085,.496),(0,1,0),.037,'Beam')
def paper(x,y,h):
 box('Register','Wine',(x,y,h+.023),(.577,.386,.046))
 for t in (-1,1):
  box('Ledger','Flax',(x+t*.139,y,h+.057),(.266,.361,.026))
  for j in range(7):box('Entries','Beam',(x+t*.136,y-.116+j*.037,h+.071),(.174+.035*sin(j),.005,.001),0)
 lathe('Ink','Glaze',(x+.384,y-.07,h),[(0,.054),(.057,.061),(.084,.034),(.099,.04),(.101,.031),(.064,.028)],16)
 beam('Quill','Cut',(x+.384,y-.07,h+.07),(x+.538,y-.07,h+.413),.008)
 fabric('Goose feather','Flax',lambda u,v:(x+.45+.088*v+(.002+.032*sin(pi*v))*(2*u-1),y-.07+.011*sin(u*pi),h+.217+.196*v),3,9,.002,0)
def parcel(x,y,z,w,d,h,k='Flax'):
 box('Wrapped parcel',k,(x,y,z+h/2),(w,d,h),.019)
 for a in (-1,1):
  beam('Fold','Straw',(x+a*w*.452,y+d/2,z+h*.91),(x,y+d/2,z+h*.45),.007)
 for t in (1,-1):
  box('Binding','Beam',(x+t*w*.231,y,z+h/2),(.014,d+.005,h+.005))
 box('String','Beam',(x,y,z+h/2),(w+.005,.012,h+.009))
 box('Consignment slip','Flax',(x+.038,y+.025,z+h+.008),(.127,.087,.006),.001,(0,0,.19))
 lathe('Wax seal','Wine',(x+.021,y,z+h+.011),[(0,.024),(.01,.021)],10)
def sack(x,y,z,s):
 p=[(0,.179),(.047,.239),(.229,.262),(.449,.218),(.56,.132),(.61,.061),(.671,.093),(.729,.145),(.738,.128),(.674,.068),(.63,.043)]
 ob=lathe('Gathered canvas','Straw' if s<1 else 'Flax',(x,y,z),p,24)
 for vert in ob.data.vertices:
  q=vert.co;a=atan2(q.y,q.x);r=1+(.027+.11*q.z)*cos(8*a+q.z*3)
  q.x=q.x*r+.047*q.z;q.y*=r*.892;q.z+=.021*sin(5*a)*q.z if q.z>.001 else 0
 ob.scale=(s,s,s)
 lathe('Rope','Beam',(x+.029*s,y,z+.589*s),[(0,.098*s),(.038*s,.085*s)],14)
 box('Courier tag','Wine',(x+.039*s,y+.143*s,z+.53*s),(.122*s,.014,.15*s),.003,(.56,0,.07))
 tube('Seam','Oak',[(x+s*(r+.048*h),y,z+h*s)for h,r in p[:6]],.005)
for key in ('post','auction'):
 exec(compile((D/(key+'.py')).read_text(encoding='utf-8-sig'),key,'exec'))
for c in bpy.data.collections:
 if c.name.startswith('133'):c.hide_viewport=True;c.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Trade.blend'),compress=True)
runpy.run_path(str(D/'export.py'))



