import bpy as b,json,sys
from pathlib import Path
from mathutils import Vector
root=Path(__file__).parent
parts=json.loads((root/'parts.json').read_text())
b.ops.wm.open_mainfile(filepath=str(root.parent/'vein_locomotive/07/VeinLocomotive_07_rigid.blend'))
sc=b.context.scene;sc.frame_set(1)
b.data.libraries.write(str(root/'Vein/Vein_Living.blend'),{b.data.materials['Vein_Living']},fake_user=True)
for o in sc.objects:
 if o.type=='MESH' and o.name!='Vein_WPO' and not any(c.name.startswith(('98 ','99 ')) for c in o.users_collection):o.hide_render=True
white=[1.,1.,1.]
def cfg(family,n,t=white,bias=0.,met=1.):return dict(family=family,UV0_scale=n,tint_linear=t,roughness_add=bias,metallic_multiplier=met)
slots=dict(iron=cfg('Forge',1.45),dark=cfg('Forge',1.6,[.37,.35,.36],.068),edge=cfg('Forge',2,[1.45,1.42,1.32],-.044),Casting=cfg('Forge',2,[.87,.88,.89],-.021),rim=cfg('Burnish',2.45,[.62,.55,.49],.115),Track=cfg('Burnish',2.4),Journal=cfg('Burnish',3.3,[.62,.61,.58],-.03),Oil=cfg('Burnish',3.5,[.135,.089,.055],-.08,.49),brass=cfg('Brass',2.2),copper=cfg('Copper',1.85),wood=cfg('Oak',1.5),seat=cfg('Hide',3.5))
slots['face']=dict(color_linear=[.828,.708,.453],roughness=.49,metallic=0)
slots['glass']=dict(model='Thin Translucent',tint_linear=[.051,.239,.316],opacity=.19,roughness=.124,metallic=0,ior=1.5)
slots['Vein_Living']=dict(source='Vein/Vein_Living.blend',vertex_color='VeinFlex',channels=['bend','phase','emission'],base_ramp_linear=[[0,.003,.009,.012],[.36,.009,.095,.086],[1,.08,.56,.47]],emissive_linear=[.025,.83,1],intensity='B^2.65 * (0.22 + 4.5 * EngineLoad)',EngineLoad=.42)
families={f:{n:'Maps/'+f+'_'+n+'.png' for n in ('BaseColor','NormalDX','ORM')}for f in ['Forge','Burnish','Brass','Copper','Oak','Hide']}
for part,info in parts.items():
 info['per_slot']=[dict(index=i,slot=k,UV0_scale=round(slots[k]['UV0_scale']/info['uv_per_m'],6) if 'UV0_scale' in slots[k] else None) for i,k in enumerate(info['slots'])]
(root/'mapping.json').write_text(json.dumps(dict(parts=parts,families=families,slots=slots),indent=2))
def material(k,d):
 m=b.data.materials.new('Transfer_'+k);m.use_nodes=True;nodes=m.node_tree.nodes;L=m.node_tree.links.new;p=nodes.get('Principled BSDF');N=lambda t:nodes.new('ShaderNode'+t)
 if k=='glass':
  p.inputs[0].default_value=(*d['tint_linear'],1);p.inputs['Roughness'].default_value=d['roughness']
  mix=N('MixShader');mix.inputs[0].default_value=d['opacity'];L(N('BsdfTransparent').outputs[0],mix.inputs[1]);L(p.outputs[0],mix.inputs[2]);L(mix.outputs[0],nodes.get('Material Output').inputs[0])
 elif k=='face':p.inputs[0].default_value=(*d['color_linear'],1)
 else:
  T=N('VectorMath');T.operation='SCALE';T.inputs['Scale'].default_value=d['UV0_scale'];L(N('TexCoord').outputs['UV'],T.inputs[0])
  def tex(s):
   a=N('TexImage');a.image=b.data.images.load(str(root/families[d['family']][s]),check_existing=True)
   if s!='BaseColor':a.image.colorspace_settings.name='Non-Color'
   L(T.outputs[0],a.inputs[0]);return a.outputs[0]
  mul=N('VectorMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=d['tint_linear'];L(tex('BaseColor'),mul.inputs[0]);L(mul.outputs[0],p.inputs[0])
  sep=N('SeparateColor');L(tex('ORM'),sep.inputs[0])
  for i,key,operation,value in [(1,'Roughness','ADD',d['roughness_add']),(2,'Metallic','MULTIPLY',d['metallic_multiplier'])]:
   op=N('Math');op.operation=operation;op.inputs[1].default_value=value;op.use_clamp=True;L(sep.outputs[i],op.inputs[0]);L(op.outputs[0],p.inputs[key])
  inv=N('VectorMath');inv.operation='MULTIPLY_ADD';inv.inputs[1].default_value=(1,-1,1);inv.inputs[2].default_value=(0,1,0);L(tex('NormalDX'),inv.inputs[0]);nm=N('NormalMap');L(inv.outputs[0],nm.inputs['Color']);L(nm.outputs[0],p.inputs['Normal'])
 return m
for part,info in parts.items():
 if part=='Vein':continue
 prev=set(sc.objects)
 b.ops.wm.fbx_import(filepath=str((root/info['path']).resolve()))
 o=next(o for o in sc.objects if o not in prev and o.type=='MESH')
 o.location=info['pivot_blender_m']
 for slot in info['per_slot']:
  k=slot['slot'];o.data.materials[slot['index']]=material(k,dict(slots[k],UV0_scale=slot['UV0_scale']))
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.render.resolution_x=1050;sc.render.resolution_y=674;sc.render.resolution_percentage=100
wheel=b.data.objects.new('wheel_detail',b.data.cameras.new('wheel_detail'));sc.collection.objects.link(wheel)
wheel.data.lens=64;wheel.location=(-2.28,-4.32,1.36);wheel.rotation_euler=(Vector((-.816,-.54,.56))-wheel.location).to_track_quat('-Z','Y').to_euler()
for cam,name in [(b.data.objects['three'],'three'),(wheel,'wheel')]:
 sc.camera=cam;sc.render.filepath=str(root/(name+'.png'));b.ops.render.render(write_still=True)
