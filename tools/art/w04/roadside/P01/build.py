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
layouts=[
[[0,48,81,138,169,200],[0,26,69,106,151,200],[0,40,90,120,176,200]],
[[0,32,89,126,171,200],[0,53,75,113,159,200],[0,29,64,100,144,177,200]],
[[0,43,78,108,129],[0,28,65,88],[0,39,54]],[[0,26]]]
lichen=node('TexNoise',-970,-480)
lichen.inputs['Scale'].default_value=6
lichen.inputs['Detail'].default_value=6
lichen.inputs['Roughness'].default_value=.76
link(tex.outputs['Object'],lichen.inputs[0])
mask=node('ValToRGB',-680,-460)
for e,t in zip(mask.color_ramp.elements,[.595,.64]):e.position=t
link(lichen.outputs[0],mask.inputs[0])
patina=node('MixRGB',-120,620)
patina.inputs[2].default_value=(.235,.173,.042,1)
link(mask.outputs[0],patina.inputs[0]);link(mix.outputs[0],patina.inputs[1]);link(patina.outputs[0],p.inputs[0])
objs=[]
for i,rows in enumerate(layouts):
 verts=[];faces=[];colors=[]
 for j,row in enumerate(rows):
  for a,h in zip(row,row[1:]):
   z0=[0,19,35][j];z1=[20,36,r(47,58)][j]
   if i==3:z1=14
   if i==2 and h==row[-1]:z1-=6
   if i==2 and h==129:z1=10
   depth=r(37,47)-j*3 if i!=3 else 19
   shift=r(-3,3);skew=r(-.16,.16)
   tint=random.choice([(1,.91,.78),(.95,.94,.9),(1,.83,.66),(.91,.94,1)])
   val=r(.13,.31)
   bm=bmesh.new()
   power=r(2.4,5.3)
   for k in range(96):
    q=Vector([random.gauss(0,1) for _ in range(3)])
    q*=r(.89,1.13)/sum(abs(f)**power for f in q)**(1/power)
    bm.verts.new(q)
   for axis in range(3):
    low=min(u.co[axis] for u in bm.verts);high=max(u.co[axis] for u in bm.verts)
    for u in bm.verts:u.co[axis]=max(-1,min(1,((u.co[axis]-low)/(high-low)*2-1)*[1.04,1,1.12][axis]))
   for u in bm.verts:
    x,y,z=u.co
    X=(a+h)/2+x*((h-a)/2+.65)
    if a==0:X=max(0,X)
    if h==200:X=min(200,X)
    Y=shift+y*depth/2+skew*(X-(a+h)/2)
    Z=z0+(z+1)/2*(z1-z0)
    if i!=3:Z+=min(1,Z/17)*(2.2*sin(X*.094)+1.2*sin(X*.157)+Y*.055)*min(1,X/20,(200-X)/20)
    u.co=Vector((X,Y,Z))*.01
   if j==1:
    for edge in ([0] if a==0 else [200] if h==200 else []):
     for dy,dz in [(-7,25),(6,24),(4,31),(-5,32)]:
      bm.verts.new(Vector((edge,dy,dz))*.01)
   if i!=3:
    for u in bm.verts:u.co.z*=.94
   res=bmesh.ops.convex_hull(bm,input=list(bm.verts))
   bmesh.ops.delete(bm,geom=[u for u in bm.verts if not u.link_faces],context='VERTS')
   bmesh.ops.triangulate(bm,faces=list(bm.faces))
   bm.verts.index_update();base=len(verts)
   for u in bm.verts:
    verts.append(tuple(u.co))
    l=val*r(.68,1.24)
    colors.append((*[l*t for t in tint],1))
   faces.extend(tuple(base+u.index for u in f.verts) for f in bm.faces)
   bm.free()
 name='SM_W04_P01_'+['A','B','End','Loose'][i]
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
 o.location=[(0,0,0),(2,0,0),(4,0,0),(4.92,-.34,0)][i]
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002))
floor=b.context.object
ground=b.data.materials.new('Studio');ground.diffuse_color=(.125,.111,.089,1);floor.data.materials.append(ground)
s.world=b.data.worlds.new('Sky');s.world.color=(.43,.49,.59)
b.ops.object.light_add(type='SUN',location=(1,-2,4))
sun=b.context.object;sun.rotation_euler=(.65,-.67,-.1);sun.data.energy=3.6;sun.data.angle=.21;sun.data.color=(1,.86,.68)
b.ops.object.camera_add(location=(5.4,-7,2.85))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=5.56
cam.rotation_euler=(Vector((2.64,0,.24))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.resolution_x=1440;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.filepath='//preview.png'
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('P01.blend'))
for obj in objs:
 b.ops.import_scene.fbx(filepath=os.path.abspath(obj.name+'.fbx'))
 copy=b.context.selected_objects[0];d=copy.data
 print(obj.name,tuple(round(x*100,2) for x in copy.dimensions),len(d.polygons),len(d.uv_layers),len(d.color_attributes),d.has_custom_normals,flush=True)
 assert len(d.polygons)==len(obj.data.polygons) and (copy.dimensions-obj.dimensions).length<.0001
 assert max((copy.matrix_world@u.co-v.co).length for u,v in zip(d.vertices,obj.data.vertices))<.0001
 b.data.objects.remove(copy,do_unlink=True)
exec(open('check.py').read())
b.ops.render.render(write_still=True)


