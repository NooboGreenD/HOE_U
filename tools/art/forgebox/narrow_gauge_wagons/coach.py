for s in [-1,1]:
 for side in (-1,1):
  x=side*(L-.064)
  for z in [1.124,1.628,2.638]:
   box('Corner wrap',(x,s*.698,z),(.125,.111,.098),'edge')
   bolt((x,s*.764,z),Y,.017,'rim')
   bolt((side*(L+.004),s*.695,z),X,.017,'rim')
 box('Eave',(0,s*.724,2.78),(2*L,.108,.103),'wood')
 for x in [-L+.056,0,L-.056]:
  pipe('Roof seam',[(x,i*.09,2.991-.215*(i*.09)**2) for i in range(-9,10)],.014,'edge')
 if kind=='Freight':
  for z in [1.071,2.731]:box('End batten',(s*.999*L,0,z),(.062,1.393,.085),'edge')
  brace((s*L,-.614,1.105),(s*L,.614,2.701),.077,.058,'wood')
  for y in [-.507,-.265,.265,.507]:
   for z in [1.071,2.731]:bolt((s*(L+.039),y,z),X,.015,'rim')
 else:
  box('Sill',(s*(L-.066),0,1.786),(.133,1.4,.051),'wood')
  box('Crown',(s*(L-.061),0,2.78),(.081,1.404,.125),'wood')
  for i in range(-5,6):
   y=i*.114;h=.09-.207*y*y
   box('Lintel',(s*(L-.061),y,2.842+h/2),(.076,.112,h),'wood')
  for j in range(3):
   box('Padding',(s*1.099,0,1.565+j*.131),(.065,.619,.129),'seat',.027)
  for y in [-.331,.331]:
   pipe('Armrest',[(s*1.11,y,1.624),(s*.742,y,1.624),(s*.742,y,1.326),(s*.922,y,1.326),(s*.922,y,1.417)],.023,'brass')
   box('End foot',(s*.9,y*.69,1.164),(.36,.052,.334),'edge')
  for y in [-.692,.692]:
   box('Hand grip',(s*.876,y,1.741),(.928,.105,.061),'wood')
   for u in (-.351,.351):
    for z in (1.11,1.621):bolt((s*.876+u,y*1.068,z),Y,.015,'brass')
if kind=='Freight':
 drop('Side plank','Door plank','Strap')
 for side in [-1,1]:
  y=side*.755
  for s in (-1,1):
   for j in range(14):box('Wall',(s*1.025,side*.673,1.063+j*.129),(1.033,.057,.127),'oak')
   box('Jamb',(.535*s,side*.669,1.896),(.081,.1,1.795),'wood')
   brace((.606*s,side*.706,1.1),(s*1.525,side*.706,2.716),.062,.049,'edge')
   for z in [1.115,2.662]:
    for x in [.609,1.472]:bolt((x*s,side*.731,z),Y,.014,'rim')
  box('Track',(0,y,2.752),(3.206,.089,.073),'edge')
  box('Slide',(0,y,1.019),(3.206,.089,.041),'edge')
  door=empty('Sliding door',(0,y,1.042));door['travel_m']=1.02
  for j in range(10):box('Door',((j-4.5)*.11,y,1.875),(.108,.065,1.662),'wood',par=door)
  for z in [1.124,2.644]:
   box('Strap',(0,y+side*.046,z),(1.104,.04,.078),'edge',par=door)
   for i in range(-4,5):bolt((i*.112,y+side*.072,z),Y,.014,'rim',door)
  for x in [-.406,.406]:cyl('Roller',(x,y+side*.077,2.718),.065,.044,'Journal',Y,par=door)
  pipe('Door pull',[(-.386,y,1.635),(-.386,side*.887,1.635),(-.386,side*.887,1.987),(-.386,y,1.987)],.019,'brass',door)
  box('Bolt plate',(-.481,side*.802,1.58),(.132,.043,.15),'edge',par=door)
  bar('Bolt',(-.62,side*.853,1.587),(-.383,side*.853,1.587),.022,'rim',door)
  for i in range(-5,6):
   v=i*.114;h=.134-.207*v*v
   box('Gable',(side*(L-.063),v,2.804+h/2),(.065,.112,h),'wood')
else:
 box('Upper rail',(0,.694,1.74),(.866,.089,.064),'wood')
 for i in range(4):
  y=-1.383+.18*i;z=.216+.193*i
  for j in range(3):box('Tread grip',(0,y-.06+.056*j,z+.026),(.683,.012,.008),'rim',.001)
  for s in [-1,1]:
   bar('Bracket',(s*.32,y,z-.048),(s*.414,y,z-.048),.027,'edge')
   bolt((s*.424,y,z-.041),X,.016,'brass')
 for s in [-1,1]:
  brace((s*.379,-1.438,.124),(s*.379,-.654,.971),.07,.066)
  box('Step plate',(s*.38,-.691,.841),(.119,.111,.24),'edge')
  bar('Stanchion',(s*.408,-1.442,.151),(s*.408,-1.442,.315),.028,'edge')
  bar('Handrail socket',(s*.408,-.747,1.84),(s*.408,-.662,1.84),.038,'edge')
 for x in [-.396,.396]:cyl('Receiver',(x,-.762,1.866),.043,.182,'edge')
 for s in (-1,1):
  gate=empty('Entry bar',(s*.396,-.762,1.863));gate['lift_Y_sign']=s
  bar('Gate',(s*.396,-.762,1.863),(s*.009,-.762,1.863),.024,'brass',gate)
  cyl('Gate hinge',(s*.396,-.762,1.863),.059,.121,'rim',Y)
 for o in list(sc.objects):
  name=o.name.split('.')[0]
  if name in ['Handle','Pillar','Stanchion','Handrail socket','Receiver','Gate hinge','Entry bar','Step plate'] or (name=='Brace' and o.location.y<-.9) or (name=='Fastener' and o.location.y<-.805):
   o.location.x+=copysign(.126,o.location.x)
  if name=='Gate':
   if not o.data.get('long'):
    for v in o.data.vertices:v.co.z*=.513/.387
    o.data['long']=True
   o.location.x-=copysign(.063,o.parent.location.x)
  if name in ('Step','Tread grip','Bracket'):
   if name=='Bracket':o.location.x+=copysign(.126,o.location.x)
   elif not o.data.get('wide'):
    for v in o.data.vertices:v.co.x*=1.35
    o.data['wide']=True
  if name in ('Offside','Upper rail'):
   for v in o.data.vertices:v.co.x*=1.257
  if name in ('Safety rail','Hand grip'):
   o.location.x+=copysign(.063,o.location.x)
   if not o.data.get('trim'):
    for v in o.data.vertices:v.co.x*=.86
    o.data['trim']=True
  if name=='Fastener' and .49<abs(o.location.x)<.55 and 1.07<o.location.z<1.68:o.location.x+=copysign(.126,o.location.x)
  if name in ('Canopy','Fascia','Roof seam','Crown','Lintel','Eave'):o.location.z+=.14
  if name in ('Post','Pillar'):
   o.location.z+=.07
   if not o.data.get('raised'):
    for v in o.data.vertices:v.co.z+=copysign(.07,v.co.z)
    o.data['raised']=True
for base,axis,names in [('wood',2,['Post','Door','Jamb']),('oak',1,['End board'])]:
 m=mats[base].copy();m.name=base+' grain '+str(axis)
 next(n for n in m.node_tree.nodes if n.type=='VECT_MATH').inputs[1].default_value=(21,18,1) if axis==2 else (19,1,18)
 for o in sc.objects:
  if o.name.split('.')[0] in names:o.data.materials[0]=m
