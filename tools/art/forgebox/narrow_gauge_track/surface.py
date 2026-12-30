for k,colors in [('wood',['1e1814','554033','91715a'])]:
 t=mats[k].node_tree;new=t.nodes.new;link=t.links.new;p=t.nodes['Principled BSDF']
 co=new('ShaderNodeTexCoord');co.location=(-1080,340)
 stretch=new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.location=(-865,340)
 stretch.inputs[1].default_value=(18,1,16) if k!='seat' else (7,7,7)
 link(co.outputs['Object'],stretch.inputs[0])
 tex=new('ShaderNodeTexNoise');tex.location=(-625,320);tex.inputs['Scale'].default_value=3.15;tex.inputs['Detail'].default_value=7
 link(stretch.outputs[0],tex.inputs[0]);ramp=new('ShaderNodeValToRGB');ramp.location=(-290,415)
 es=ramp.color_ramp.elements;es[0].position=.245;es[0].color=rgb(colors[0]);es.new(.501).color=rgb(colors[1]);es[-1].position=.737;es[-1].color=rgb(colors[2])
 link(tex.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs['Base Color'])
 bump=new('ShaderNodeBump');bump.location=(-245,0);bump.inputs['Distance'].default_value=.002;bump.inputs['Strength'].default_value=.4
 link(tex.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal']);link(tex.outputs[0],p.inputs['Roughness'])
