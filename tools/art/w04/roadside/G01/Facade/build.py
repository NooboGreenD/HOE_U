import bpy as b,bmesh,math,os
from math import sin,cos,pi
from mathutils import Vector
os.chdir(os.path.dirname(os.path.abspath(__file__)))
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC'
b.context.preferences.filepaths.save_version=0
mats=[]
for name,rgb,metal in [('Copper',(.4,.132,.048),.72),('Brass',(.66,.34,.084),.78),('Iron',(.068,.052,.04),.67),('Amber',(.78,.57,.316),0),('Oxblood',(.195,.019,.012),0),('Ink',(.09,.039,.018),0)]:
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1);m.metallic=metal;m.roughness=.38 if metal else .73
 n=m.node_tree.nodes;link=m.node_tree.links.new;p=n.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=m.roughness
 def node(kind,x):
  a=n.new('ShaderNode'+kind);a.location=(x,100);return a
 tex=node('TexCoord',-1200);v=node('VectorMath',-1000);v.operation='MULTIPLY';v.inputs[1].default_value=(1,1,1)
 noise=node('TexNoise',-780);noise.inputs['Scale'].default_value=11 if name=='Copper' else 78;noise.inputs['Detail'].default_value=6
 ramp=node('ValToRGB',-510)
 for e,t,mul in zip(ramp.color_ramp.elements,[.26,.74],[.33,1.39]):
  e.position=t;e.color=(*[x*mul for x in rgb],1)
 link(tex.outputs['Object'],v.inputs[0]);link(v.outputs[0],noise.inputs[0]);link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs[0])
 bump=node('Bump',-200);bump.location.y=-180;bump.inputs['Distance'].default_value=.0007
 link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
 if name=='Amber':p.inputs['Emission Color'].default_value=(1,.39,.066,1);p.inputs['Emission Strength'].default_value=2.3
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
def tube(path,r,m,N=10,closed=False):
 path=[Vector(pt) for pt in path]
 rows=[]
 for j,p in enumerate(path):
  T=(path[(j+1)%len(path) if closed else min(j+1,len(path)-1)]-path[j-1 if closed or j else 0]).normalized()
  if not j:U=T.orthogonal().normalized()
  V=T.cross(U).normalized();U=V.cross(T).normalized()
  rows.append([p+r*(U*cos(2*pi*k/N)+V*sin(2*pi*k/N)) for k in range(N)])
 loft(rows,m,loop=closed)
def rod(a,c,r,m):tube([a,c],r,m,8)
def lamp(sign):
 x=sign*9;y=-39
 slab([(0,20),(5,15),(5,-14),(0,-20),(-5,-14),(-5,15)],-1,2,2,.22)
 box(0,-2.31,0,6.6,1,26,1,.28)
 for z in (-14,14,0):lathe(0,-2.62,z,[(-1,1.05),(-.7,1.6),(.9,1.6)],1,'y',8)
 rod((0,-2,7),(x,y,7),2.02,2)
 rod((0,-2,-10),(x,y,7),1.53,1)
 for z in (-10,7):lathe(0,-3,z,[(-2,2.52),(0,3.2),(1,3.2)],1,'y',10)
 for side in (-1,1):
  path=[]
  for j in range(28):
   a=pi*.5+j*.226;R=7.8-j*.21
   d=12+R*cos(a)
   path.append((x*(d-2)/37+side*1.6,-d,-.28+R*sin(a)))
  tube(path,.79,1,7)
 lathe(x,y,0,[(-4,.34),(.2,2.58),(2,1.49),(4,3.4),(5,3.4),(6,2.69),(10,2.69),(11,4.52),(12,4.52),(13,3.7),(16,3.8),(19,9.3),(20,9.3)],1)
 lathe(x,y,0,[(19,10.6),(21,10.6),(22,9.82)],2,N=8)
 lathe(x,y,0,[(21,9.69),(48,15.28)],3,N=8)
 for k in range(8):
  a=k*pi/4
  rod((x+9.7*cos(a),y+9.7*sin(a),21),(x+15.35*cos(a),y+15.35*sin(a),48),.82,1)
  lathe(x+16*cos(a),y+16*sin(a),0,[(47,1.17),(49,1.61),(52,.24)],1,N=8)
 lathe(x,y,0,[(47,16.3),(48,17.55),(49.4,17.55),(50,15.9)],1,N=8)
 lathe(x,y,0,[(49.4,16.4),(51,14.4),(58,6.4),(59,6.2)],0,N=8)
 for k in range(8):
  a=k*pi/4
  rod((x+16*cos(a),y+16*sin(a),49.5),(x+6*cos(a),y+6*sin(a),58),.55,1)
 lathe(x,y,0,[(58,6.61),(59.5,6.61),(60,4),(62,2),(64,2),(65,4.4),(66,4.4),(69,1.6),(72,2.13),(77,.16)],1)
