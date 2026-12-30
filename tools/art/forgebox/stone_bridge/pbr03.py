palette_info={}
def shader(k,m):
 if k in ['Guide','Boot','Bed']:return
 family='Road' if k in ['Curb','Walk','Setts','BuffSetts','DarkSetts'] else 'Masonry'
 tint=color(palette[k]);gain=tuple(round(q/.555,6) for q in tint[:3])+(1,)
 palette_info[k]=dict(maps=family,linear_rgb_multiplier=gain[:3],texel_period_m=1)
 t=m.node_tree;t.nodes.clear()
 def node(tp,x,y):
  o=t.nodes.new('ShaderNode'+tp);o.location=(x,y);return o
 def put(a,d):
  if isinstance(a,(int,float,tuple)):d.default_value=a
  else:t.links.new(a,d)
 def mix(mode,mul,a,z,x,y):
  o=node('MixRGB',x,y);o.blend_type=mode
  for i,q in enumerate([mul,a,z]):put(q,o.inputs[i])
  return o.outputs[0]
 def mathop(mode,a,d,x,y):
  o=node('Math',x,y);o.operation=mode;put(a,o.inputs[0]);put(d,o.inputs[1]);return o.outputs[0]
 def sample(s,y):
  o=node('TexImage',-1540,y);o.image=b.data.images.load(str(folder/'Maps'/(family+'_'+s+'.png')),check_existing=True)
  if s!='BaseColor':o.image.colorspace_settings.name='Non-Color'
  return o.outputs[0]
 albedo=sample('BaseColor',614);orm=sample('ORM',295);norm=sample('NormalDX',-102)
 channels=node('SeparateColor',-1167,240);put(orm,channels.inputs[0])
 sep=node('SeparateColor',-1192,-203);put(norm,sep.inputs[0])
 combine=node('CombineColor',-751,-227)
 put(sep.outputs[0],combine.inputs[0]);put(mathop('SUBTRACT',1,sep.outputs[1],-973,-341),combine.inputs[1]);put(sep.outputs[2],combine.inputs[2])
 nm=node('NormalMap',-516,-272);put(combine.outputs[0],nm.inputs['Color']);put(.77,nm.inputs[0])
 geo=node('NewGeometry',-1538,1100);axis=node('SeparateXYZ',-1294,1092);put(geo.outputs['Position'],axis.inputs[0])
 height=mathop('ADD',axis.outputs[2],mathop('MULTIPLY',channels.outputs[1],1.68,-1083,826),-890,997)
 wet=node('MapRange',-654,866)
 for i,val in enumerate([height,-4.42,-3.04,.83,0.]):put(val,wet.inputs[i])
 rock=mix('MULTIPLY',1,albedo,gain,-1112,552)
 shaded=mix('MULTIPLY',1,rock,channels.outputs[0],-826,545)
 base=mix('MULTIPLY',wet.outputs[0],shaded,(.405,.456,.325,1),-351,589)
 p=node('BsdfPrincipled',0,404);put(base,p.inputs[0]);put(nm.outputs[0],p.inputs['Normal'])
 put(mathop('SUBTRACT',channels.outputs[1],mathop('MULTIPLY',wet.outputs[0],.292,-477,264),-235,269),p.inputs['Roughness'])
 put(p.outputs[0],node('OutputMaterial',348,450).inputs[0])
for k,m in mats.items():shader(k,m)
(folder/'materials.json').write_text(json.dumps(palette_info,indent=2))

