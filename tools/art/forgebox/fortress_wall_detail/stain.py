if fine:
 m=b.data.materials.new('Runoff');m.use_nodes=True;nt=m.node_tree;p=nt.nodes.get('Principled BSDF');p.inputs[0].default_value=(.028,.018,.009,1);p.inputs['Roughness'].default_value=.57
 tex=nt.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(folder/'Maps'/'Runoff_Opacity.png'));tex.image.colorspace_settings.name='Non-Color';nt.links.new(tex.outputs[0],p.inputs['Alpha'])
 for x in [-10.2,-1.51,7.44]:
  me=b.data.meshes.new('Stain');me.from_pydata([(-.52,0,-2.62),(.52,0,-2.62),(.52,0,0),(-.52,0,0)],[],[(0,1,2,3)])
  uv=me.uv_layers.new()
  for i,t in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=t
  me.materials.append(m);o=b.data.objects.new('Optional decal',me);demo.objects.link(o);o.location=(x,-3.624,21.22)