def clamp(z,reach):
 lathe(0,-reach,0,[(z-3,5.7),(z-2,7),(z-1,7),(z,6.22),(z+1,7),(z+2,7),(z+3,5.7)],1)
 back=0 if z<300 else 3.5 if z<700 else 1.5
 box(0,back-1,z,14,2,9,2,.32)
 rod((0,back-1,z),(0,-reach,z),2.56,2)
 for x in (-5,5):lathe(x,back-2,z,[(-1,1.14),(.32,1.14)],1,'y',6)
def pipe():
 y=-36.5
 lathe(0,y,0,[(0,6),(4,6),(5,5),(354,5),(355,6),(362,6)],0)
 for z in [36,165,286]:clamp(z,36.5)
 tube([(0,y,359),(0,y,366),(1,y,370),(4,y,373),(8,y,374),(19,y,374),(23,y,375),(26,y,378),(27,y,382),(27,y,392)],5,0,16)
 lathe(27,y,0,[(388,6),(394,6),(399,12),(401,19),(405,19),(406,17),(447,17),(448,19),(451,19),(458,8),(461,6),(467,6)],0,N=24)
 for z,R in [(395,9),(404,18.95),(447,18.95),(458,9)]:
  lathe(27,y,0,[(z-1,R-.5),(z,R),(z+1,R)],1,N=24)
 for k in range(12):
  a=k*pi/6
  rod((27+17*cos(a),y+17*sin(a),405),(27+17*cos(a),y+17*sin(a),447),.68,1)
 tube([(27,y,462),(27,y,474),(26,y,478),(23,y,481),(19,y,482),(8,y,482),(4,y,483),(1,y,486),(0,y,490),(0,y,502)],5,0,16)
 lathe(0,y,0,[(497,6),(504,6),(505,5),(961,5),(966,7),(972,7)],0)
 for z in [520,646,791,927]:clamp(z,36.5)
 tube([(0,y,968),(0,y,975),(0,-39,980),(0,-44,984),(0,-55,990),(0,-59,994),(0,-59,1004)],5,0,16)
 lathe(0,-59,0,[(1000,6),(1005,6),(1012,13),(1015,13)],0)
 tube([(0,y,328),(31,y,328),(36,y,330),(39,y,334),(39,y,402)],2.3,0)
 for z in (339,373,393):lathe(39,y,0,[(z-1.6,3.2),(z+1.6,3.2)],1)
 rod((0,y,328),(0,-56,328),2.63,1)
 ring(0,-56,328,10,1.3,2)
 for a in range(4):rod((0,-56,328),(10*cos(a*pi/2),-56,328+10*sin(a*pi/2)),.94,1)
 lathe(0,-56,328,[(-2,2.7),(2,2.7)],1,'y',8)
for i,name in enumerate(['LampL','LampR','Copper']):
 verts=[];faces=[]
 if i<2:lamp(2*i-1)
 else:pipe()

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
 o.location=[(-.31,0,.24),(.31,0,.24),(-1.32,0,0)][i]
 print('bounds cm',name,[[round(fn(u.co[k] for u in d.vertices)*100,3) for k in range(3)] for fn in (min,max)])
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,0))
floor=b.context.object
ground=b.data.materials.new('Studio');ground.diffuse_color=(.125,.111,.089,1);floor.data.materials.append(ground)
s.world=b.data.worlds.new('Sky');s.world.color=(.43,.49,.59)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.65,-.67,-.1);sun.data.energy=3.6;sun.data.angle=.21;sun.data.color=(1,.86,.68)
b.ops.object.camera_add(location=(2.1,-4,1.48))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.75
cam.rotation_euler=(Vector((0,-.23,.56))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.resolution_x=960;s.render.resolution_y=680;s.render.resolution_percentage=100
s.render.filepath='//preview.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Facade.blend'))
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






for lamp_obj in objs[:2]:lamp_obj.hide_render=True
for label,ctr,scale,w,h in [('pipe',(-1.17,-.2,5.11),10.85,340,1250),('valve',(-1.16,-.2,4.1),2.21,600,840)]:
 cam.data.ortho_scale=scale
 cam.location=Vector(ctr)+Vector((1.7,-6,.62))
 cam.rotation_euler=(Vector(ctr)-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.resolution_x=w;s.render.resolution_y=h;s.render.filepath='//'+label+'.png'
 b.ops.render.render(write_still=True)



