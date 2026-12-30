random.seed(37)
def pipe(n,coords,r,k='copper',par=None,soft=.074):
 # Rounded corners, tangent-continuous tubular sweep
 q=list(map(V,coords));pts=[q[0]]
 for i in range(1,len(q)-1):
  a,c,d=q[i-1:i+2];t=min(soft,(a-c).length*.45,(d-c).length*.45)
  u=c+(a-c).normalized()*t;v=c+(d-c).normalized()*t
  for j in range(7):
   s=j/6;pts.append(u*(1-s)**2+c*2*s*(1-s)+v*s*s)
 pts.append(q[-1]);N=16;vv=[];ff=[];normal=None
 for i,p in enumerate(pts):
  along=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
  if normal is None:normal=along.orthogonal()
  normal=(normal-normal.dot(along)*along).normalized();side=along.cross(normal)
  for j in range(N):vv.append(p-q[0]+r*(normal*cos(j*tau/N)+side*sin(j*tau/N)))
  if i:
   for j in range(N):
    l=i*N+j;u=i*N+(j+1)%N;ff.append((l-N,u-N,u,l))
 ff.extend((tuple(reversed(range(N))),tuple(range(len(vv)-N,len(vv)))))
 o=mesh(n,q[0],vv,ff,k,0,par)
 for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
 return o
def bolt(c,ax=Y,r=.013,k='brass',par=None):
 cyl('Fastener',c,r,r*1.04,k,ax,.0009,par,8)
def radial(x,y,z,r,axis=Z,N=16,w=.014,par=None):
 for i in range(N):
  a=i*tau/N;u,v=r*cos(a),r*sin(a)
  p=(x+u,y+v,z)if axis==Z else ((x,y+u,z+v)if axis==X else (x+u,y,z+v))
  bolt(p,axis,w,par=par)
def hand(name,c,rad,axis=Y):
 par=empty(name,c);ring('Wheel handle',c,rad,.013,'brass',axis,par);cyl('Wheel hub',c,.029,.056,'edge',axis,par=par)
 for j in range(5):
  a=j*tau/5;bar('Wheel arm',c,V(c)+V((cos(a),0,sin(a))if axis==Y else (cos(a),sin(a),0))*rad,.007,'brass',par)
 return par
def gauge(x,y,z,r):
 cyl('Gauge shell',(x,y,z),r,.074,'brass',Y,.006)
 cyl('Enamel dial',(x,y-.039,z),r*.874,.005,'face',Y,.001)
 ring('Dial bezel',(x,y-.043,z),r*.9,.008,'brass')
 for j in range(29):
  a=radians(-42+264*j/28)
  bar('Scale tick',(x+cos(a)*r*.78,y-.045,z+sin(a)*r*.78),(x+cos(a)*r*(.58 if j%4==0 else .69),y-.045,z+sin(a)*r*(.58 if j%4==0 else .69)),.0018,'dark',N=6)
 pivot=empty('Needle pivot',(x,y-.05,z));bar('Needle',(x-.016,y-.05,z-.013),(x+r*.54,y-.05,z+r*.39),.003,'dark',pivot);bolt((x,y-.051,z),Y,.009,par=pivot)
group('03 Running gear')
def band(x,y,r,inset,w,k,par):
 vv=[];ff=[];N=72
 for j in range(N):
  a=j*tau/N
  for rho,t in [(r,-w/2),(r,w/2),(inset,w/2),(inset,-w/2)]:vv.append((rho*cos(a),t,rho*sin(a)))
  for h in range(4):ff.append(tuple(4*(u%N)+v%4 for u,v in [(j,h),(j,h+1),(j+1,h+1),(j+1,h)]))
 return mesh('Machined tyre',(x,y,R),vv,ff,k,.003,par)
for i,x in enumerate(wheels):
 par=b.data.objects['Axle_'+str(i)]
 for s in (-1,1):
  y=.425*s
  band(x,y,.479,.441,.112,'rim',par);band(x,y,.442,.363,.119,'iron',par);band(x,.359*s,.504,.418,.025,'edge',par)
  ring('Rim lip',(x,s*.485,R),.429,.008,'brass',Y,par)
  for h,r,t,k in [(.569,.123,.068,'edge'),(.619,.087,.07,'rim'),(.658,.058,.02,'brass')]:cyl('Hub cap',(x,h*s,R),r,t,k,Y,.005,par)
  cyl('Crank pin',(x,.589*s,R-.174),.059,.225,'edge',Y,par=par)
  cyl('Nut',(x,.76*s,R-.174),.063,.041,'brass',Y,.005,par,8)
  box('Crank web',(x,.515*s,R-.103),(.122,.061,.2),'iron',.016,par)
  radial(x,.607*s,R,.101,Y,8,.01,par)
  for u in (-1,1):box('Suspension bracket',(x+.515*u,s*.455,.84),(.074,.131,.299),'edge')
