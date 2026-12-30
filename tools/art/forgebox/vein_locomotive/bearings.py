group('10 Fixed axle boxes')
def steel(k,color,lo,hi):
 m=mats[k]=b.data.materials.new(k);m.use_nodes=True;m.diffuse_color=rgb(color)
 t=m.node_tree;p=t.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=rgb(color);p.inputs['Metallic'].default_value=.91
 n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=185;n.location=(-710,100)
 co=t.nodes.new('ShaderNodeTexCoord');co.location=(-957,100);t.links.new(co.outputs['Object'],n.inputs[0])
 f=t.nodes.new('ShaderNodeMapRange');f.location=(-443,100);f.inputs[3].default_value=lo;f.inputs[4].default_value=hi
 t.links.new(n.outputs[0],f.inputs[0]);t.links.new(f.outputs[0],p.inputs['Roughness'])
 p.inputs['Coat Weight'].default_value=.42 if k in ['Oil','Journal'] else .1
 p.inputs['Coat Roughness'].default_value=.12
steel('Track','a4a4a0',.14,.31);steel('Journal','777675',.13,.29)
steel('Oil','30271e',.08,.17);steel('Casting','434448',.27,.48)
for o in list(b.data.objects):
 if not o.parent or not o.parent.name.startswith(('Axle_','SideRod_')):continue
 k='Casting'
 if o.name.startswith('Machined tyre'):
  if max(v.co.x for v in o.data.vertices)>.47:k='Track'
 elif o.name.startswith(('Hub cap','Rod end','Crank pin','Nut','Rim lip','Fastener')):k='Journal'
 elif o.name.startswith(('Side rod','Axle')):k='Track'
 o.data.materials[0]=mats[k]
 if o.name.startswith('Hub cap') and abs(o.location.y)>.65:
  o.location.y*=.968
def sleeve(name,x,y,r,ri,w,k):
 pts=[];faces=[]
 for i in range(64):
  a=i*tau/64
  for rr,dy in [(r,-w/2),(r,w/2),(ri,w/2),(ri,-w/2)]:pts.append((rr*cos(a),dy,rr*sin(a)))
  for j in range(4):faces.append(tuple(4*(u%64)+v%4 for u,v in [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]))
 return mesh(name,(x,y,R),pts,faces,k,.002)
for i,x in enumerate(wheels):
 par=b.data.objects['Axle_'+str(i)]
 for s in (-1,1):
  y=.201*s
  sleeve('Fixed split housing',x,y,.147,.106,.144,'iron')
  sleeve('Bearing liner',x,y,.106,.088,.161,'Journal')
  for dy in (-.078,.078):
   ring('Grease seal',(x,y+dy,R),.101,.007,'Oil',Y)
   sleeve('Retainer',x,y+dy,.145,.108,.012,'edge')
   for j in range(8):
    a=j*tau/8
    bolt((x+.127*cos(a),y+copysign(.087,dy),R+.127*sin(a)),Y,.009,'Journal')
  box('Saddle',(x,y,.626),(.401,.176,.045),'edge')
  for side in (-1,1):
   u=x+side*.173
   box('Axlebox guide',(u,y,.467),(.051,.151,.296),'iron')
   box('Anchor plate',(u,.302*s,.739),(.099,.047,.262),'edge')
   for z in (.693,.809):bolt((u,.33*s,z),Y,.019,'Journal')
   for z in (.399,.548):bolt((u,.28*s,z),Y,.013,'Journal')
   cyl('Tie nut',(u,y,.284),.023,.031,'Journal',Z,N=6)
  box('Horn tie',(x,y,.312),(.413,.173,.035),'edge')
  cyl('Oil port',(x+.097,y,.598),.023,.051,'brass')
  ring('Hub grease',(x,.603*s,R),.091,.006,'Oil',Y,par)
  ring('Pin seal',(x,.746*s,R-.174),.059,.005,'Oil',Y,par)
  ring('Wheel seat',(x,.557*s,R),.126,.006,'Journal',Y,par)
for me in b.data.meshes:
 if me.uv_layers or not me.users:continue
 uv=me.uv_layers.new()
 for face in me.polygons:
  axis=max(range(3),key=lambda j:abs(face.normal[j]))
  for j in face.loop_indices:
   v=me.vertices[me.loops[j].vertex_index].co
   uv.data[j].uv=(v[(axis+1)%3],v[(axis+2)%3])
b.context.view_layer.update()

