import bpy as b, bmesh, random, math, os
from mathutils import Vector
from math import sin,cos
os.chdir(os.path.dirname(os.path.abspath(__file__)))
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.unit_settings.system='METRIC'
b.context.preferences.filepaths.save_version=0
random.seed(401)
r=random.uniform
m=b.data.materials.new('Fieldstone')
m.use_nodes=True
n=m.node_tree.nodes
link=m.node_tree.links.new
p=n.get('Principled BSDF')
p.inputs['Roughness'].default_value=.86
def node(t,x,y):
 a=n.new('ShaderNode'+t);a.location=(x,y);return a
v=node('VertexColor',-700,450);v.layer_name='Stone'
tex=node('TexCoord',-1200,0)
noise=node('TexNoise',-970,0)
noise.inputs['Scale'].default_value=38
noise.inputs['Detail'].default_value=7
noise.inputs['Roughness'].default_value=.72
link(tex.outputs['Object'],noise.inputs[0])
ramp=node('ValToRGB',-690,0)
for e,t,c in zip(ramp.color_ramp.elements,[.34,.66],[.22,1.65]):
 e.position=t;e.color=(c,c,c,1)
link(noise.outputs[0],ramp.inputs[0])
mix=node('MixRGB',-340,400);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
link(v.outputs[0],mix.inputs[1]);link(ramp.outputs[0],mix.inputs[2]);link(mix.outputs[0],p.inputs[0])
bump=node('Bump',-330,-160);bump.inputs['Distance'].default_value=.009
link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])

from mathutils import Matrix
objs=[]
pose=Matrix.Identity(4)
ports=[]
for i,(name,L,t) in enumerate([('Straight',147.8,0),('Turn',173.28418,-.1188),('Drop',295.6,0)]):
 name='SM_W04_P02_'+name
 def xy(x,y):
  if not t:return x,y
  R=L/(2*sin(t/2))
  return (R-y)*sin(t*x/L),R-(R-y)*cos(t*x/L)
 def pos(x,y,z):return Vector((*xy(x,y),z))*.01
 end=Matrix.Translation(pos(L,0,0))@Matrix.Rotation(t,4,'Z')
 print(name,'socket cm',tuple(round(q*100,5) for q in end.translation),'yaw',math.degrees(t))
 ports.append(end)
 verts=[];faces=[];colors=[]
 for curb in (False,True):
  count=[4,5,8][i] if curb else [5,6,10][i]
  cuts=[0]+[L*k/count+r(-2,2) for k in range(1,count)]+[L]
  for a,h in zip(cuts,cuts[1:]):
   bm=bmesh.new()
   tint=random.choice([(1,.84,.69),(.94,.91,.85),(1,.89,.76),(.91,.93,.97)])
   value=r(.155,.245) if curb else r(.105,.156)
   lift=r(-.24,.24)
   prev=None
   xs=[a+.16,a+1.4,a+4,(a+h)/2-2,(a+h)/2+1,h-4,h-1.4,h-.16]
   for k,x in enumerate(xs):
    bevel=.48 if k in (0,7) else 0
    chip=r(.65,1.65) if k==3 and random.random()<.54 else 0
    fade=max(0,1-min(x,L-x)/73.9) if i==2 else 1
    Z=.24+fade*(10.5+lift)+r(-.07,.07)-bevel
    if curb:
     y=18.15+r(-.1,.1)+bevel
     profile=[(y,-10),(y,Z-1.7-chip),(y+.45,Z-.61-chip*.7),(y+1.5+chip,Z-.08),(26,Z),(34-bevel,Z-.13),(35-bevel,Z-1.2),(35-bevel,-10)]
    else:
     profile=[(0,-10),(0,.12-bevel),(2,.03-bevel),(5,-.51-bevel),(10,-1.05-bevel),(14,-.94-bevel),(17.96,-.45-bevel),(17.96,-10)]
    ring=[bm.verts.new(pos(x,y,z)) for y,z in profile]
    if prev:
     for u in range(len(ring)):bm.faces.new([prev[u-1],prev[u],ring[u],ring[u-1]])
    else:bm.faces.new(ring)
    prev=ring
   bm.faces.new(prev)
   bmesh.ops.triangulate(bm,faces=list(bm.faces))
   bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
   assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0
   bm.verts.index_update();base=len(verts)
   for u in bm.verts:
    verts.append(tuple(u.co));l=value*r(.82,1.1)
    colors.append((*[l*tone for tone in tint],1))
   faces.extend(tuple(base+u.index for u in f.verts) for f in bm.faces)
   bm.free()
 d=b.data.meshes.new(name);d.from_pydata(verts,[],faces);d.update()
 o=b.data.objects.new(name,d);s.collection.objects.link(o);objs.append(o)
 d.materials.append(m)
 attr=d.color_attributes.new(name='Stone',type='BYTE_COLOR',domain='CORNER')
 for loop in d.loops:attr.data[loop.index].color=colors[loop.vertex_index]
 b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
 b.ops.object.shade_smooth_by_angle(angle=.49)
 b.ops.object.mode_set(mode='EDIT');b.ops.mesh.select_all(action='SELECT')
 b.ops.uv.smart_project(angle_limit=.95,island_margin=.003)
 b.ops.object.mode_set(mode='OBJECT')
 b.ops.export_scene.fbx(filepath=os.path.abspath(name+'.fbx'),use_selection=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Y',axis_up='Z',bake_anim=False,colors_type='SRGB')

 o.matrix_world=pose
 pose=pose@end
for i,o in enumerate(objs):
 for j,next_obj in enumerate(objs):
  inv=ports[i].inverted()
  exit_pts=[inv@u.co for u in o.data.vertices]
  entry_pts=[u.co for u in next_obj.data.vertices]
  gap=min(u.x for u in entry_pts)-max(u.x for u in exit_pts)
  assert .0031<gap<.0034
  print('seam mm',i,j,round(gap*1000,3))
 print('bounds cm',o.name,[[round(fn(u.co[k] for u in o.data.vertices)*100,3) for k in range(3)] for fn in (min,max)])
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.045))
floor=b.context.object
ground=b.data.materials.new('Studio');ground.diffuse_color=(.125,.111,.089,1);floor.data.materials.append(ground)
s.world=b.data.worlds.new('Sky');s.world.color=(.43,.49,.59)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.65,-.67,-.1);sun.data.energy=3.6;sun.data.angle=.21;sun.data.color=(1,.86,.68)
b.ops.object.camera_add(location=(5,-7,4.7))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=6.65
cam.rotation_euler=(Vector((3.09,.04,.04))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.resolution_x=1680;s.render.resolution_y=420;s.render.resolution_percentage=100
s.render.filepath='//preview.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('P02.blend'))
for obj in objs:
 b.ops.import_scene.fbx(filepath=os.path.abspath(obj.name+'.fbx'))
 copy=b.context.selected_objects[0];d=copy.data
 print(obj.name,tuple(round(x*100,2) for x in copy.dimensions),len(d.polygons),len(d.uv_layers),len(d.color_attributes),d.has_custom_normals,flush=True)
 assert len(d.polygons)==len(obj.data.polygons) and (copy.dimensions-obj.dimensions).length<.0001
 assert max((copy.matrix_world@u.co-v.co).length for u,v in zip(d.vertices,obj.data.vertices))<.0001
 b.data.objects.remove(copy,do_unlink=True)

b.ops.render.render(write_still=True)