for s in (-1,1):
 box('Metal skirt',(-.53,s*.735,1.04),(2.93,.038,.121),'iron')
 for j in range(22):bolt((-1.938+.131*j,s*.761,1.04))
 box('Step lip',(1.43,s*.864,.59),(.848,.033,.075),'rim')
 for x in [1.07,1.787]:
  box('Step bracket',(x,.741*s,.717),(.048,.065,.285),'edge')
  for z in [.6,.826]:bolt((x,s*.878,z),Y,.014)
 for j in range(15):box('Grip',(1.077+j*.05,s*.787,.617),(.013,.113,.009),'rim',.001)
group('05 Couplers')
for s in [-1,1]:
 z=.845
 box('Mount',(2.049*s,0,z),(.095,.327,.205),'edge',.017)
 cyl('Draft sleeve',(2.142*s,0,z),.094,.157,'dark',X)
 cyl('Buffer cap',(2.234*s,0,z),.119,.046,'rim',X)
 cyl('Coupling pin',(2.159*s,0,z),.041,.318,'brass',Y)
 par=empty('Link pivot',(2.159*s,0,z))
 pipe('Forged link',[(2.159*s,-.145,z),(2.22*s,-.145,.584),(2.22*s,.145,.584),(2.159*s,.145,z)],.028,'edge',par)
 for y in [-.637,-.42,-.22,.22,.42,.637]:
  for h in (-.058,.061):bolt(((2.067 if s<0 else 2.017)*s,y,z+h),X,.022)
group('02 Boiler')
for x in [-1.829,-1.318,-.52,.053]:
 radial(x,.043,1.552,.482,X,26,.012)
 for h in (-.03,.03):ring('Seam',(x+h,.043,1.552),.479,.005,'rim',X)
radial(-1.981,.043,1.552,.35,X,26,.015)
ring('Hatch seal',(-1.975,.043,1.552),.382,.014,'edge',X)
for z in [1.434,1.674]:
 box('Hinge leaf',(-1.988,-.151,z),(.034,.32,.052),'edge')
 cyl('Hinge pin',(-1.992,-.297,z),.028,.116,'brass')
 for y in (-.09,-.23):bolt((-2.012,y,z),X)
box('Latch',(-2.024,.028,1.552),(.044,.562,.06),'iron')
ring('Hatch handle',(-2.074,.042,1.501),.074,.013,'brass',X)
cyl('Centre latch',(-2.058,.042,1.552),.039,.078,'edge',X)
for z,r in [(2.039,.12),(2.088,.095),(2.228,.09),(2.277,.081)]:cyl('Safety valve',(-1.563,0,z),r,.031,'brass')
bar('Release',(-1.563,0,2.188),(-1.563,-.142,2.188),.023,'brass')
bar('Manometer stem',(-1.169,-.115,1.948),(-1.169,-.115,2.22),.022,'brass')
gauge(-1.169,-.115,2.203,.107)
group('04 Vein reservoir')
for s in (-1,1):
 if s>0:box('Recirculation',(-.786,.556,1.591),(.46,.196,.38),'brass',.032)
 yy=-.592 if s<0 else .657
 box('Heat sink',(-.786,yy,1.591),(.412,.026,.325),'dark')
 for j in range(9):box('Cooling fin',(-.786,yy+s*.021,1.451+j*.035),(.393,.042,.016),'brass',.003)
 for j in range(4):
  for x in [-1.002,-.57]:bolt((x,yy,1.447+j*.09),Y,.012)
for z in [1.274,2.366]:
 radial(.154,-.666,z,.279,Z,14,.014)
 ring('Gasket',(.154,-.666,z),.327,.008,'edge',Z)
 for j in range(15):
  a=tau*j/15;bolt((.154+.331*cos(a),-.666+.331*sin(a),z),(cos(a),sin(a),0),.014)
