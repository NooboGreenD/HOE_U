for name in ['Cab pane','Window bar']:
 b.data.objects.remove(b.data.objects[name],do_unlink=True)
for o in b.data.objects:
 if o.name.startswith(('Lever pivot','Reverse pedestal')) and o.location.y>0:o.location.y=.462
 if o.name.startswith('Link pivot'):o.name='Rear link pivot' if o.location.x>0 else 'Front link pivot'
group('Whistle and lantern eye')
x,y=-.604,-.035
for z,r,h,k in [(2.036,.076,.065,'edge'),(2.107,.023,.137,'copper'),(2.159,.056,.046,'brass'),(2.201,.017,.066,'dark'),(2.285,.053,.139,'brass'),(2.36,.059,.012,'rim'),(2.38,.014,.03,'brass')]:
 cyl('Whistle',(x,y,z),r,h,k)
ball('Whistle dome',(x,y,2.351),.048,'brass').scale.z=.51
bar('Pull arm',(x,y,2.121),(x+.153,y,2.139),.009,'edge')
ring('Pull eye',(x+.155,y,2.122),.019,.005,'brass')
box('Lantern bracket',(.985,-.777,2.526),(.048,.209,.04),'iron')
ring('Lantern eye',(.985,-.864,2.478),.041,.009,'brass')
for k,hues in {'iron':['252323','383539','46464a','585758'],'edge':['372e29','494342','545050','777371'],'brass':['4a3c2a','715d43','91764e','b89a6b'],'copper':['482e24','754430','a46544','bc8262'],'dark':['161416','242123','2c2c31','383738'],'rim':['3d3731','544d46','766f64','a6a198']}.items():
 t=mats[k].node_tree;new=t.nodes.new;link=t.links.new
 p=t.nodes.get('Principled BSDF')
 ramp=next(n for n in t.nodes if n.type=='VALTORGB')
 for e,h in zip(ramp.color_ramp.elements,hues):e.color=rgb(h)
 bmnode=next(n for n in t.nodes if n.type=='BUMP')
 bmnode.inputs['Distance'].default_value=.00085
 bmnode.inputs['Strength'].default_value=.245
 layers=sorted([n for n in t.nodes if n.type=='TEX_NOISE'],key=lambda n:n.inputs['Scale'].default_value)
 layers[0].inputs['Scale'].default_value=4.8
 layers[1].inputs['Scale'].default_value=280
 rough=new('ShaderNodeMapRange');rough.location=(-520,-470)
 for i,val in enumerate([.19,.76,.26,.61]):rough.inputs[i+1].default_value=val
 link(layers[1].outputs[0],rough.inputs[0]);link(rough.outputs[0],p.inputs['Roughness'])
 # Thin polished ridges, use local pointiness on curved and bevelled parts.
 geom=new('ShaderNodeNewGeometry');geom.location=(-890,730)
 wear=new('ShaderNodeMapRange');wear.location=(-637,730)
 for i,val in enumerate([.512,.62,0,.38]):wear.inputs[i+1].default_value=val
 link(geom.outputs['Pointiness'],wear.inputs[0])
 blend=new('ShaderNodeMixRGB');blend.location=(-245,543)
 blend.inputs[2].default_value=rgb('b89a70' if k in ('brass','copper') else '96928b')
 link(wear.outputs[0],blend.inputs[0]);link(ramp.outputs[0],blend.inputs[1]);link(blend.outputs[0],p.inputs['Base Color'])
group('98 Scale guide 178 cm - toggle for fit')
guide=col
def oval(c,d):
 o=ball('Fit',c,1,'guide');o.scale=d
def limb(a,d,r):
 bar('Fit',a,d,r,'guide');ball('Fit',a,r,'guide');ball('Fit',d,r,'guide')
oval((1.693,.112,1.411),(.12,.176,.108))
oval((1.64,.112,1.709),(.124,.201,.276))
limb((1.62,.112,1.892),(1.60,.112,2.016),.064)
oval((1.57,.112,2.115),(.105,.085,.124))
oval((1.479,.112,2.101),(.028,.028,.023))
for s in (-1,1):
 yy=.112+s*.125
 limb((1.688,yy,1.415),(1.278,yy,1.399),.082)
 limb((1.278,yy,1.399),(1.23,yy,.951),.055)
 box('Fit boot',(1.159,yy,.906),(.262,.113,.09),'guide',.026)
 shoulder=(1.63,.112+s*.185,1.887);elbow=(1.497,.112+s*.255,1.638)
 limb(shoulder,elbow,.054)
 limb(elbow,(1.293,-.216,1.718) if s<0 else (1.412,.462,1.694),.042)
guide.hide_render=True;guide.hide_viewport=True

