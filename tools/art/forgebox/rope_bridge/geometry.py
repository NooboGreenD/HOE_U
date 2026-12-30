import numpy as np
from math import pi,cos,sin
kit=b.data.collections.new('Export sources');sc.collection.children.link(kit)
def mesh(name,bevel=.004,demo=False):
 me=b.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 keys=list(dict.fromkeys(ms))
 if 'Wood' in keys or 'Oak' in keys:keys.append('End')
 for j in keys:me.materials.append(mats[j])
 uv=me.uv_layers.new()
 for f,key,a in zip(me.polygons,ms,axes):
  d=max(range(3),key=lambda j:abs(f.normal[j]))
  if key=='Hemp':
   f.use_smooth=True
   for i,st in zip(f.loop_indices,a):uv.data[i].uv=st
  else:
   grain=a[0]
   if key in ['Wood','Oak'] and d==grain:key='End'
   for i in f.loop_indices:
    p=me.vertices[me.loops[i].vertex_index].co
    if key in ['Wood','Oak']:u=p[grain]/2;v=p[3-grain-d]/.8
    else:u=p[(d+1)%3];v=p[(d+2)%3]
    uv.data[i].uv=(u+a[1],v+a[2])
  f.material_index=keys.index(key)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 o=b.data.objects.new(name,me)
 if demo:sc.collection.objects.link(o);return o
 kit.objects.link(o);o.hide_render=True
 if bevel:
  mod=o.modifiers.new('Edges','BEVEL');mod.width=bevel;mod.segments=2 if fine else 1;mod.angle_limit=.28
  if 'Hemp' in keys:mod.limit_method='ANGLE';mod.angle_limit=1.1
 manifest[name]=dict(materials=keys,size_m=[round(max(p[i] for p in vs)-min(p[i] for p in vs),6) for i in range(3)],placements_m_rotXYZ_deg=[])
 o.hide_set(True)
def place(name,x,y,z,ry=0,rz=0):
 o=b.data.objects[name].copy();o.name='Demo_'+name;sc.collection.objects.link(o);o.hide_render=False;o.hide_set(False);o.location=(x,y,z);o.rotation_euler=(0,ry,rz)
 manifest[name]['placements_m_rotXYZ_deg'].append([round(float(v),7) for v in [x,y,z,0,math.degrees(ry),math.degrees(rz)]])
def cord(path,r=.03,N=16):
 path=[V(a) for a in path];i=len(vs);v=0;ref=V((1,0,0)) if abs((path[1]-path[0]).normalized().x)<.8 else V((0,1,0))
 for j,p in enumerate(path):
  t=(path[min(j+1,len(path)-1)]-path[max(0,j-1)]).normalized()
  ref=(ref-t*t.dot(ref)).normalized();B=t.cross(ref)
  vs.extend(tuple(p+r*(ref*cos(k*2*pi/N)+B*sin(k*2*pi/N))) for k in range(N))
  if j:
   V1=v+(p-path[j-1]).length
   for k in range(N):
    a=i+(j-1)*N+k;d=i+(j-1)*N+(k+1)%N
    fs.append((a,d,d+N,a+N));ms.append('Hemp');axes.append([(k/N,v),((k+1)/N,v),((k+1)/N,V1),(k/N,V1)])
   v=V1
start()
# slight wear along edges, stable central walking surface
poly=[(-.2,-.05),(.2,-.05),(.2,.033),(.192,.047),(.157,.05),(-.113,.05),(-.171,.048),(-.2,.038)]
prism(poly,0,1.8,'Wood',1)
mesh('Plank',.004)
start()
for z,Z,k in [(-.65,-.565,'Oak'),(-.565,-.515,'Iron'),(-.515,.477,'Oak'),(.477,.523,'Iron'),(.523,.65,'Oak')]:
 box(0,0,(z+Z)/2,.18,.18,Z-z,k,2)
mesh('Post',.005)
start();cord([(0,0,i/20-.5) for i in range(21)])
mesh('Rope',0)
manifest['Rope']['UV0']='U circumference 0..1, V 0..1 along +Z, 20 axial intervals; open ends'
start()
# lashing turns around post and hand rope
for j in range(3):
 z=(j-1)*.029
 path=[]
 for x,y,a in [(.085,.15,0),(-.085,.15,pi/2),(-.085,-.085,pi),(.085,-.085,3*pi/2)]:
  for t in range(6):path.append((x+.021*cos(a+t*pi/10),y+.021*sin(a+t*pi/10),z))
 cord(path+[path[0]],.013,8)
mesh('Lashing',0)
start()
box(0,0,0,.159,1.9,.096,'Oak',1)
for s in [-1,1]:
 box(0,s*.931,-.083,.152,.038,.07,'Iron')
mesh('CrossTie',.003)
start()
for i in range(3):
 w=.78-.082*i
 for j in [-1,1]:box(j*w/4,0,-.67+.26*i,w/2,w,.26,'Stone')
for a,d in [(-.02,.063),(.153,.772),(.862,1.)]:box(0,0,(a+d)/2,.254,.254,d-a,'Oak',2)
for z in [.108,.817]:box(0,0,z,.278,.278,.09,'Iron')
mesh('Anchor',.008)
def profile(x):return .8*(x+9)/18-1.2*(1-(x/9)**2)
def slope(x):return .8/18+2.4*x/81
X=np.linspace(-9,9,6001);D=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(profile(X))))]
xs=np.interp(np.linspace(.2,D[-1]-.2,45),D,X)
for i,x in enumerate(xs):
 z=profile(x);ang=-math.atan(slope(x))
 place('Plank',x,0,z-.05,(-ang if i%2 else ang),pi*(i%2))
 if i%4==0:
  place('CrossTie',x,0,z-.216,ang)
  for s in [-1,1]:
   place('Post',x,s*1.04,z+.38)
   for h in [.49,.905]:place('Lashing',x,s*1.04,z+h,0,pi if s<0 else 0)
routes=[]
for s in [-1,1]:
 for end in [-1,1]:place('Anchor',end*9.51,s*1.04,profile(end*9))
 for Y,H in [(.74,-.133),(1.16,.49),(1.16,.905)]:

  path=[(float(x),s*Y,float(profile(x)+H)) for x in np.linspace(-9,9,181)]
  if H>0:path=[(-9.51,s*1.201,H)]+path+[(9.51,s*1.201,.8+H)]
  start();cord(path);mesh('Rope preview',0,True);routes.append(path)
manifest['Rope']['demo_paths_m']=routes
for s in [-1,1]:
 h=profile(9*s);start();box(10.21*s,0,(h-3.8)/2,2.4,3.3,h+2.2,'Stone');box(10.22*s,0,h-.41,2.36,1.3,.78,'Stone');box(10.22*s,0,h-.01,2.36,1.8,.02,'Stone');mesh('Bank preview',0,True)
exec((folder.parent/'view.py').read_text(encoding='utf-8-sig'))



