nodes=m.node_tree.nodes;link=m.node_tree.links.new
def tex(s,y):
 a=nodes.new('ShaderNodeTexImage');a.location=(-1000,y);a.image=b.data.images.load(str(folder/'Maps'/(k+'_'+s+'.png')))
 if y:a.image.colorspace_settings.name='Non-Color'
 return a.outputs[0]
link(tex('BaseColor',0),p.inputs[0])
sep=nodes.new('ShaderNodeSeparateColor');sep.location=(-534,-330);link(tex('ORM',-325),sep.inputs[0]);link(sep.outputs[1],p.inputs['Roughness']);link(sep.outputs[2],p.inputs['Metallic'])
inv=nodes.new('ShaderNodeVectorMath');inv.operation='MULTIPLY_ADD';inv.inputs[1].default_value=(1,-1,1);inv.inputs[2].default_value=(0,1,0);inv.location=(-650,-660);link(tex('NormalDX',-647),inv.inputs[0])
normal=nodes.new('ShaderNodeNormalMap');normal.location=(-360,-650);link(inv.outputs[0],normal.inputs['Color']);link(normal.outputs[0],p.inputs['Normal'])
if k in ('Foot','Ashlar','Dress','Crown','Paving'):
 pos=nodes.new('ShaderNodeNewGeometry').outputs['Position']
 noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.48;noise.inputs['Detail'].default_value=5;link(pos,noise.inputs[0])
 tint=nodes.new('ShaderNodeMath');tint.operation='MULTIPLY_ADD';tint.inputs[1].default_value=1.55;tint.inputs[2].default_value=.22;link(noise.outputs[0],tint.inputs[0])
 blend=nodes.new('ShaderNodeVectorMath');blend.operation='SCALE';link(p.inputs[0].links[0].from_socket,blend.inputs[0]);link(tint.outputs[0],blend.inputs['Scale']);link(blend.outputs[0],p.inputs[0])
