import bpy as b,bmesh,math,os
from math import sin,cos,pi
from mathutils import Vector
os.chdir(os.path.dirname(os.path.abspath(__file__)))
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC'
b.context.preferences.filepaths.save_version=0
mats=[]
for name,rgb,metal in [('Oak',(.105,.041,.018),0),('Brass',(.66,.34,.084),.78),('Iron',(.068,.052,.04),.67),('Vellum',(.78,.57,.316),0),('Oxblood',(.195,.019,.012),0),('Ink',(.09,.039,.018),0)]:
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1);m.metallic=metal;m.roughness=.38 if metal else .73
 n=m.node_tree.nodes;link=m.node_tree.links.new;p=n.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=m.roughness
 def node(kind,x):
  a=n.new('ShaderNode'+kind);a.location=(x,100);return a
 tex=node('TexCoord',-1200);v=node('VectorMath',-1000);v.operation='MULTIPLY';v.inputs[1].default_value=(7,5,.55) if name=='Oak' else (1,1,1)
 noise=node('TexNoise',-780);noise.inputs['Scale'].default_value=18 if name=='Oak' else 78;noise.inputs['Detail'].default_value=6
 ramp=node('ValToRGB',-510)
 for e,t,mul in zip(ramp.color_ramp.elements,[.26,.74],[.33,1.39]):
  e.position=t;e.color=(*[x*mul for x in rgb],1)
 link(tex.outputs['Object'],v.inputs[0]);link(v.outputs[0],noise.inputs[0]);link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs[0])
 bump=node('Bump',-200);bump.location.y=-180;bump.inputs['Distance'].default_value=.0007
 link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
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
def board():
 poly=[(0,-5),(19,-14),(22,-19),(22,-48),(18,-53),(0,-64),(-18,-53),(-22,-48),(-22,-19),(-19,-14)]
 slab(poly,0,3.2,0,.38)
 for scale,width,depth,mat in [(1,.064,-1.7,2),(.938,.016,-1.85,1),(.89,.008,-1.72,1)]:
  loft([[(x*f,y,(z+34)*f-34) for f,y in [(scale,depth-.12),(scale-width,depth-.12),(scale-width,depth+.2),(scale,depth+.2)]] for x,z in poly],mat,loop=True)
 for x,z in poly:
  lathe(x*.967,-1.83,(z+34)*.967-34,[(-.29,.21),(-.12,.42),(.18,.42)],1,'y',10)
 for x in (-11,0,11):
  h=38 if x else 55
  box(x,-1.604,-34,.085,.02,h,5,0)
 ring(0,0,0,3.6,.59,2);box(0,0,-5.7,2.7,2.3,3.8,2,.26)
 lathe(0,-1.6,-10,[(-.5,1.1),(0,1.4),(.5,1.4)],1,'y')
def emblem():
 ring(-9,-2.36,-27,4.35,.86,1)
 ring(-9,-1.96,-27,2.88,.41,1)
 box(4.5,-2.18,-27,19,1.4,1.75,1,.26)
 for x in [-3,-1,12.9]:lathe(x,-2.23,-27,[(-.42,1.15),(-.22,1.46),(.22,1.46),(.42,1.15)],1,'x')
 for x,h in [(8,3),(10.2,2),(12.4,4)]:box(x,-2.18,-27-h/2,1.65,1.35,h,1,.14)
 lathe(0,-3.43,-40,[(-13,2.15),(-12.65,2.44),(-10,2.17),(9,2.19),(12.65,2.48),(13,2.12)],3,'x')
 for x in [-13.03,13.03]:lathe(x,-3.43,-40,[(-.06,1.42),(.06,1.42)],5,'x')
 lathe(0,-3.43,-40,[(-1.5,2.37),(1.5,2.37)],4,'x')
 for sign in (-1,1):slab([(0,-41),(sign*2,-41),(sign*4,-48),(sign*2.35,-46.8),(sign*.78,-48)],-2.33,1.51,4)
 lathe(0,-5.48,-41,[(-.96,2.31),(-.7,2.61),(.3,2.61)],1,'y')
 ring(0,-6.49,-41,1.79,.16,4,16)
 for z in (-17,-53):slab([(0,z+2),(1,z),(0,z-2),(-1,z)],-1.79,.42,1)
