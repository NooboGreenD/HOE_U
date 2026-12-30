for k,m in mats.items():
 if k in ['Guide','Boot']:continue
 t=m.node_tree;link=t.links.new;p=t.nodes['Principled BSDF']
 def node(n,x,y):
  o=t.nodes.new('ShaderNode'+n);o.location=(x,y);return o
 def wire(a,z):
  if isinstance(a,(float,int,tuple)):z.default_value=a
  else:link(a,z)
 def op(n,a,d,x,y):
  o=node('Math',x,y);o.operation=n;wire(a,o.inputs[0]);wire(d,o.inputs[1]);return o.outputs[0]
 pos=node('NewGeometry',-1800,680).outputs['Position']
 split=node('SeparateXYZ',-1570,900);link(pos,split.inputs[0])
 def noise(scale,y):
  o=node('TexNoise',-1540,y);o.inputs['Scale'].default_value=scale;o.inputs['Detail'].default_value=5;o.inputs['Roughness'].default_value=.71;link(pos,o.inputs[0]);return o.outputs[0]
 stain=noise(1.38,605);pores=noise(37,267);grit=noise(211,-140)
 low=op('ADD',split.outputs[2],op('MULTIPLY',stain,1.08,-1290,854),-1080,854)
 wet=node('MapRange',-868,875);wire(low,wet.inputs[0])
 for i,v in enumerate([-5.36,-3.69,.86,0.]):wet.inputs[i+1].default_value=v
 grain=op('ADD',op('MULTIPLY',pores,.53,-1270,340),op('MULTIPLY',stain,.47,-1260,547),-1030,421)
 base=color(palette[k]);cr=node('ValToRGB',-761,521)
 for e,f,v in zip(cr.color_ramp.elements,[.28,.736],[.37,1.62]):
  e.position=f;e.color=tuple(c*v for c in base[:3])+(1,)
 wire(grain,cr.inputs[0])
 mix=node('MixRGB',-353,612);mix.blend_type='MULTIPLY'
 wire(wet.outputs[0],mix.inputs[0]);wire(cr.outputs[0],mix.inputs[1]);wire((.38,.421,.289,1),mix.inputs[2])
 wire(mix.outputs[0],p.inputs['Base Color'])
 rr=op('SUBTRACT',op('ADD',.54,op('MULTIPLY',pores,.49,-953,90),-737,103),op('MULTIPLY',wet.outputs[0],.292,-655,302),-372,185)
 wire(rr,p.inputs['Roughness'])
 prev=None
 for i,(signal,h) in enumerate([(pores,.0065),(grit,.0014)]):
  bump=node('Bump',-682+i*315,-211)
  bump.inputs['Strength'].default_value=.37;bump.inputs['Distance'].default_value=h
  wire(signal,bump.inputs['Height'])
  if prev:wire(prev,bump.inputs['Normal'])
  prev=bump.outputs[0]
 wire(prev,p.inputs['Normal'])

