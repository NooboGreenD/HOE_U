# Keep coupler assemblies and end beams at the 07 elevation.
for o in list(sc.objects):
 name=o.name.split('.')[0]
 if name in ('Liner','Link_Front','Link_Rear','Buffer beam','Draft sleeve','Mount','Buffer cap','Coupling pin','Axle_0','Axle_1') or o.parent:continue
 if name=='Fastener' and abs(abs(o.location.x)-L-.009)<.0001 and o.location.z<.90:continue
 o.location.z+=.157
group('Dropped headstocks')
for s in (-1,1):
 box('Transom',(s*(L-.066),0,.991),(.129,1.485,.15),'iron')
 for e in (-1,1):
  box('End strap',(s*(L+.008),e*.526,.886),(.025,.114,.334),'edge')
  for z in (.762,.98):bolt((s*(L+.025),e*.526,z),X,.017,'rim')
  box('Packing',(0,e*.605,1.061),(2*L-.264,.135,.021),'wood',.002) if s==1 else None
for o in list(sc.objects):
 name=o.name.split('.')[0]
 if name not in ('Tread','Flange'):continue
 outer,inner,width=(.479,.441,.112) if name=='Tread' else (.504,.418,.025)
 vv=[];ff=[]
 for j in range(72):
  a=j*tau/72
  for r,q in [(outer,-1),(outer,1),(inner,1),(inner,-1)]:vv.append((r*cos(a),q*width/2,r*sin(a)))
  for h in range(4):ff.append(tuple(4*(u%72)+v%4 for u,v in [(j,h),(j,h+1),(j+1,h+1),(j+1,h)]))
 me=b.data.meshes.new(name+' 07');me.from_pydata(vv,[],ff);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
 me.materials.append(o.data.materials[0]);o.data=me;o.rotation_quaternion=Quaternion()
 uv=me.uv_layers.new()
 for f in me.polygons:
  for i in f.loop_indices:
   idx=me.loops[i].vertex_index;u=idx//4
   if f.index>=284 and u==0:u=72
   v=idx%4
   if f.index%4==3 and v==0:v=4
   uv.data[i].uv=(u/72,v/4)
 if o.modifiers:o.modifiers[0].width=.003
 # Inner rim joins the flange, tread and dished outer face.
 if name=='Tread':
  s=1 if o.location.y>0 else -1
  cyl('Wheel casting',(o.parent.location.x,.403*s,R),.442,.104,'Casting',Y,.003,o.parent,72)
if kind=='Passenger':
 box('Step',(0,-1.563,.18),(.981,.201,.044),'edge')
 for j in range(3):box('Tread grip',(0,-1.623+.056*j,.206),(.924,.012,.008),'rim',.001)
 for s in (-1,1):
  brace((s*.505,-1.634,.09),(s*.505,-1.401,.326),.071,.067)
  bar('Bracket',(s*.446,-1.563,.132),(s*.54,-1.563,.132),.027,'edge')
  bolt((s*.55,-1.563,.116),X,.016,'brass')
b.context.view_layer.update()

