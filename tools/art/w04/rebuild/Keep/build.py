"""Baronial citadel, local project space in m. Run from HOE_U, Python 3."""
from pathlib import Path
import runpy
exec(Path('tools/art/w04/guild008/shell.py').read_text(encoding='utf-8-sig').split('def facewall')[0])
D=Path(__file__).resolve().parent
repair=runpy.run_path('tools/art/w04/trade/repair_uv.py')['repair']
manifest=dict(zone='Keep',meshes={},instances=[])
m=Grain(1504);dec=Grain(1173)
def save(name):
 global m,dec
 for inst,suffix,col in [(m,'Stone','complex'),(dec,'Trim','none')]:
  if not inst.parts:continue
  label='Keep'+name+suffix
  raw={k:[*p,inst.uv[k]]for k,p in inst.parts.items()}
  repair(raw,False)
  tri=sum(len(p[3])for p in raw.values())
  assert tri<=45000,(label,tri)
  for key,(P,N,S,T,U)in raw.items():
   assert key in 'Beam Oak Cut Paver Slate Lime Pewter gold Copper Wool Clay Wine Flax Glaze Straw'.split()
   assert len(P)==len(N)==len(S)==len(U)
   assert all(-.0001<=x<=34501 and -2500.1<=y<=4400.1 and z>=599.99 for x,y,z in P),(label,key,min(P),max(P))
   assert all(isfinite(x+y+z)for x,y,z in P)
  target=D/(label+'.json.gz')
  with gzip.open(target,'wt',compresslevel=2)as h:json.dump(raw,h,separators=(',',':'),allow_nan=False)
  manifest['meshes'][label]={'file':target.name,'collision':col}
  manifest['instances'].append(dict(id=label,mesh=label,xyz=[0,0,0],yaw=0,scale=[1,1,1]))
  print(label,tri)
 m=Grain(705);dec=Grain(220)
def stone(x,y,w,d,a,b,key='Paver',dst=None):
 assert b>a and w>0 and d>0
 box(dst or m,key,(x,y,(a+b)*.5),(w,d,b-a))
def trim(x,y,w,d,a,b,key='Cut'):stone(x,y,w,d,a,b,key,dec)
def ribbon(x,y,z,length,w,side=1):
 trim(x,y,w,.054,z-length,z,'Wine')
 trim(x,y+side*.04,.12,.038,z-length,z-.1,'gold')
 trim(x,y+side*.05,w*.75,.04,z-length*.46,z-length*.46+.16,'gold')
 trim(x,y+side*.04,w+.37,.19,z,z+.16,'Copper')
 for dx in [-w*.48,w*.48]:trim(x+dx,y+side*.039,.08,.04,z-length,z,'gold')
def pane(x,y,z,w,h,ang=0,lux=False):
 def q(key,u,v,b,r,d,j):
  box(dec,key,(x+u*cos(ang)-v*sin(ang),y+u*sin(ang)+v*cos(ang),z+b+j/2),(r,d,j),degrees(ang))
 q('Beam',0,.024,0,w,.09,h)
 q('Glaze' if lux else 'Slate',0,.08,.09,w-.18,.05,h-.18)
 q('Cut',0,.091,-.16,w+.45,.41,.19)
 q('Cut',0,.10,h,w+.28,.29,.19)
 if lux:
  for a in [-.5,.5]:q('Cut',a*w,.09,0,.16,.28,h)
  q('Pewter',0,.118,0,.089,.056,h)
  for f in [.33,.68]:q('Pewter',0,.124,h*f,w,.068,.084)