cyl('Cupola',(.154,-.666,2.456),.299,.085,'brass',Z,.006,N=64,r2=.172)
cyl('Base cradle',(.154,-.666,1.16),.251,.116,'dark')
cyl('Steam union',(.154,-.666,2.53),.086,.12,'brass')
pipe('Boiler top feed',[(-.786,-.515,1.77),(-.786,-.515,2.088),(-.332,-.515,2.088),(-.332,-.515,2.534),(.154,-.666,2.534)],.052,soft=.123)
pipe('Return',[(-.739,-.526,1.446),(-.739,-.526,1.159),(.154,-.666,1.159),(.154,-.666,1.25)],.051,soft=.109)
for p,ax in [((-.786,-.515,1.846),Z),((-.551,-.515,2.088),X),((-.332,-.515,2.272),Z),((-.134,-.577,2.534),(1,-.31,0)),((-.369,-.585,1.159),(1,-.155,0))]:
 cyl('Pipe collar',p,.074,.081,'brass',ax,.006,N=12)
 ring('Band',p,.073,.006,'edge',ax)
pipe('Bypass',[(-.332,-.515,2.167),(-.332,-.742,2.167),(-.332,-.742,1.158),(-.332,-.589,1.158)],.026)
bar('Valve stem',(-.332,-.74,2.045),(-.332,-.887,2.045),.024,'brass')
hand('Isolation',(-.332,-.89,2.045),.093)
group('06 Cab')
box('Solid offside wall',(1.391,.665,1.237),(.969,.083,.814),'iron',.015)
for x in [.975,1.841]:box('Window jamb',(x,.661,2.108),(.076,.097,.996),'edge')
for z in [1.661,2.539]:box('Window rail',(1.412,.661,z),(.936,.097,.067),'edge')
box('Cab pane',(1.409,.666,2.094),(.792,.014,.816),'glass')
box('Window bar',(1.412,.65,2.098),(.031,.059,.867),'brass')
for x in [.555,.984,1.848]:
 for s in (-1,1):
  box('Cab stanchion',(x,s*.705,2.193),(.068,.063,.844),'edge')
  for j in range(6):bolt((x,s*.744,1.843+j*.141))
for x in [.46,1.98]:
 for i in range(22):
  y=(i-11)*.076
  bolt((x,y,2.758-.17*y*y),Z,.012)
for x in [.947,1.848]:
 pipe('Grab rail',[(x,-.747,1.137),(x,-.841,1.137),(x,-.841,1.788),(x,-.747,1.788)],.019,'brass')
for x in [1.21,1.49,1.77]:
 for h in range(5):bolt((x,.714,.911+.162*h))
for x in [1.942]:
 for y in [-.66,-.28,.28,.66]:
  box('Rear rib',(x,y,1.21),(.03,.052,.755),'edge')
  for j in range(6):bolt((x+.025,y,.904+j*.125),X)
for i in range(15):box('Cab board',(1.427,-.56+i*.08,.85),(.848,.077,.022),'wood',.002)
cyl('Brake column',(1.143,-.222,1.279),.049,.847,'edge')
cyl('Brake base',(1.143,-.222,.914),.097,.105,'brass')
hand('Brake wheel',(1.143,-.222,1.711),.169,Z)
gauge(.752,-.806,2.063,.124)
bar('Gauge feed',(.752,-.806,1.107),(.752,-.806,1.969),.026,'brass')
for z in (1.39,1.69,1.857):cyl('Gauge fitting',(.752,-.806,z),.071,.058,'brass')
for j,y in enumerate([-.367,.261]):
 x=1.244;z=.994
 cyl('Reverse pedestal',(x,y,.936),.074,.136,'edge')
 pivot=empty('Lever pivot',(x,y,z))
 bar('Drive lever',(x,y,z),(x+.168,y,1.45+j*.24),.017,'brass',pivot)
 ball('Grip',(x+.168,y,1.45+j*.24),.044,'wood',pivot)
box('Folding seat',(1.702,.112,1.259),(.293,.561,.087),'seat',.021)
bar('Seat stem',(1.702,.112,.841),(1.702,.112,1.212),.042,'edge')
for s in (-1,1):
 box('Side casing',(.752,s*.661,1.265),(.416,.131,.363),'iron')
 for i in range(4):bolt((.598+i*.092,s*.735,1.345))
for j in range(6):
 x=.536+j*.274
 for side in (-1,1):
  bolt((x,.859*side,2.629),Y,.012)

