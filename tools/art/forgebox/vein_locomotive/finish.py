group('Vein core')
mats['cyan'].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=1.05
for h in (1.39,1.69):
 cyl('Gauge bracket',(.752,-.768,h),.043,.121,'edge',Y)
pipe('Supply elbow',[(.752,-.806,1.14),(.752,-.806,1.076),(.752,-.682,1.076)],.024,'copper')
box('Tank shoe',(.154,-.666,1.063),(.436,.438,.098),'edge')
for x in (1.09,1.77):
 box('Step brace',(x,-.781,.814),(.045,.205,.048),'edge')
for o in list(b.data.objects):
 if o.name.startswith('Fastener') and not o.parent and abs(o.location.y+.878)<.0001 and o.location.z>.8:o.location.z=.814

rng=random.Random(408)
for j in range(9):
 pts=[]
 for i in range(13):
  a=j*.901+i*.39+sin(i+j)*.31
  r=.092+.043*sin(i*.91+j)+rng.uniform(-.026,.026)
  p=V((jar[0]+r*cos(a),jar[1]+r*sin(a),1.29+i*.088))
  pts.append(p)
  if i%2 and i<11:
   q=p+V((.057*cos(a),.057*sin(a),.094))
   tip=q+V((.047*cos(a+.8),.047*sin(a+.8),.061))
   bar('Fork',p,q,.009,'root');bar('Filament',q,tip,.003,'cyan' if i%3 else 'root')
   ball('Spark',tip,.007,'cyan')
 pipe('Heart',pts,.023,'root',soft=.055)
 pipe('Pulse',[v+V((0,-.022,0)) for v in pts],.003,'cyan',soft=.02)
ring('Waterline',(jar[0],jar[1],2.198),.278,.005,'rim',Z)
for i in range(58):
 a=rng.random()*tau
 ball('Bubble',(jar[0]+.224*cos(a),jar[1]+.224*sin(a),rng.uniform(1.39,2.19)),rng.uniform(.002,.009),'rim')
t=mats['glass'].node_tree
new=t.nodes.new;link=t.links.new
p=t.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.124
tr=new('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.74,.94,.96,1)
f=new('ShaderNodeFresnel');f.inputs[0].default_value=1.38
mix=new('ShaderNodeMixShader')
amount=new('ShaderNodeMath');amount.operation='MULTIPLY_ADD';amount.inputs[1].default_value=.79;amount.inputs[2].default_value=.1
link(f.outputs[0],amount.inputs[0]);link(amount.outputs[0],mix.inputs[0]);link(tr.outputs[0],mix.inputs[1]);link(p.outputs[0],mix.inputs[2]);link(mix.outputs[0],t.nodes.get('Material Output').inputs[0])
for k in ('iron','edge','rim','brass','copper','dark','wood','seat'):
 t=mats[k].node_tree;new=t.nodes.new;link=t.links.new
 p=t.nodes.get('Principled BSDF')
 coord=new('ShaderNodeTexCoord');coord.location=(-1060,0)
 def noise(scale,y):
  n=new('ShaderNodeTexNoise');n.location=(-815,y);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=6;n.inputs['Roughness'].default_value=.73
  link(coord.outputs['Object'],n.inputs[0]);return n.outputs[0]
 coarse=noise(8,345);fine=noise(116,-90)
 ramp=new('ShaderNodeValToRGB');ramp.location=(-495,365)
 colors=ramp.color_ramp.elements
 colors[0].position=.309;colors[0].color=rgb('372e29')
 colors[1].position=.664;colors[1].color=rgb({'iron':'69686a','edge':'91827b','dark':'4e4740','copper':'d48b67','brass':'c5a475','rim':'c1b09c'}.get(k,pal[k][0]))
 colors.new(.412).color=rgb('4d403b' if k not in ('brass','copper') else '42534a')
 colors.new(.499).color=rgb({'brass':'91704b','copper':'995538','iron':'46454a'}.get(k,pal[k][0]))
 link(coarse,ramp.inputs[0]);link(ramp.outputs[0],p.inputs['Base Color'])
 bump=new('ShaderNodeBump');bump.location=(-287,-160);bump.inputs['Strength'].default_value=.36;bump.inputs['Distance'].default_value=.003
 link(fine,bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal']);link(fine,p.inputs['Roughness'])
group('Boarding')
for o in list(b.data.objects):
 if not o.parent and o.location.y>.7 and (o.name.startswith(('Step lip','Step bracket','Grip','Foot step')) or abs(o.location.y-.878)<.0001):b.data.objects.remove(o,do_unlink=True)
for x in (1.09,1.77):
 bar('Stirrup',(x,-.74,.58),(x,-.874,.32),.025,'edge')
box('Tread',(1.43,-.879,.306),(.764,.213,.042),'edge')
for i in range(16):box('Grip',(1.085+i*.046,-.88,.33),(.011,.177,.009),'rim',.001)
for x in (.56,1.91):
 pipe('Roof rib',[(x,i*.086,2.77-.17*(i*.086)**2-.075) for i in range(-10,11)],.028,'edge',soft=.01)
for i in range(12):
 for a in (.65,2.49):
  ball('Shell stud',(-1.59+.066*i,.043+.473*cos(a),1.552+.473*sin(a)),.013,'edge')
drive=b.data.objects['Axle_0'];drive.rotation_euler.y=-pi/2
def follow(o,path,idx,expr):
 d=o.driver_add(path,idx).driver;v=d.variables.new();v.name='a';v.type='SINGLE_PROP';v.targets[0].id=drive;v.targets[0].data_path='rotation_euler[1]';d.expression=expr
follow(b.data.objects['Axle_1'],'rotation_euler',1,'a')
for s in (-1,1):
 o=b.data.objects['SideRod_'+str(s)]
 follow(o,'location',0,'-1.071-.174*sin(a)');follow(o,'location',2,'.479-.174*cos(a)')
for me in b.data.meshes:
 if not me.users or me.uv_layers:continue
 uv=me.uv_layers.new()
 for face in me.polygons:
  axis=max(range(3),key=lambda j:abs(face.normal[j]))
  for i in face.loop_indices:
   v=me.vertices[me.loops[i].vertex_index].co
   uv.data[i].uv=(v[(axis+1)%3],v[(axis+2)%3])
b.context.view_layer.update()