def arch(cx,y,z,r,thick,depth,n=13,target=None,material='Cut'):
 # radial voussoirs, top of opening at z+r
 dest=target or m
 for i in range(n):
  a,b=i*pi/n,(i+1)*pi/n; R=r+thick+(.19 if i==n//2 else 0)
  def pt(u,r,v):return cx+r*cos(u),y+v*depth/2,z+r*sin(u)
  p=[pt(v,h,j)for j in [-1,1]for v,h in [(a,r),(a,R),(b,R),(b,r)]]
  ctr=pt((a+b)/2,(r+R)/2,0)
  for face in [[0,1,2,3],[4,5,6,7],[0,3,7,4],[1,2,6,5]]+([[0,1,5,4],[2,3,7,6]]if i in (0,n//2,n-1)else []):
   facet(dest,material,[p[j]for j in face],ctr,.68+.23*((i*7)%11)/10)
def roof(x,y,w,d,z,rise):
 # hipped slate, raised lead seams and ceramic ridge caps
 a,b=w/2,d/2
 q=[(x+u*a,y+v*b,z)for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 s=(max(0,a-b*.62),0)if a>b else (0,max(0,b-a*.62))
 h=[(x+u*s[0],y+v*s[1],z+rise)for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 for i in range(4):
  tile=[q[i-1],q[i],h[i]]
  if h[i]!=h[i-1]:tile.append(h[i-1])
  facet(m,'Slate',tile,(x,y,z-1))
  stick(dec,'Pewter',q[i],h[i],.18)
  if h[i]!=h[i-1]:
   for k in range(1,round(dist(h[i],h[i-1])/2)+1):
    f=k/(1+round(dist(h[i],h[i-1])/2))
    def pp(v):return tuple(j+(l-j)*f for j,l in zip(v[i-1],v[i]))
    stick(dec,'Pewter',pp(q),pp(h),.065)
 stick(dec,'Copper',h[0],h[2],.27)
 stone(x,y,w,d,z-.32,z,'Beam')
def merlons(x,y,w,d,z,step=2.35):
 for s in [-1,1]:
  for side,l in [(0,w),(1,d)]:
   n=max(2,round(l/step))
   for j in range(n):
    v=(j-(n-1)*.5)*l/n
    xx,yy=(x+v,y+s*(d/2-.4))if side==0 else(x+s*(w/2-.4),y+v)
    trim(xx,yy,1.22 if not side else .79,.79 if not side else 1.22,z,z+1.23,'Paver')
    trim(xx,yy,1.34 if not side else .91,.91 if not side else 1.34,z+1.23,z+1.35,'Cut')
def tower(x,y,r,z,summit=False):
 stone(x,y,r,r,6,z)
 stone(x,y,r+.38,r+.38,6.01,8.5,'Cut')
 for level in [9,z-2.05,z-.41]:
  trim(x,y,r+.68,r+.68,level,level+.36)
 for s in [-1,1]:
  for t in [-1,1]:
   trim(x+s*(r*.5-.31),y+t*(r*.5-.31),.91,.91,8.51,z-.51)
 for i in range(4):
  a=i*pi/2
  for yy in [-r*.26,0,r*.26]:
   for k in range(2 if z<32 else 3):
    pane(x+yy*cos(a)-sin(a)*r/2,y+yy*sin(a)+cos(a)*r/2,z-6.64-k*5.68,.78 if k==0 else .44,2.38 if k==0 else 1.68,a)
  for j in range(int(r/2)):
   v=(j-(int(r/2)-1)/2)*1.84
   trim(x+v*cos(a)-sin(a)*r/2,y+v*sin(a)+cos(a)*r/2,.67,.67,z-1.6,z-.42,'Cut')
 merlons(x,y,r+.34,r+.34,z)
 if summit:
  roof(x,y,r-2.1,r-2.1,z+.61,r*.59)
  line(dec,'Pewter',(x,y,z+r*.59),(x,y,z+r*.59+4.8),.13,.073,8)
  for j in range(6):
   z0=z+r*.59+4.61
   def p(i,t):return (x+.79*i,y+.46*sin(i*1.41),z0-.10*i-t*(2.18-i*.11))
   q=[p(j,0),p(j+1,0),p(j+1,1),p(j,1)]
   for s in [-1,1]:facet(dec,'Wine',q,(x,y+8*s,z0))
def curtain(a,b,y,h):
 w=b-a;x=(a+b)/2
 stone(x,y,w,3.54,6,h)
 trim(x,y,w,3.87,h-.62,h-.24)
 for j in range(round(w/2.67)):
  xx=a+(j+.5)*w/round(w/2.67)
  trim(xx,y+1.28,1.42,.84,h,h+1.38,'Paver')
  trim(xx,y+1.28,1.47,.96,h+1.38,h+1.52,'Cut')
  if j%3==1:
   stone(xx,y+2.01,1.35,1.28,6,h-2.11,'Paver')
   trim(xx,y+2.01,1.56,1.44,h-2.11,h-1.71)
  if j%3==0:pane(xx,y+1.77,h-4.1,.39,1.55)

# Curtain against the mountain. Four elevated lookouts flank two service courtyards.
rear=[(11,12,22),(64,13,28),(118,14,31),(154,15,37),(188,15,50),(235,14,33),(286,13,25),(333,12,23)]
for j,(x,r,z)in enumerate(rear):
 tower(x,-16.5,r,z,j in [1,4,6])
 if j:
  px,pr,_=rear[j-1];curtain(px+pr/2,x-r/2,-16.5,[17,19,21,24,29,25,19,17][j])
 if j in [3,7]:save('North'+str(j))
for j in range(2):
 x=11 if j==0 else 333
 xx=59 if j==0 else 285
 tower(x,33,13,22+j*1.6)
 tower(xx,32,14,27+j,True)
 curtain(min(x,xx)+(6.5 if j==0 else 7),max(x,xx)-(7 if j==0 else 6.5),33,16.75)
 stone(x,8,3,37,6,16.6)
 trim(x,8,3.54,37,16.6,17.04)
 for n in range(15):trim(x+(-1 if not j else 1),-9+2.42*n,.92,1.3,17.04,18.34,'Paver')
 # Ranging halls for the garrison
 for offset,w,d,z in [(26,17,14,17),(44,14,12,15.2)]:
  xx=offset if not j else 344-offset
  stone(xx,2,w,d,6,z,'Lime')
  roof(xx,2,w+.62,d+.62,z+.27,5)
  for yy in (9,12.7):
   for t in range(-2,3):pane(xx+t*2.7,2+d/2,yy,1.2,1.75,0,True)
 save('Flank'+str(j))
# Rear donjon and raised hall
stone(170,-3,38,16,6,38,'Paver')
for z in [19.9,27.55,36.73]:trim(170,-3,38.64,16.62,z,z+.43)
for y,t in [(5,0),(-11,pi)]:
 for j in range(-4,5):pane(170+j*3.94,y,30,1.53,4,t,True)
roof(170,-3,38.9,16.9,38.28,7.58)
# C0
stone(172,15,58,18,6,27.2,'Lime')
roof(172,15,57.95,19.1,27.5,8.52)
for h,t in [(6.05,2.4),(11.64,.35),(15.1,.42),(26.42,.45)]:trim(172,24.09,57.71,.39,h,h+t,'Paver')
for i in range(-5,6):
 x=172+i*5.12
 pane(x,24,16.7,2.73,6.36,0,True)
 arch(x,24.18,23.06,1.36,.41,.42,9,dec)
 if i:
  pane(x,24,9.1,1.69,2.16)
  pane(x,24,12.24,1.73,2.39,0,True)
 if i<5:
  stone(x+2.56,24.38,.84,1.02,6,25.9,'Paver')
  trim(x+2.56,24.38,1.23,1.36,25.9,26.35)
for x in [149,157,187,195]:
 stone(x,15,1.5,2.1,32,38,'Paver')
 trim(x,15,1.78,2.34,37.28,37.91)
 trim(x,15,1.66,2.18,38,38.35,'Slate')
for side in [-1,1]:
 trim(172+side*.93,24.42,1.84,.22,6,12.65,'Oak')
 for z in [7,9,11.93]:trim(172+side*.93,24.58,1.78,.11,z,z+.18,'Pewter')
 trim(172+side*2.16,24.54,.48,.8,6,12.61)
 ribbon(172+side*12.8,24.99,23,10,1.38)
arch(172,24.54,12.61,1.92,.48,.8,15)
for side in [-1,1]:
 for j in range(6):
  x=172+side*(.157+.305*j)
  trim(x,24.41,.295,.18,12.64,12.65+sqrt(1.9**2-(abs(x-172))**2),'Oak')
save('Donjon')
# C1 and C2 split into residential wings and large stone corner towers
for sign in [-1,1]:
 x=172+sign*42
 h=23.8 if sign<0 else 26.4
 stone(x,14,25.94,16,6,h,'Paver')
 roof(x,14,25.83,16.23,h+.32,6.45)
 tx=x+sign*4.75
 tower(tx,31,16,33.2 if sign<0 else 36.1,sign<0)
 xx=x-sign*8.14
 stone(xx,31,9.54,18,6,h-.95,'Lime')
 roof(xx,31,9.83,17.96,h-.66,4.3)
 for y in [10,14,18]:
  for z in [9,14,19]:pane(x+sign*12.97,y,z,1.44,2.48,-sign*pi/2,True)
 for j in range(4):
  top=h-4.8*j-2.17
  trim(xx,40.035,9.5,.37,top,top+.25,'Paver')
  if top>11:
   for dx in [-2.64,0,2.64]:pane(xx+dx,40,top-3.85,1.54,3.12,0,True)
 for j in range(3):
  for y in (25.5,30.7,35.9):pane(xx-sign*4.77,y,9+j*4.24,1.44,2.48,sign*pi/2,True)
 for dx in [-3.34,3.34]:
  ribbon(tx+dx,39.14,24,11,2.2)
 ribbon(xx,40.48,15.02,7.22,1.89)
save('Palace')
# C3 / C4 free-standing cloisters with genuine open vaults, X172 main gate.
for start in (145,176):
 x=start+11.5;h=15.3
 for y in (33.57,39.43):
  for j in range(6):
   xx=start+.5+4.4*j
   stone(xx,y,.8,.93,6,10.64)
   trim(xx,y,.99,1.09,6,6.73)
   trim(xx,y,.97,1.08,10.36,10.63)
   if j<5:
    arch(xx+2.2,y,10.64,1.8,.4,.92,11)
    # close the spandrels above each arch ring
    for i in range(12):
     a=i*pi/12;b=(i+1)*pi/12
     def P(t,dy,cap):
      return xx+2.2+2.2*cos(t),y+dy,13 if cap else 10.64+2.2*sin(t)
     for dy in [-.41,.41]:
      facet(m,'Paver',[P(a,dy,0),P(b,dy,0),P(b,dy,1),P(a,dy,1)],(xx,y,11.4))
 stone(x,36.5,23,7,13,h,'Paver')
 for y in [32.89,40.11]:
  trim(x,y,23,.32,13.09,13.35)
  trim(x,y,23,.34,14.93,15.28)
 for j in range(11):
  pane(start+1.5+j*2,40,13.53,.61,1.16)
 roof(x,36.5,23,7.5,h+.29,2.7)
# Archway spanning the two inward bays
for y in [33.7,39.3]:arch(172,y,11.05,4,.85,1.29,17)
for s in [-1,1]:
 x=172+s*4.42
 stone(x,36.5,.84,6.8,6,11.05,'Paver')
 trim(x,36.5,1.08,7.12,10.58,11.04)
 trim(x,36.5,1.13,7.18,6.02,7)
 for y in (32.81,40.19):
  ribbon(172+s*6.99,y,15.18,3.12,1,1 if y>36 else -1)
stone(172,36.5,9.64,6.85,16.12,18.92,'Paver')
trim(172,36.5,10,7.15,18.92,19.3)
merlons(172,36.5,9.88,7,19.3)
for i in range(16):
 a=i*pi/16;b=(i+1)*pi/16
 def q(t,y,cap=False):return 172+4*cos(t),y,16.12 if cap else 11.05+4*sin(t)
 facet(m,'Paver',[q(a,33.18),q(b,33.18),q(b,39.82),q(a,39.82)],(172+4*cos((a+b)/2),36,17))
 for y in [33.18,39.82]:facet(m,'Paver',[q(a,y),q(b,y),q(b,y,1),q(a,y,1)],(172,36,16))
for x in [169.1,174.9]:pane(x,39.925,16.58,.65,1.78)
line(dec,'gold',(172,39.93,17.5),(172,40.22,17.5),1.01,.92,12)
line(dec,'Wine',(172,40.22,17.5),(172,40.24,17.5),.82,.82,12)
trim(172,40.295,.16,.122,16.85,18.15,'gold')
trim(172,40.295,.99,.132,17.72,17.89,'gold')
save('Gate')
(D/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')

