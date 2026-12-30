import bpy as b,json,math
from pathlib import Path
from mathutils import Vector
p=Path(__file__).parent
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
manifest=dict(profiles_m=dict(Paving=[6,.75],Gravel=[4.5,.5],Ruts=[3.2,.35],Path=[1.2,.2]),profile_format='default deck width, single shoulder width. No baked wheel tracks.',tile_m=2,materials='Paving Gravel Ruts Path Shoulder. BaseColor sRGB, NormalDX and ORM linear AO/Roughness/Metal. Wood procedural preview only.',units='m',socket='Rail X 0..2 Y +/-0.026 Z 0.52..0.62, pivot at foot of first post. Straight joint only. Post slot Y +/-0.03 Z 0.514..0.626.',parts={})
def wood(name,scale):
 m=b.data.materials.new(name);m.use_nodes=True;t=m.node_tree;link=t.links.new;bs=t.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.73
 a=t.nodes.new('ShaderNodeTexCoord');v=t.nodes.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=scale;link(a.outputs['Object'],v.inputs[0])
 n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=13;n.inputs['Detail'].default_value=6;link(v.outputs[0],n.inputs[0])
 r=t.nodes.new('ShaderNodeValToRGB');link(n.outputs[0],r.inputs[0]);r.color_ramp.elements[0].position=.29;r.color_ramp.elements[0].color=(.029,.017,.008,1);r.color_ramp.elements[1].position=.71;r.color_ramp.elements[1].color=(.29,.19,.107,1);link(r.outputs[0],bs.inputs[0])
 return m
oak=wood('Upright',(6,6,.47));beam=wood('Beam',(.42,6,6))
def box(x,X,y,Y,z,Z,top=1):
 b.ops.mesh.primitive_cube_add(size=1);o=b.context.object
 for v in o.data.vertices:
  i,j,h=v.co;v.co=((x+X)/2+i*(X-x)*(top if h>0 else 1),(y+Y)/2+j*(Y-y)*(top if h>0 else 1),z if h<0 else Z)
 mod=o.modifiers.new('Edges','BEVEL');mod.width=.003;mod.segments=2;b.ops.object.modifier_apply(modifier=mod.name);return o
def save(name,parts,mat,loc):
 b.ops.object.select_all(action='DESELECT')
 for o in parts:o.select_set(True)
 b.context.view_layer.objects.active=parts[0];b.ops.object.join();o=b.context.object;o.name=name;o.data.materials.append(mat)
 b.ops.object.mode_set(mode='EDIT');b.ops.mesh.select_all(action='SELECT');b.ops.uv.cube_project(cube_size=1);b.ops.object.mode_set(mode='OBJECT')
 manifest['parts'][name]=dict(size=list(o.dimensions),pivot=[0,0,0],tris=len(o.data.loop_triangles))
 b.ops.export_scene.fbx(filepath=str(p/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',apply_scale_options='FBX_SCALE_UNITS',bake_anim=False)
 o.location=loc;return o
def post(k):
 return save('Post'+k,[box(-.06,.06,-.06,.06,0,.514),box(-.06,.06,-.06,-.03,.514,.626),box(-.06,.06,.03,.06,.514,.626),box(-.06,.06,-.06,.06,.626,.708),box(-.06,.06,-.06,.06,.708,.75,.22 if k=='A' else .94)],oak,(-1 if k=='A' else 1,.78,0))
A=post('A');B=post('B');rail=save('Rail',[box(0,2,-.026,.026,.52,.62)],beam,(-1,.78,0))
for i,k in enumerate(['Paving','Gravel','Ruts','Path','Shoulder']):
 m=b.data.materials.new(k);m.use_nodes=True;t=m.node_tree;link=t.links.new;bs=t.nodes.get('Principled BSDF')
 def tex(s):
  n=t.nodes.new('ShaderNodeTexImage');n.image=b.data.images.load(str(p/(k+'_'+s+'.png')));n.image.filepath='//'+k+'_'+s+'.png'
  if s!='BaseColor':n.image.colorspace_settings.name='Non-Color'
  return n.outputs[0]
 link(tex('BaseColor'),bs.inputs[0]);split=t.nodes.new('ShaderNodeSeparateColor');link(tex('ORM'),split.inputs[0]);link(split.outputs[1],bs.inputs['Roughness'])
 inv=t.nodes.new('ShaderNodeVectorMath');inv.operation='MULTIPLY_ADD';inv.inputs[1].default_value=(1,-1,1);inv.inputs[2].default_value=(0,1,0);link(tex('NormalDX'),inv.inputs[0]);normal=t.nodes.new('ShaderNodeNormalMap');link(inv.outputs[0],normal.inputs[1]);link(normal.outputs[0],bs.inputs['Normal'])
 b.ops.mesh.primitive_plane_add(size=2,location=((i-2)*.665,0,0));o=b.context.object;o.name='Sample_'+k;o.scale.x=.33
 for uv in o.data.uv_layers.active.data:uv.uv.x*=.33
 o.data.materials.append(m)
sc.world=b.data.worlds.new('Cloud');sc.world.color=(.56,.63,.74)
b.ops.object.light_add(type='AREA',location=(-2,-1,3));b.context.object.data.energy=340;b.context.object.data.size=2
b.ops.object.camera_add();cam=b.context.object;cam.data.type='ORTHO';sc.camera=cam;sc.render.engine='CYCLES';sc.cycles.samples=4;sc.render.resolution_x=850;sc.render.resolution_y=540;sc.render.resolution_percentage=100
for name,pos,target,w in [('samples',(0,-3,4),(0,.08,.08),3.6),('joint',(-1.6,-.3,1),(-1,.78,.56),.86)]:
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=w
 sc.render.filepath='//'+name+'.png'
 if name=='samples':b.ops.wm.save_as_mainfile(filepath=str(p/'RoadSamples.blend'),compress=True)
 b.ops.render.render(write_still=True)
for k,e in manifest['parts'].items():
 b.ops.wm.read_factory_settings(use_empty=True);b.ops.wm.fbx_import(filepath=str(p/(k+'.fbx')))
 o,=b.context.selected_objects
 assert o.location.length<1e-5 and (o.dimensions-Vector(e['size'])).length<.0001 and o.data.uv_layers
 e['bounds']=[[fn(v.co[i] for v in o.data.vertices) for i in range(3)] for fn in (min,max)]
(p/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('PASS')
