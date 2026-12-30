from math import sin,cos,pi
def row(y,z):return [(x,y,z,0) for x in [-4,0,4]]
def drum(x,y,z,r,h,k='Steel',n=24,up=True):
 i=len(vs);prism([(x+r*cos(j*2*pi/n),z+r*sin(j*2*pi/n)) for j in range(n)],y,h,k)
 if up:vs[i:]=[(u,y+w-z,z+v-y) for u,v,w in vs[i:]]
start()
# continuous cross sections for longitudinal deformation
ring=[(-.4,-1),(-.4,-.5),(-.4,1),(.4,1),(.4,-.5),(.4,-1)]
for j in range(17):
 vs.extend([(-2+j*.25,y,z) for y,z in ring])
 if j:
  for i in range(6):
   p=(j-1)*6+i;q=(j-1)*6+(i+1)%6
   fs.append([p,q,q+6,p+6]);ms.append('Wet' if i in (0,4,5) else 'Wall');axes.append((0,0,0))
for i in [0,96]:
 fs.append(list(range(i,i+6)));ms.append('Wall');axes.append((0,0,0))
save('Wall','SpanCenter',row(0,1.2))
for o in sc.collection.objects:o.modifiers.clear()
for name,k,z,n in [('Plinth','Moss',.1,6),('Coping','Stone',2.3,8)]:
 start()
 for i in range(n):box(-2+(i+.5)*4/n,0,0,4/n,1,.2,k)
 save(name,'SpanCenter',row(0,z))
start()
for i in range(8):
 for j in range(4):box(-1.75+i*.5,-.75+j*.5,0,.5,.5,.2,'Stone')
save('Walk','BackfillTop',row(1.5,2.3))
start()
for z,w,h,k in [(-1.25,1.1,.3,'Moss'),(-1.01,1.04,.18,'Moss'),(.04,.94,1.92,'Wall'),(1.09,1,.18,'Stone'),(1.25,1.1,.14,'Stone'),(1.36,.98,.08,'Stone')]:
 box(0,0,z,1.1,1.1,h,k)
save('Corner','EndOrCorner',[(-6.55,0,1.4,0),(6.55,0,1.4,0)])
start()
box(0,-.045,0,.52,.09,.455,'Stone')
box(0,-.107,0,.388,.034,.324,'Steel')
for s in [-1,1]:
 box(.161*s,-.247,-.053,.055,.246,.243,'Stone')
 for t in [-1,1]:drum(.155*s,-.134,.115*t,.019,.02,'Steel',6,False)
box(0,-.247,-.199,.377,.246,.049,'Stone')
for i in [-1,0,1]:box(i*.076,-.139,-.04,.018,.03,.254,'Steel')
box(0,-.139,.093,.267,.03,.026,'Steel')
save('Drain','FaceCenter',[(1.36,-.4,1.41,0),(-3.24,-.4,1.41,0)])
start()
box(0,0,.035,.614,.434,.07,'Steel')
for s in [-1,1]:
 drum(.129*s,0,.204,.085,.268)
 drum(.129*s,0,.091,.109,.042)
 drum(.129*s,0,.356,.121,.036)
 drum(.129*s,0,.385,.099,.022)
 for t in [-1,1]:
  drum(.253*s,.161*t,.083,.026,.026,'Steel',6)
  drum(.253*s,.161*t,.101,.015,.01,'Steel',10)
save('Bollard','CopingTop',[(x,-.178,2.4,0) for x in [-4.5,2.5]])
for n in ['Drain','Bollard','Walk']:manifest[n]['optional']=True
manifest['Bollard']['variant']='Quay'
def display(name,y,z,w,h,k):
 start();box(0,y,z,12,w,h,k)
 m=b.data.meshes.new(name);m.from_pydata(vs,[],fs);m.uv_layers.new();m.materials.append(mats[k])
 o=b.data.objects.new(name,m);studio.objects.link(o);return o
display('Bank',1.45,1.1,2.1,2.2,'Wall')
water=display('Water',-6.45,.345,12.1,.06,'Water')
p=mats['Water'].node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.215
nodes=mats['Water'].node_tree.nodes;L=mats['Water'].node_tree.links.new
geo=nodes.new('ShaderNodeNewGeometry');tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=4
bump=nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.026;bump.inputs['Strength'].default_value=.42
L(geo.outputs['Position'],tex.inputs['Vector']);L(tex.outputs[0],bump.inputs['Height']);L(bump.outputs[0],p.inputs['Normal'])
exec((folder.parent/'view.py').read_text(encoding='utf-8-sig'))



