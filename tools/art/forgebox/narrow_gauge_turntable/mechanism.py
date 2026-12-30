group('04 Fixed drive race')
ann('Drive plinth',1.736,.177,-1.023,.238,'iron')
ann('Fixed gear',1.737,.084,-.869,.082,'Casting')
for i in range(144):
 a=i*tau/144
 box('Fixed tooth',(1.798*cos(a),1.798*sin(a),-.868),(.061,.035,.063),'edge',.004,rot=Quaternion(Z,a))
for i in range(32):
 a=i*tau/32
 bolt((2.34*cos(a),2.34*sin(a),-.877),Z,.021,'rim')
for i in range(64):
 a=tau*i/64
 arc('Coping',3.249,3.669,-.003,.009,a+.0006,a+tau/64-.0006,'stone')
for j in range(3):
 n=76+4*j
 for i in range(n):
  a=tau*(i+.5*(j%2))/n
  arc('Paving',3.675+j*.46,4.131+j*.46,-.007,.001,a+.0008,a+tau/n-.0008,'stone',2)
group('05 Bogies and beams')
for s in (-1,1):
 for j in range(-8,9):
  x=j*.356
  box('Stiffener',(x,s*1.025,-.294),(.058,.058,.481),'edge')
  for z in (-.104,-.46):bolt((x,s*1.059,z),Y,.014,'rim')
 for i in range(-21,22):
  bolt((i*.135,s*1.084,.06),Z,.012,'edge')
 for x in [-2.51,-1.62,-.72,.72,1.62,2.51]:
  box('Knee',(x,s*1.121,-.084),(.123,.292,.112),'iron')
 for sign in (-1,1):
  a=(pi if s<0 else 0)+sign*.239
  axis=V((cos(a),sin(a),0));P=axis*2.45+V((0,0,-.682))
  par=empty('Roller',P);par.rotation_mode='XYZ'
  # radial axle, tangent rolling direction
  par.rotation_euler.z=a
  for rad,r,l,k in [(0,.152,.114,'Journal'),(0,.116,.14,'iron'),(0,.056,.351,'edge'),(.172,.044,.036,'brass')]:
   cyl('Wheel',P+V((rad,0,0)),r,l,k,X,par=par,N=48)
  spin(par,-2.45/.152,0)
  for q in (-.105,.105):
   box('Yoke',P+axis*q+V((0,0,.136)),(.064,.186,.421),'iron',rot=Quaternion(Z,a))
  box('Bolster',P+V((0,0,.277)),(.331,.81,.116),'edge')
  for dy in (-.199,.199):bolt(P+V((0,dy,.337)),Z,.027,'rim')
for i in range(18):
 a=i*tau/18;bolt((.359*cos(a),.359*sin(a),-.357),Z,.023,'brass')
# vertical drop index slides and buffer stops
for s in (-1,1):
 for side in (-1,1):
  y=.794*side
  box('Pin guide',(s*2.907,y,-.282),(.284,.145,.154),'iron')
  box('Pin hanger',(s*2.917,y,-.14),(.172,.136,.244),'edge')
  lock=empty('Lock',(s*2.939,y,-.282))
  cyl('Lock pin',(s*3.052,y,-.282),.037,.317,'brass',X,par=lock)
  key(lock,'location',0,[(j*60+f,s*(2.939-dx))for j in range(4)for f,dx in [(1,0),(12,.197),(50,.197),(61,0)]])
 x=s*2.835
 gate=empty('Barrier',(x,0,.096))
 box('Buffer stop',(x,0,.096),(.111,.522,.079),'signal',.008,gate)
 for j in range(-2,3):
  box('Stripe',(x-s*.056,j*.099,.096),(.005,.039,.073),'brass',.001,gate,Quaternion(X,.32))
 for y in [-.186,.186]:
  cyl('Ram',(x,y,-.39),.035,.952,'Journal',par=gate)
  cyl('Cylinder',(x,y,-.469),.059,.876,'iron')
  for z in (-.057,-.863):cyl('Seal',(x,y,z),.067,.048,'brass')
  box('Clamp',(s*2.775,y,-.267),(.143,.132,.093),'edge')
 key(gate,'location',2,[(j*60+f,h) for j in range(4)for f,h in [(1,.096),(7,.993),(55,.993),(61,.096)]])
a=-.45
p=V((2*cos(a),2*sin(a),-.869))
gear=empty('Drive',p)
cyl('Pinion',p,.179,.093,'Journal',par=gear,N=48)
for j in range(16):
 t=j*tau/16
 box('Pinion tooth',p+V((.199*cos(t),.199*sin(t),0)),(.057,.035,.079),'brass',.004,gear,Quaternion(Z,t))
cyl('Spindle',p+V((0,0,.18)),.052,.541,'rim',par=gear)
spin(gear,9,2,pi/16+10*a)
for z,r,h,k in [(.188,.121,.192,'iron'),(.296,.141,.032,'brass'),(.114,.129,.027,'copper')]:
 cyl('Motor',p+V((0,0,z)),r,h,k)
box('Drive bracket',p+V((0,0,.346)),(.28,.432,.083),'edge')
pipe('Pressure line',[p+V((0,-.104,.219)),p+V((0,-.369,.219)),p+V((0,-.369,.671)),p+V((0,-.067,.671))],.026)
parentall(col,deck)

