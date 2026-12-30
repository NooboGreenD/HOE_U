group('07 Manual stand')
for side in [-1,1]:
 box('Outrigger',(2+side*.25,-1.09,.0275),(.218,.66,.055),'wood')
 for y in [-1.34,-.91]:bolt((2+side*.25,y,.077),Z,.021,'rim')
 for y in [-1.32,-.991]:box('Stand bridge',(2,y+side*.023,.064),(.721,.046,.017),'edge')
 box('Foot',(2+.088*side,-1.155,.083),(.064,.41,.035),'iron')
 cyl('Bronze bearing',(2+.111*side,-1.155,.294),.077,.063,'brass',X)
 cyl('Axle nut',(2+.158*side,-1.155,.294),.039,.042,'rim',X,N=6)
cyl('Pivot shaft',(2,-1.155,.294),.036,.327,'Journal',X,par=lever)
cyl('Handle grip',(2,-1.155,1.099),.039,.172,'wood',Z,par=lever)
for z in [.359,.778,.988,1.181]:cyl('Ferrule',(2,-1.155,z),.046,.029,'brass',Z,par=lever)
cyl('Counterweight',(2,-1.155,.585),.108,.109,'Casting',X,par=lever)
for s in (-1,1):cyl('Boss',(2+s*.057,-1.155,.585),.066,.018,'brass',X,par=lever)
for j in range(7):
 t=-.34+j*.11333
 bar('Index mark',(1.816,-1.155-.145*sin(t),.294+.145*cos(t)),(1.816,-1.155-.177*sin(t),.294+.177*cos(t)),.005,'brass')
pipe('Quadrant',[(1.84,-1.155-.159*sin(j*.052),.294+.159*cos(j*.052))for j in range(-9,10)],.025,'iron')
for s in (-1,1):
 bar('Stay',(1.84,-1.155+s*.075,.435),(1.88,-1.155,.294),.014,'edge')
cyl('Crank pin',(2,-1.155,.17),.019,.096,'brass',X,par=lever)
for s in [-1,1]:
 box('Fork',(2+s*.035,-1.155,.113),(.017,.048,.198),'edge',par=tie)
 box('Blade shoe',(2,s*.327,.062),(.075,.049,.008),'rim',.001,tie)
box('Clevis',(2,-1.155,.047),(.089,.078,.042),'edge',par=tie)
for j in range(9):
 x=1.25+.5*j
 if x>4.5:continue
 for s in (-1,1):
  y=outer(1,x)[1] if s>0 else -.425
  box('Slide bed',(x,y-s*.132,.0605),(.165,.142,.011),'Journal',.001)
  bolt((x,y+s*.049,.072),Z,.012,'brass')
group('08 Crossing drive')
box('Baseplate',(cross,.425,.0605),(2.08,.503,.011),'Casting',.003)
cyl('Trunnion',(cross,.425,.046),.092,.039,'Journal',Z)
for s in [-1,1]:
 for j in range(-5,6):
  bolt((cross+j*.188,.425+s*.218,.075),Z,.015,'rim')
 box('Lock',(cross+.66*s,.425,.048),(.088,.286,.014),'edge',.004,frog)
 for x in [heel]:
  if x==heel and s>0:continue
  box('Splice',(x,.425,.048),(.18,.16,.036),'iron')
for x in [heel]:
 box('Splice',(x,outer(-1,x)[1],.048),(.18,.16,.036),'iron')
for s in (-1,1):
 y=-.425+.116 if s<0 else outer(1,cross)[1]-.116
 t=0 if s<0 else A
 pipe('Check rail',[(cross+v*cos(t)-w*sin(t),y+v*sin(t)+w*cos(t),.108) for v,w in [(-1.07,-.063*s),(-.83,0),(.83,0),(1.07,-.063*s)]],.023,'edge')
 for j in [-.75,-.25,.25,.75]:
  box('Bracket',(cross+j*cos(t),y+j*sin(t),.076),(.101,.071,.042),'iron')

