run('metals')
for k,c,h in [('teal','274b49','59746a'),('red','783727','a05c3e'),('linen','948156','c8af70')]:finish(k,c,h,.49)
for k,colors in [('oak',['322016','765032','b08a5f']),('wood',['201714','483125','79523b']),('seat',['261715','51271c','835643'])]:
 t=mats[k].node_tree;new=t.nodes.new;link=t.links.new;p=t.nodes['Principled BSDF']
 co=new('ShaderNodeTexCoord');co.location=(-1080,340)
 stretch=new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.location=(-865,340)
 stretch.inputs[1].default_value=(1,24,17) if k!='seat' else (7,7,7)
 link(co.outputs['Object'],stretch.inputs[0])
 tex=new('ShaderNodeTexNoise');tex.location=(-625,320);tex.inputs['Scale'].default_value=3.15;tex.inputs['Detail'].default_value=7
 link(stretch.outputs[0],tex.inputs[0]);ramp=new('ShaderNodeValToRGB');ramp.location=(-290,415)
 es=ramp.color_ramp.elements;es[0].position=.245;es[0].color=rgb(colors[0]);es.new(.501).color=rgb(colors[1]);es[-1].position=.737;es[-1].color=rgb(colors[2])
 link(tex.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs['Base Color'])
 bump=new('ShaderNodeBump');bump.location=(-245,0);bump.inputs['Distance'].default_value=.002;bump.inputs['Strength'].default_value=.4
 link(tex.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal']);link(tex.outputs[0],p.inputs['Roughness'])
def drop(*names):
 for o in list(sc.objects):
  if o.name.split('.')[0] in names:b.data.objects.remove(o,do_unlink=True)
def brace(a,d,w,h,k='edge'):
 v=V(d)-V(a)
 return box('Brace',(V(a)+V(d))*.5,(w,h,v.length),k,.003,rot=v.to_track_quat('Z','Y'))
def annulus(x,y,inner,outer,w,k):
 pts=[];ff=[]
 for i in range(48):
  a=i*tau/48
  for r,q in [(outer,-1),(outer,1),(inner,1),(inner,-1)]:pts.append((r*cos(a),q*w/2,r*sin(a)))
  for j in range(4):ff.append(tuple(4*(u%48)+v%4 for u,v in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]))
 mesh('Liner',(x,y,R),pts,ff,k,.003)
def studs(x,y,z,rad,n,axis=Y,size=.013,k='rim',par=None):
 for i in range(n):
  a=i*tau/n;u=rad*cos(a);v=rad*sin(a)
  bolt((x,y+u,z+v) if axis==X else ((x+u,y+v,z) if axis==Z else (x+u,y,z+v)),axis,size,k,par)
def valve(c,axis):
 ring('Wheel',c,.113,.012,'brass',axis)
 for j in range(5):
  a=j*tau/5
  bar('Arm',c,V(c)+V((0,.109*cos(a),.109*sin(a))if axis==X else (.109*cos(a),.109*sin(a),0)),.007,'edge')
 cyl('Boss',c,.027,.039,'brass',axis)
group('Suspension')
drop('Wheel disc','Axlebox')
for j,x in enumerate((-B,B)):
 par=b.data.objects['Axle_'+str(j)]
 par['roll_radius_m']=R
 for s in (-1,1):
  y=.205*s
  annulus(x,y,.065,.106,.144,'iron');annulus(x,y,.064,.089,.159,'Journal')
  box('Saddle',(x,y,.44),(.32,.147,.036),'edge')
  box('Tie plate',(x,y,.203),(.32,.147,.035),'edge')
  for h in [-1,1]:
   box('Guide',(x+.129*h,y,.396),(.046,.137,.397),'iron')
   for z in [.242,.388,.533]:bolt((x+.129*h,s*.28,z),Y,.014,'rim')
  for h in range(3):
   pipe('Leaf',[(x+q*.079,y,.467+.023*h+.071*(q/4)**2) for q in range(-4,5)],.014,'edge')
  ring('Face lip',(x,.491*s,R),.416,.009,'rim',Y,par)
  ring('Seal',(x,.559*s,R),.079,.007,'Oil',Y,par)
  cyl('Oiler',(x,.565*s,R),.057,.027,'brass',Y,par=par,N=8)
  for i in range(8):
   a=tau*i/8
   box('Fin',(x+.265*cos(a),.492*s,R+.265*sin(a)),(.284,.025,.023),'Casting',.005,par,Quaternion(Y,-a))
  studs(x,.512*s,R,.354,8,Y,.011,'Journal',par)
  box('Fishplate',(x,.665*s,.801),(.323,.028,.182),'edge')
  for h in (-.11,.11):
   for z in (.751,.852):bolt((x+h,.685*s,z),Y,.015,'rim')
for s in [-1,1]:
 box('Capping',(0,s*.723,.902),(2*L-.264,.074,.051),'edge')
 box('Foot rail',(0,s*.615,.707),(2*L-.264,.119,.039),'edge')
 for j in range(19):bolt(((j-9)*(L-.139)/9,.663*s,.808),Y,.012,'rim')
 for y in [-.637,-.42,-.22,.22,.42,.637]:
  for z in [.751,.877]:bolt((s*(L+.009),y,z),X,.017,'rim')
 for x in [-L+.14,L-.14]:
  for y in (-.681,-.43,.43,.681):bolt((x,y,1.003),Z,.012,'edge')
