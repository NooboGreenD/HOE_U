nodes=m.node_tree.nodes;link=m.node_tree.links.new
def tex(s,y):
 a=nodes.new('ShaderNodeTexImage');a.location=(-1000,y);a.image=b.data.images.load(str(folder/'Maps'/(k+'_'+s+'.png')))
 if y:a.image.colorspace_settings.name='Non-Color'
 if k in ('Wall','Wet'):
  geo=nodes.new('ShaderNodeNewGeometry');geo.location=(-1280,y);offset=nodes.new('ShaderNodeVectorMath');offset.operation='ADD';offset.inputs[1].default_value=(0,0,-.2);link(geo.outputs['Position'],offset.inputs[0]);link(offset.outputs[0],a.inputs[0]);a.projection='BOX'
 return a.outputs[0]
link(tex('BaseColor',0),p.inputs[0])
sep=nodes.new('ShaderNodeSeparateColor');sep.location=(-534,-330);link(tex('ORM',-325),sep.inputs[0]);link(sep.outputs[1],p.inputs['Roughness']);link(sep.outputs[2],p.inputs['Metallic'])
inv=nodes.new('ShaderNodeVectorMath');inv.operation='MULTIPLY_ADD';inv.inputs[1].default_value=(1,-1,1);inv.inputs[2].default_value=(0,1,0);inv.location=(-650,-660);link(tex('NormalDX',-647),inv.inputs[0])
normal=nodes.new('ShaderNodeNormalMap');normal.location=(-360,-650);link(inv.outputs[0],normal.inputs['Color']);link(normal.outputs[0],p.inputs['Normal'])


if k in ('Wall','Wet'):
 pos=nodes.new('ShaderNodeNewGeometry').outputs['Position']
 noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.84;link(pos,noise.inputs[0])
 col=p.inputs[0].links[0].from_socket
 if k=='Wet':
  dry=nodes.new('ShaderNodeTexImage');dry.image=b.data.images.load(str(folder/'Maps'/'Wall_BaseColor.png'),check_existing=True);dry.projection='BOX';link(col.node.inputs[0].links[0].from_socket,dry.inputs[0])
  sepZ=nodes.new('ShaderNodeSeparateXYZ');link(pos,sepZ.inputs[0])
  add=nodes.new('ShaderNodeMath');add.operation='MULTIPLY_ADD';link(noise.outputs[0],add.inputs[0]);add.inputs[1].default_value=.22;link(sepZ.outputs[2],add.inputs[2])
  fade=nodes.new('ShaderNodeMapRange');link(add.outputs[0],fade.inputs[0]);fade.inputs[1].default_value=.48;fade.inputs[2].default_value=.7
  blend=nodes.new('ShaderNodeMixRGB');link(fade.outputs[0],blend.inputs[0]);link(col,blend.inputs[1]);link(dry.outputs[0],blend.inputs[2]);col=blend.outputs[0]
 mul=nodes.new('ShaderNodeMath');mul.operation='MULTIPLY_ADD';link(noise.outputs[0],mul.inputs[0]);mul.inputs[1].default_value=1.38;mul.inputs[2].default_value=.31
 variation=nodes.new('ShaderNodeVectorMath');variation.operation='SCALE';link(col,variation.inputs[0]);link(mul.outputs[0],variation.inputs['Scale']);link(variation.outputs[0],p.inputs[0])