def book():
 for side in (-1,1):
  box(side*11.85,0,.48,23.5,32,.96,4,.28)
  for y in (-14.6,14.6):box(side*22.2,y,.58,2.84,2.86,1.08,1,.16)
  def H(x):return 3.34+1.23*sin(pi*x/23)**.58-.36*x/23
  for i in range(5):
   def level(x,k):return .9+(H(x)-.9)*k/5
   loft([[(side*x,y,level(x,k)) for y,k in [(-15,i),(15,i),(15,i+1),(-15,i+1)]] for x in [.12,.4,1,2,4,7,10,14,18,21,22.58+i*.06]],3,.027)
  for j in range(16):
   y=11.4-1.45*j
   for a,c in [(2.4,6.6),(7.2,12.4),(13,16.3),(16.9,20.5)][:2 if j%5==4 else 4]:
    if j<2 and a<7:continue
    c-=.28*((j+int(a))%4)
    loft([[(side*x,y+v,H(x)+h) for v,h in [(0,-.09),(.084,-.09),(.084,.04),(0,.04)]] for x in (a,(a+c)/2,c)],5)
  box(side*5,10.7,H(5),1.85,2.6,.22,4,.08)
 lathe(0,0,1.34,[(-15.94,1.24),(15.94,1.24)],4,'y')
 box(0,-9,3.42,1.15,13,.13,4)
def seal():
 lathe(0,0,0,[(0,2.48),(.18,2.67),(.65,2.67),(.81,2.42),(1.05,2.42),(1.25,1.85),(1.65,1.12),(2,1.12),(2.14,1.49),(2.52,1.49)],1,N=24)
 lathe(0,0,0,[(2.46,1.31),(3,1.1),(4.5,.92),(6.1,1.42),(7.7,1.93),(8.44,1.76),(8.86,1.4)],0,N=20)
 lathe(0,0,0,[(8.68,1.59),(8.92,1.59),(9.16,1.22),(9.32,.68)],1)
for i,name in enumerate(['Sale','Blank','Charter','Seal']):
 verts=[];faces=[]
 if i<2:
  board()
  if not i:common=verts.copy();emblem()
  else:assert verts==common
 elif i==2:book()
 else:seal()
 name='SM_W04_G01_'+name
 d=b.data.meshes.new(name);faces.sort(key=lambda t:t[0]);d.from_pydata(verts,[],[f for m,f in faces]);d.update()
 used=sorted(set(m for m,f in faces))
 for m in used:d.materials.append(mats[m])
 for p,(m,f) in zip(d.polygons,faces):p.material_index=used.index(m)
 o=b.data.objects.new(name,d);s.collection.objects.link(o);objs.append(o)
 b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
 b.ops.object.shade_smooth_by_angle(angle=.72)
 b.ops.object.mode_set(mode='EDIT');b.ops.mesh.select_all(action='SELECT');b.ops.uv.smart_project(angle_limit=.95,island_margin=.002);b.ops.object.mode_set(mode='OBJECT')
 b.ops.export_scene.fbx(filepath=os.path.abspath(name+'.fbx'),use_selection=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Y',axis_up='Z',bake_anim=False)
 o.location=[(-.25,.12,.65),(.25,.12,.65),(-.04,-.15,0),(.263,-.17,0)][i]
 print('bounds cm',name,[[round(fn(u.co[k] for u in d.vertices)*100,3) for k in range(3)] for fn in (min,max)])
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,0))
floor=b.context.object
ground=b.data.materials.new('Studio');ground.diffuse_color=(.125,.111,.089,1);floor.data.materials.append(ground)
s.world=b.data.worlds.new('Sky');s.world.color=(.43,.49,.59)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.65,-.67,-.1);sun.data.energy=3.6;sun.data.angle=.21;sun.data.color=(1,.86,.68)
b.ops.object.camera_add(location=(1,-4,1.95))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.34
cam.rotation_euler=(Vector((0,0,.326))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.resolution_x=1200;s.render.resolution_y=880;s.render.resolution_percentage=100
s.render.filepath='//preview.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('G01.blend'))
for obj in objs:
 b.ops.import_scene.fbx(filepath=os.path.abspath(obj.name+'.fbx'))
 copy=b.context.selected_objects[0];d=copy.data
 print(obj.name,tuple(round(x*100,2) for x in copy.dimensions),len(d.polygons),len(d.uv_layers),len(d.materials),d.has_custom_normals,flush=True)
 assert len(d.polygons)==len(obj.data.polygons) and (copy.dimensions-obj.dimensions).length<.0001
 from mathutils.kdtree import KDTree
 A=[copy.matrix_world@u.co for u in d.vertices];B=[u.co.copy() for u in obj.data.vertices]
 for src,dst in [(A,B),(B,A)]:
  tree=KDTree(len(dst))
  for k,pt in enumerate(dst):tree.insert(pt,k)
  tree.balance();error=max(tree.find(pt)[2] for pt in src)
  print("max mm",error*1000,flush=True)
  assert error<.00001
 b.data.objects.remove(copy,do_unlink=True)

b.ops.render.render(write_still=True)