group('Fittings')
if kind=='Ore':
 drop('Sloping cheek','End sheet')
 for s in [-1,1]:
  for end in (False,True):
   pts=[]
   for h in (-.026,.026):
    for z,a,d in [(1.084,1.032,.472),(2.047,1.248,.774)]:
     for e in (-1,1):pts.append(((a+h)*s,d*e,z) if end else (a*e,(d+h)*s,z))
   mesh('Tapered sheet',O,pts,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],'iron',.007)
  for x in (-1.005,-.38,.38,1.005):
   for j in range(7):
    z=1.169+.135*j;bolt((x,s*(.709+.314*(z-1.564)),z),(0,s,-.314),.015,'rim')
  for e in [-1,1]:
   brace((e*1.034,s*.478,1.089),(e*1.25,s*.774,2.038),.083,.081)
   brace((s*1.056,e*.307,1.103),(s*1.278,e*.307,2.038),.088,.065)
   for j in range(7):bolt((s*(1.106+.03*j),e*.307,1.171+.134*j),X,.014,'rim')
  for x in (-.84,.84):
   box('Shoe',(x,s*.516,1.041),(.172,.228,.088),'edge')
   brace((x,s*.638,1.015),(x,s*.596,1.338),.079,.074)
  box('Wear strip',(0,s*.523,1.129),(2.091,.054,.071),'edge')
  for i in range(-8,9):bolt((i*.144,s*.824,2.048),Y,.011,'rim')
  pipe('Lift eye',[(s*1.215,-.112,1.72),(s*1.33,-.112,1.72),(s*1.33,.112,1.72),(s*1.215,.112,1.72)],.019,'rim')
elif kind=='Water':
 for s in [-1,1]:
  for x in [-.65,.65]:
   brace((x,s*.561,1.026),(x,s*.617,1.447),.109,.073)
   box('Foot',(x,s*.569,1.041),(.237,.276,.074),'edge')
   for h in (-.081,.081):bolt((x+h,s*.655,1.09),Z,.017,'brass')
  ring('Gasket',(s*1.301,0,1.698),.502,.022,'copper',X)
  studs(s*1.308,0,1.698,.446,26,X,.016)
 for x in (-1.171,-.65,.65,1.171):
  for j in range(28):
   a=tau*j/28;bolt((x,.675*cos(a),1.698+.675*sin(a)),(0,cos(a),sin(a)),.012,'rim')
 studs(0,0,2.501,.211,12,Z,.015,'rim')
 pipe('Hatch handle',[(-.121,0,2.489),(-.121,0,2.57),(.121,0,2.57),(.121,0,2.489)],.015,'brass')
 pipe('Outlet',[(-1.26,0,1.429),(-1.434,0,1.429),(-1.434,-.526,1.429),(-1.434,-.526,1.179)],.049)
 for y in (-.094,-.398):cyl('Union',(-1.434,y,1.429),.081,.068,'brass',Y,N=8)
 cyl('Drain',(-1.434,-.526,1.184),.073,.04,'edge')
 cyl('Stem',(-1.502,-.25,1.429),.018,.179,'brass',X)
 valve((-1.598,-.25,1.429),X)
 for y in [-.175,.175]:
  pipe('Ladder',[(1.31,y,1.041),(1.452,y,1.041),(1.452,y,2.399),(1.168,y,2.399),(1.168,y,2.321)],.021,'edge')
 for i in range(5):bar('Rung',(1.452,-.175,1.184+.243*i),(1.452,.175,1.184+.243*i),.017,'rim')
elif kind=='Timber':
 grain=mats['oak'].copy();grain.name='Upright oak'
 next(n for n in grain.node_tree.nodes if n.type=='VECT_MATH').inputs[1].default_value=(21,18,1)
 for o in sc.objects:
  if o.name.startswith('Stake'):o.data.materials[0]=grain
 for x in (-1.86,-.71,.71,1.86):
  for s in [-1,1]:
   box('Shoe',(x,s*.692,.958),(.165,.173,.154),'iron')
   for z in [1.223,2.033]:box('Ferrule',(x,s*.774,z),(.136,.102,.069),'edge')
   box('End cap',(x,s*.774,2.089),(.127,.099,.022),'rim')
   for z in [.928,1.061,1.218,2.031]:bolt((x,s*(.845 if z<1.2 else .831),z),Y,.017,'brass')
   for u in (-1,1):
    ring('Tie eye',(x+.166*u,s*.761,.926),.054,.011,'rim')
    bar('Anchor',(x+.166*u,s*.637,.966),(x+.166*u,s*.765,.966),.017,'edge')
   for y in [-.544,.544]:bolt((x,y,1.12),Z,.016,'rim')
else:run('coach')
for me in b.data.meshes:
 if not me.users or me.uv_layers:continue
 uv=me.uv_layers.new()
 for f in me.polygons:
  axis=max(range(3),key=lambda j:abs(f.normal[j]))
  for i in f.loop_indices:
   v=me.vertices[me.loops[i].vertex_index].co;uv.data[i].uv=(v[(axis+1)%3],v[(axis+2)%3])
b.context.view_layer.update()

