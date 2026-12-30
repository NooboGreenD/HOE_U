group('133 • Auctioneer')
desk(-.405,-2.253,2.426,.944,1.068,'Wine')
paper(-.938,-2.271,1.068)
lathe('Sound block','Beam',(.276,-2.164,1.068),[(0,.151),(.022,.151),(.034,.14),(.049,.14),(.056,.123)],28)
lathe('Inlay','gold',(.276,-2.164,1.089),[(0,.152),(.007,.15)],28)
lathe('Gavel head','Beam',(.277,-2.164,1.185),[(-.122,.048),(-.109,.061),(-.081,.061),(-.073,.049),(-.052,.049),(-.046,.055),(.046,.055),(.052,.049),(.073,.049),(.081,.061),(.109,.061),(.122,.048)],24,(0,1,0))
for t in (-1,1):
 lathe('Brass collar','gold',(.277,-2.164+t*.066,1.185),[(-.01,.05),(0,.055),(.01,.05)],24,(0,1,0))
lathe('Turned handle','Oak',(.277,-2.164,1.185),[(.04,.022),(.071,.024),(.088,.016),(.223,.014),(.265,.024),(.364,.025),(.409,.037),(.417,.032)],18,(1,.189,-.194))
group('133 • Lot 7')
desk(2.279,-2.24,1.724,1.05,.997,'Wine')
for j in range(3):
 x=2.215;y=-2.249;z=1.003+j*.091
 ring=lathe('Forged wheel hoop','Pewter',(x,y,z),[(0,.422),(.008,.431),(.076,.431),(.084,.422),(.084,.392),(.078,.381),(.006,.381),(0,.392)],48)
 import bmesh
 bm=bmesh.new();bm.from_mesh(ring.data)
 for face in list(bm.faces):
  if len(face.verts)>4:bm.faces.remove(face)
 bm.verts.ensure_lookup_table()
 for i in range(48):bm.faces.new([bm.verts[336+i],bm.verts[336+(i+1)%48],bm.verts[(i+1)%48],bm.verts[i]])
 bm.to_mesh(ring.data);bm.free()
 for i in range(6):
  a=i*tau/6+j*.11
  pin((x+.431*cos(a),y+.431*sin(a),z+.043),(cos(a),sin(a),0),.013,'gold')
for t in (-1,1):
 box('Packing tie','Cut',(2.215+t*.407,-2.249,1.135),(.076,.074,.286))
box('Lot ticket','Flax',(2.852,-1.936,1.118),(.285,.061,.266),.006,(-.22,0,0))
beam('VII','Wine',(2.748,-1.909,1.184),(2.786,-1.873,1.052),.016)
beam('VII','Wine',(2.828,-1.909,1.184),(2.786,-1.873,1.052),.016)
for x in (2.887,2.945):beam('VII','Wine',(x,-1.909,1.184),(x,-1.873,1.052),.016)
group('133 • Bidders')
for j in range(2):
 for side in (-1,1):
  x=-.882 if side==-1 else 1.608;y=.327+j*1.351
  for t in (-1,1):
   a=x+t*.548
   for u in (-1,1):
    b=y+u*.195;h=.925 if u==1 else .451
    box('Trestle','Beam',(a,b,h/2),(.083,.084,h))
    pin((a,b+.044,.323),(0,1,0),.019,'gold')
   box('Seat brace','Oak',(a,y,.382),(.089,.512,.089))
   beam('Knee','Oak',(a,y-.189,.152),(a-t*.246,y-.189,.429),.064)
   pin((a,y+.25,.798),(0,1,0),.021,'gold')
  for i in range(3):box('Seat','Cut',(x,y-.188+i*.141,.466),(1.344,.136,.072))
  box('Stretcher','Oak',(x,y+.193,.162),(1.156,.078,.073))
  for i in range(2):box('Back','Oak',(x,y+.194,.689+i*.153),(1.334,.104,.119))
  for t in (-1,1):
   a=x+t*.307
   fabric('Wine wool cushion','Wine',lambda u,v:(a+.548*(u-.5),y-.037+.358*(v-.5),.542+.034*sin(u*pi)*sin(v*pi)+.003*cos(31*u+v)),12,8,.042,0)
   box('Brass seat marker','gold',(a,y+.255,.842),(.119,.019,.062))
   for n in range(1+j*2+(1 if t==1 else 0)):box('Tally','Beam',(a-.033+n*.019,y+.266,.842),(.006,.007,.041),0)



