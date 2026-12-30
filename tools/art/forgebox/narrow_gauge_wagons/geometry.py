import bpy as b,bmesh,sys,math,random,json
from math import *
from mathutils import Vector as V,Quaternion,Matrix
from pathlib import Path
root=Path(__file__).resolve().parent
S=3
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene; sc.unit_settings.system='METRIC';b.context.preferences.filepaths.save_version=0
def source(name):exec(compile((root/name).read_text('utf8'),name,'exec'),globals())
pal={'iron':('393b42',.79,.45),'edge':('646064',.74,.34),'dark':('18191f',.68,.46),'rim':('92867a',.91,.29),'brass':('ba8644',.83,.32),'copper':('ac5c36',.79,.35),'wood':('603621',0,.56),'seat':('3c2319',0,.52),'face':('eadab2',.05,.5),'cyan':('20bbcd',.34,.26),'root':('193039',.58,.35),'glass':('428597',.25,.25),'floor':('958777',0,.81),'guide':('b77e45',.1,.55)}
def rgb(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
mats={}
for k,(h,metal,rough) in pal.items():
 m=b.data.materials.new(k);mats[k]=m;m.use_nodes=True;m.diffuse_color=rgb(h)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=rgb(h);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if S==1 and k not in ['floor','guide','glass']:p.inputs['Metallic'].default_value=.08;p.inputs['Base Color'].default_value=rgb('9a938c' if k not in ['dark','iron'] else '686364')
 if k=='cyan':p.inputs['Emission Color'].default_value=rgb('27f3ff');p.inputs['Emission Strength'].default_value=3
C={}
def group(k):
 global col
 if k not in C:
  C[k]=b.data.collections.new(k);sc.collection.children.link(C[k])
 col=C[k]
X=(1,0,0);Y=(0,1,0);Z=(0,0,1);O=(0,0,0)
def obj(n,mesh,c,mat=None,be=0,par=None,rot=None):
 o=b.data.objects.new(n,mesh);col.objects.link(o)
 if par:o.parent=par;o.location=V(c)-V(par.location)
 else:o.location=c
 if rot:o.rotation_mode='QUATERNION';o.rotation_quaternion=rot
 if mesh and not mesh.materials:mesh.materials.append(mats[mat])
 if be:
  md=o.modifiers.new('Edge radius','BEVEL');md.width=be;md.segments=2 if S<3 else 3;md.harden_normals=True
  md=o.modifiers.new('Face normals','WEIGHTED_NORMAL');md.keep_sharp=True
 if not mesh:o.empty_display_type='PLAIN_AXES';o.empty_display_size=.085
 return o
def empty(n,c):return obj(n,None,c)
cache={}
def primitive(key,fn):
 if key not in cache:
  bm=bmesh.new();bm.loops.layers.uv.new('UVMap');fn(bm)
  me=b.data.meshes.new(key[0]);bm.to_mesh(me);bm.free();cache[key]=me
 return cache[key]
def box(n,c,d,k='iron',be=.006,par=None,rot=None):
 def make(bm):
  bmesh.ops.create_cube(bm,size=1,calc_uvs=True)
  for v in bm.verts:v.co=V([v.co[i]*d[i]for i in range(3)])
 return obj(n,primitive(('Block',tuple(d),k),make),c,k,min(be,min(d)*.24),par,rot)
def cyl(n,c,r,l,k='iron',ax=Z,be=.004,par=None,N=40,r2=None):
 def make(bm):
  bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=N,radius1=r,radius2=r2 if r2 is not None else r,depth=l,calc_uvs=True)
  for f in bm.faces:f.smooth=len(f.verts)==4 and N>10
 return obj(n,primitive(('Lathe',r,l,k,N,r2),make),c,k,min(be,l*.21,r*.24),par,V(ax).to_track_quat('Z','Y'))
def bar(n,a,d,r,k='iron',par=None,N=20):
 a=V(a);d=V(d);return cyl(n,(a+d)/2,r,(d-a).length,k,d-a,.001,par,N)
def ball(n,c,r,k='iron',par=None):
 return obj(n,primitive(('Ball',r,k),lambda bm:bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=r,calc_uvs=True)),c,k,0,par)
def mesh(n,c,verts,faces,k,be=0,par=None):
 me=b.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
 return obj(n,me,c,k,be,par)
def ring(n,c,r,w,k='iron',ax=Y,par=None):
 def make(bm):
  N=48;M=10
  vv=[bm.verts.new(((r+w*cos(j*tau/M))*cos(i*tau/N),(r+w*cos(j*tau/M))*sin(i*tau/N),w*sin(j*tau/M)))for i in range(N)for j in range(M)]
  for i in range(N):
   for j in range(M):
    f=bm.faces.new([vv[a%N*M+q%M]for a,q in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]]);f.smooth=True
 return obj(n,primitive(('Ring',r,w,k),make),c,k,0,par,V(ax).to_track_quat('Z','Y'))
def pipe(n,coords,r,k='copper',par=None,soft=.074):
 # Rounded corners, tangent-continuous tubular sweep
 q=list(map(V,coords));pts=[q[0]]
 for i in range(1,len(q)-1):
  a,c,d=q[i-1:i+2];t=min(soft,(a-c).length*.45,(d-c).length*.45)
  u=c+(a-c).normalized()*t;v=c+(d-c).normalized()*t
  for j in range(7):
   s=j/6;pts.append(u*(1-s)**2+c*2*s*(1-s)+v*s*s)
 pts.append(q[-1]);N=16;vv=[];ff=[];normal=None
 for i,p in enumerate(pts):
  along=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
  if normal is None:normal=along.orthogonal()
  normal=(normal-normal.dot(along)*along).normalized();side=along.cross(normal)
  for j in range(N):vv.append(p-q[0]+r*(normal*cos(j*tau/N)+side*sin(j*tau/N)))
  if i:
   for j in range(N):
    l=i*N+j;u=i*N+(j+1)%N;ff.append((l-N,u-N,u,l))
 ff.extend((tuple(reversed(range(N))),tuple(range(len(vv)-N,len(vv)))))
 o=mesh(n,q[0],vv,ff,k,0,par)
 for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
 return o
def bolt(c,ax=Y,r=.013,k='brass',par=None):
 cyl('Fastener',c,r,r*1.04,k,ax,.0009,par,8)
