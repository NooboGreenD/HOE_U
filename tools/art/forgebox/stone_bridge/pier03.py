begin()
def nose(w,d,p):
 a=w/2;b=d/2
 return [(-a,-b),(-.102,-b-p),(.102,-b-p),(a,-b),(a,b),(.102,b+p),(-.102,b+p),(-a,b)]
for j in range(3):
 w=2.34-.31*j;d=7.36-.32*j;z=-6.02+j*.265
 if fine:
  n=11+j%2
  for i in range(n):
   for s in (-1,1):box(s*w/4,(i+.5)*d/n-d/2,z,w/2,d/n,.265,rng.choice(['Footing','Umber','Dove']))
  for s in (-1,1):
   for side in (-1,1):slab([(0,s*d/2),(side*w/2,s*d/2),(.102*side,s*(d/2+1.097)),(0,s*(d/2+1.097))],z,z+.265,'Footing')
 else:slab(nose(w,d,1.097),z,z+.265,'Footing' if j!=2 else 'Umber')
emit('PierBase',piers,.012)
begin()
for j in range(3):
 n=11+j%2
 for m in range(n):
  y=(m+.5)*6.32/n-3.16
  box(0,y,j*.255,1.32,6.32/n,.255,stone())
emit('PierShaft',[(x,0,-5.225+.765*j,0) for x in [-3,3] for j in range(2)],.006)
begin()
box(0,0,-3.695,1.37,6.38,.197,'Ashlar')
loft([(x,y,-3.498) for x,y in rect(0,0,1.37,6.38)],[(x,y,-3.395) for x,y in rect(0,0,1.51,6.53)],'Coping')
box(0,0,-3.395,1.546,6.579,.145,'Coping')
emit('PierCap',piers,.008)
begin()
def wedge(w,p):return [(-w/2,0),(w/2,0),(.09,p),(-.09,p)]
for j in range(6):
 z=j*.255;q=wedge(1.32,1.036)
 if j%2==0:
  for s in [-1,1]:slab([(0,0),(.66*s,0),(.09*s,1.036),(0,1.036)],z,z+.255,stone())
 else:slab(q,z,z+.255,stone())
slab([(x,y+.032) for x,y in wedge(1.443,1.072)],1.53,1.683,'Coping')
for j in range(3):
 def tier(f):
  return [(x,y+.133,1.683+.8*f) for x,y in wedge(1.405-1.137*f,.94-.874*f)]
 loft(tier(j/3),tier((j+1)/3),'Ashlar' if j!=1 else 'Dove')
slab([(x,y+.133) for x,y in wedge(.271,.066)],2.483,2.546,'Coping')
emit('Cutwater',[(x,s*3.16,-5.225,0 if s==1 else pi) for x in [-3,3] for s in [-1,1]],.007)
begin()
for j in range(3):box(.512,0,-6.02+j*.265,2.96-.212*j,7.128-.25*j,.265,'Footing')
for j in range(8):
 z=-5.225+j*1.975/8
 n=12+j%2
 for i in range(n):box(.503,(i+.5)*6.32/n-3.16,z,2.326,6.32/n,1.975/8,stone())
for j in range(12):
 z=-3.25+j*.25
 course(0,1.666,0,6.32,z,.25,.521,j)
if fine:
 box(.833,0,-.25,1.666,6.4,.174,'Coping')
 box(.833,0,-.076,1.666,6.4,.067,'Mortar')
 for j in range(32):course(0,1.666,(j-15.5)*.12,.115,-.047,.047,.205,j,lambda:rng.choice(['Setts']*7+['DarkSetts','BuffSetts']))
 for s in (-1,1):
  for j in range(2):course(0,1.666,s*(2.315+.46*j),.454,-.047,.047,.6,j,lambda:'Walk')
  course(0,1.666,s*2.002,.156,-.047,.047,.75,0,lambda:'Curb')
  course(0,1.666,s*3.1,.2,-.047,.047,.52,1,lambda:'Walk')
  for j in range(12):box(-.074,s*3.258,-3.25+j*.25,.285,.196,.25,stone())
else:box(.833,0,-.25,1.666,6.4,.25,'Coping')
# Return stones close the splayed wing against the end face.
for s in (-1,1):
 for j in range(20):
  z=-5.225+j*.24875
  y0=3.16
  q=[(.21,s*y0),(.21,s*3.426),(.21+.218*sin(.41),s*(3.426-.218*cos(.41))),(.21+.218*sin(.41)+.157*cos(.41),s*(3.426-.218*cos(.41)+.157*sin(.41))),(.21+.218*sin(.41)+.157*cos(.41),s*y0)]
  slab(q,z,z+.24875,stone())
for s in (-1,1):
 slab([(.21,s*3.2),(.21,s*3.426),(.21+.218*sin(.41),s*(3.426-.218*cos(.41))),(.21+.218*sin(.41)+.157*cos(.41),s*(3.426-.218*cos(.41)+.157*sin(.41))),(.21+.218*sin(.41)+.157*cos(.41),s*3.2)],-.25,0,'Coping')
emit('Abutment',banks,.002)
begin()
if fine:
 for j in range(3):
  half=.349-.0425*j
  for i in range(5):
   q=rect(.33+.66*i,0,.66,half*2)
   def boundary(p):return 3.426+sin(.41)*p[0]+cos(.41)*p[1]-(3.564-.125*j)
   clipped=[]
   for a,c in zip(q,q[1:]+q[:1]):
    u=boundary(a);v=boundary(c)
    if u>=0:clipped.append(a)
    if u*v<0:clipped.append(tuple(a[k]+(c[k]-a[k])*u/(u-v) for k in [0,1]))
   if len(clipped)>=3:slab(clipped,-6.02+.265*j,-6.02+.265*(j+1),'Footing')
# Local X points into the bank. Rising diagonal top on each wing.
for j in range(19):
 z=-5.225+j*.3
 stop=min(3.21,(.265-z)/1.52)
 n=max(1,round(stop/.514))
 for i in range(n):
  x0=stop*i/n;x1=stop*(i+1)/n
  q=[(x0,z),(x1,z)]
  if .265-1.52*x1>z+.0001:q.append((x1,min(z+.3,.265-1.52*x1)))
  corner=(.265-z-.3)/1.52
  if x0+.0001<corner<x1-.0001:q.append((corner,z+.3))
  q.append((x0,min(z+.3,.265-1.52*x0)))
  wall(q,-.218,.218,stone())
for j in range(10):
 x0=j*.321;x1=x0+.321
 wall([(x0,.265-1.52*x0),(x1,.265-1.52*x1),(x1,.46-1.52*x1),(x0,.46-1.52*x0)],-.27,.27,'Coping')
# Oblique foundation joints require opposite handed versions; keep positive scales.
emit('Wing',[(9.21,3.426,0,.41),(-9.21,-3.426,0,pi+.41)],.007)
verts=[(x,-y,z)for x,y,z in verts]
faces=[tuple(reversed(f))for f in faces]
emit('WingReturn',[(9.21,-3.426,0,-.41),(-9.21,3.426,0,pi-.41)],.007)
if fine:
 begin()
 for j in range(5):box(0,.067,j*.216,.372,.134,.216,stone())
 box(0,.067,1.08,.41,.134,.02,'Coping')
 emit('LampCorbel',[(x,s*3.20,0,0 if s>0 else pi) for s in [-1,1] for x in [-9,-3,3,9]],.005)

