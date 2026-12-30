from pathlib import Path
pass07=True
def run(file):exec(compile(Path(__file__).with_name(file).read_text('utf8'),file,'exec'),globals())
run('studio07.py')
run('organic07.py')
camera07()
def rgb(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
def finish(k,base,hi,rough):
 m=b.data.materials[k];t=m.node_tree;t.nodes.clear()
 def node(kind,x,y):
  o=t.nodes.new('ShaderNode'+kind);o.location=(x,y);return o
 def wire(a,z):
  if isinstance(a,(int,float,tuple)):z.default_value=a
  else:t.links.new(a,z)
 def op(what,x,y,a,d):
  n=node('Math',x,y);n.operation=what;wire(a,n.inputs[0]);wire(d,n.inputs[1]);return n.outputs[0]
 coord=node('TexCoord',-1830,0).outputs['Object']
 def noise(scale,y):
  n=node('TexNoise',-1570,y);wire(coord,n.inputs[0]);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=5;n.inputs['Roughness'].default_value=.69;return n.outputs[0]
 polished=k in ['Track','Journal','Oil']
 cloud=noise(6,700);grain=noise(65,300);fine=noise(520,-180)
 ao=node('AmbientOcclusion',-1530,-620);ao.inputs['Distance'].default_value=.054;ao.samples=4
 exposed=ao.outputs['AO']
 grime=op('SUBTRACT',-1290,-540,1,exposed)
 point=node('NewGeometry',-1530,1140).outputs['Pointiness']
 edge=op('SUBTRACT',-1270,1130,point,.505)
 edge=op('MULTIPLY',-1060,1130,edge,4);edge.node.use_clamp=True
 wear=op('MULTIPLY',-850,1110,edge,grain)
 mask=op('ADD',-900,600,op('MULTIPLY',-1250,720,cloud,.56),op('MULTIPLY',-1240,495,grain,.44))
 tone=op('SUBTRACT',-660,590,mask,op('MULTIPLY',-920,-475,grime,.27))
 ramp=node('ValToRGB',-398,707)
 es=ramp.color_ramp.elements;es[0].position=.24;es[0].color=rgb('302923' if not polished else '403e39');es[1].position=.712;es[1].color=rgb(hi)
 es.new(.49).color=rgb(base);wire(tone,ramp.inputs[0])
 mix=node('MixRGB',-86,720);wire(wear,mix.inputs[0]);wire(ramp.outputs[0],mix.inputs[1]);wire(rgb('d5b68f' if k in ('brass','copper') else 'bbb7ac'),mix.inputs[2])
 p=node('BsdfPrincipled',264,515);wire(mix.outputs[0],p.inputs['Base Color'])
 met=op('SUBTRACT',-380,258,.94,op('MULTIPLY',-705,222,grime,.58))
 wire(op('SUBTRACT',-99,278,met,op('MULTIPLY',-400,82,grain,.09)),p.inputs['Metallic'])
 rr=op('ADD',-687,-180,rough-.18,op('MULTIPLY',-971,-154,grain,.36))
 rr=op('ADD',-399,-155,rr,op('MULTIPLY',-643,-365,grime,.27))
 wire(op('SUBTRACT',-112,-131,rr,op('MULTIPLY',-390,-345,wear,.19)),p.inputs['Roughness'])
 bump=node('Bump',-95,-505);wire(fine,bump.inputs['Height']);bump.inputs['Strength'].default_value=.26;bump.inputs['Distance'].default_value=.00016 if polished else .00091
 wire(bump.outputs[0],p.inputs['Normal'])
 if polished:p.inputs['Coat Weight'].default_value=.47;p.inputs['Coat Roughness'].default_value=.095
 wire(p.outputs[0],node('OutputMaterial',650,510).inputs[0])
for k,base,hi,rough in [
 ('iron','484649','716d68',.48),('dark','28272a','484343',.53),('edge','575354','8a8174',.43),('rim','766e65','a3998c',.36),
 ('brass','886c47','b99a69',.41),('copper','a3684d','cf906e',.39),('Casting','434145','6f6b65',.42),('Track','a4a4a1','c4c0bb',.24),('Journal','797874','a7a29a',.21),('Oil','322b20','514231',.155)]:finish(k,base,hi,rough)
rigid='rigid' in b.data.filepath
b.ops.wm.save_as_mainfile(filepath=str(folder/('VeinLocomotive_07'+('_rigid' if rigid else '')+'.blend')))
if not rigid:shoot('07_',('reservoir','three','side','front','cab'))

