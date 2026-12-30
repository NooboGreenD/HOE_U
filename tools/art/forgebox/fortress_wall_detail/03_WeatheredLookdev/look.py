from pathlib import Path
import bpy as b,hashlib,sys,json
from mathutils import Vector
root=Path(__file__).parent
src=root.parent/'02_Detail'
b.ops.wm.open_mainfile(filepath=str(src/'Wall610.blend'));sc=b.context.scene;b.context.preferences.filepaths.save_version=0
def geometry():
 import numpy as np
 h=hashlib.sha256()
 for obj in sorted(b.data.collections['Local modules'].objects,key=lambda x:x.name):
  m=obj.data
  for a,k,t,d in [(m.vertices,'co','f',3),(m.loops,'vertex_index','i',1),(m.uv_layers[0].data,'uv','f',2)]:
   v=np.empty(len(a)*d,t);a.foreach_get(k,v);h.update(v.tobytes())
  h.update(str(tuple(obj.matrix_world)).encode())
 return h.hexdigest()
before=geometry()
for m in b.data.materials:
 if not m.use_nodes:continue
 for node in m.node_tree.nodes:
  if node.type=='TEX_IMAGE':
   p=root/'Maps'/(node.image.name.split('.png')[0]+'.png');assert p.is_file(),p
   cs=node.image.colorspace_settings.name
   node.image=b.data.images.load(str(p),check_existing=False);node.image.colorspace_settings.name=cs;node.image.pack()
 if m.name not in ['Ashlar','Dress','Foot','Crown','Paving']:continue
 nt=m.node_tree;L=nt.links.new;N=lambda t:nt.nodes.new('ShaderNode'+t)
 p=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED')
 pos=N('NewGeometry').outputs['Position']
 def mathnode(op,x,y):
  o=N('Math');o.operation=op;L(x,o.inputs[0])
  if isinstance(y,(float,int)):o.inputs[1].default_value=y
  else:L(y,o.inputs[1])
  return o.outputs[0]
 vec=N('VectorMath');vec.operation='MULTIPLY';vec.inputs[1].default_value=(2.65,2.65,.37);L(pos,vec.inputs[0])
 tex=N('TexNoise');tex.inputs['Scale'].default_value=1.38;tex.inputs['Detail'].default_value=6;tex.inputs['Roughness'].default_value=.683;L(vec.outputs[0],tex.inputs[0])
 ramp=N('MapRange');L(tex.outputs[0],ramp.inputs[0]);ramp.inputs[1].default_value=.49;ramp.inputs[2].default_value=.697
 wet=ramp.outputs[0]
 shade=N('MixRGB');L(wet,shade.inputs[0]);shade.inputs[1].default_value=(1,1,1,1);shade.inputs[2].default_value=(.51,.546,.487,1)
 mul=N('VectorMath');mul.operation='MULTIPLY';L(p.inputs[0].links[0].from_socket,mul.inputs[0]);L(shade.outputs[0],mul.inputs[1]);L(mul.outputs[0],p.inputs[0])
 rr=p.inputs['Roughness'];L(mathnode('SUBTRACT',rr.links[0].from_socket,mathnode('MULTIPLY',wet,.205)),rr)
for im in list(b.data.images):
 if im.users==0:b.data.images.remove(im)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.432
for o in b.data.objects:
 if o.type=='LIGHT' and o.data.type=='SUN':
  o.location=(-14,-6,9);o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler();o.data.energy=4.8;o.data.angle=.115;o.data.color=(1,.784,.57)
cam=b.data.cameras.new('Crest');cam.lens=40
o=b.data.objects.new('Crest',cam);sc.collection.objects.link(o);o.location=(-12.3,-7.3,26.8);o.rotation_euler=(Vector((.5,-2.61,23.72))-o.location).to_track_quat('-Z','Y').to_euler()
sc.camera=o;sc.render.filepath='//Crest.png'
assert before==geometry();print('unchanged vertices indices UV0 and transforms',before,flush=True)
b.ops.wm.save_as_mainfile(filepath=str(root/'Wall610_Weathered.blend'))
sc.cycles.samples=4
for n,w,h in [('frieze',1112,756),('Crest',1272,716),('three',1030,864),('walk',1070,642)]:
 sc.camera=b.data.objects[n];sc.render.resolution_x=w;sc.render.resolution_y=h
 sc.render.filepath=str(root/(n+'.png'));b.ops.render.render(write_still=True)

