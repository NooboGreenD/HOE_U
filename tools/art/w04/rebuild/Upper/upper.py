"""Upper. Local metric construction -> original city coordinates, cm, UE winding."""
import csv,gzip,json,math,random,sys,hashlib,time
from pathlib import Path
from math import sin,cos,pi,hypot
D=Path(__file__).resolve().parent
atlas=D.parents[4]/'docs/w04/atlas'
levels=[0,-6,-12,-34,-43,-52]
aux=['Конюшни','Прачечная','Кузница','Пакгауз','Сушильня','Навес весов']
def read(n):
 with (atlas/(n+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def points(s):return [tuple(map(float,q.split(','))) for q in s.split()][:-1]
def inputs():
 volumes={a['name']:points(a['polygon']) for a in read('volumes')}
 rows=[r for r in read('lots') if r['district'] in ['U'+str(i) for i in range(1,7)]]
 assert len(rows)==48 and len(set(k for r in rows for k in r['addresses'].split()))==87
 for row in rows:
  p=points(row['points_local_m']);assert p==volumes[row['unit']] and float(row['rotation'])==0
  yield row,p
 for i in range(6):
  name='U%dX'%(i+1)
  yield dict(unit=name,district=name[:2],uses=aux[i],addresses='',floors=[2,2,2,3,2,1][i]),volumes[name]
class Surface:
 def __init__(self):self.parts={}
 def face(self,k,pts,shade=1):
  p,n,s,t,u=self.parts.setdefault(k,([],[],[],[],[]))
  a,b,c=pts[:3]
  i,j,l=b[0]-a[0],b[1]-a[1],b[2]-a[2]
  f,g,h=c[0]-a[0],c[1]-a[1],c[2]-a[2]
  x,y,z=j*h-l*g,l*f-i*h,i*g-j*f
  d=hypot(x,y,z)
  assert d>1e-8,(k,pts)
  normal=[round(x/d,6),round(y/d,6),round(z/d,6)]
  axis=(0,1) if abs(z)>=max(abs(x),abs(y)) else (1,2) if abs(x)>abs(y) else (0,2)
  scale=.58 if k in ('Oak','Beam','Copper') else .4 if k=='Slate' else .32
  A,B=axis;base=len(p)
  for q in pts:
   p.append([round(100*(ox+q[0]),4),round(100*(oy+q[1]),4),round(100*(oz+q[2]),4)])
   n.append(normal);s.append(round(shade,3));u.append([round((q[A]-a[A])*scale,6),round((q[B]-a[B])*scale,6)])
  for i in range(2,len(pts)):t.append([base,base+i,base+i-1])
 def count(self):return sum(len(r[3]) for r in self.parts.values())
def box(k,x,y,z,w,d,h,solid=False,v=1):
 assert min(w,d,h)>0
 X=x+w/2;x-=w/2;Y=y+d/2;y-=d/2;Z=z+h/2;z-=h/2
 a,b,c,e=(x,y,z),(X,y,z),(X,Y,z),(x,Y,z)
 A,B,C,E=(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)
 face=(core if solid else trim).face
 for q in ((a,e,c,b),(A,B,C,E),(a,b,B,A),(b,c,C,B),(c,e,E,C),(e,a,A,E)):face(k,q,v)
def panel(k,poly,y,v=1,side=1,solid=False):
 # CCW in XZ looks toward -Y
 pts=[(x,y,z) for x,z in poly]
 (core if solid else trim).face(k,pts[::-1] if side==1 else pts,v)
def prism(k,poly,y0,y1,solid=False,v=1):
 # XZ polygon, convex, either orientation
 if sum(a*d-b*c for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]))<0:poly=poly[::-1]
 panel(k,poly,y0,v,-1,solid);panel(k,poly,y1,v,1,solid)
 for (a,h),(b,g) in zip(poly,poly[1:]+poly[:1]):
  (core if solid else trim).face(k,[(a,y0,h),(a,y1,h),(b,y1,g),(b,y0,g)],v)
def rect(k,x,y,z,w,h,side=1,v=1):
 a=x-w/2;b=x+w/2;panel(k,[(a,z),(b,z),(b,z+h),(a,z+h)],y,v,side)
def line(k,a,b,y,w,v=1,side=1):
 x,z=a;X,Z=b;d=hypot(X-x,Z-z);i=(z-Z)*w/(2*d);j=(X-x)*w/(2*d)
 panel(k,[(x-i,z-j),(X-i,Z-j),(X+i,Z+j),(x+i,z+j)],y,v,side)
def roofplane(k,a,b,c,d,th=.13,solid=True,v=1):
 # slope endpoints ordered CCW from above
 mesh=core if solid else trim
 qs=[a,b,c,d]
 if (b[0]-a[0])*(c[1]-a[1])<(b[1]-a[1])*(c[0]-a[0]):qs.reverse()
 bottom=[(x,y,z-th) for x,y,z in qs]
 mesh.face(k,qs,v);mesh.face('Beam',bottom[::-1],.76)
 for j in range(4):mesh.face(k,[bottom[j-1],bottom[j],qs[j],qs[j-1]],v)
def rod(k,x,y,z,R,H,n=10,solid=False):
 pts=[(x+R*cos(i*2*pi/n),y+R*sin(i*2*pi/n),z) for i in range(n)]
 top=[(a,b,z+H) for a,b,_ in pts];face=(core if solid else trim).face
 face(k,top);face(k,pts[::-1])
 for j in range(n):face(k,[pts[j-1],pts[j],top[j],top[j-1]],.88+.09*(j%2))
def arch(k,x,y,z,r,th,N=10,side=1,relief=0):
 def pt(a,q):return (x+cos(a)*q,z+sin(a)*q)
 for j in range(N):
  a=j*pi/N;b=a+pi/N
  poly=[pt(a,r),pt(a,r+th),pt(b,r+th),pt(b,r)]
  v=[.84,1,.91,.94,.79][(j+seed)%5]
  if relief:prism(k,poly,y-relief,y+relief,False,v)
  else:panel(k,poly,y,v,side)
def window(x,y,z,w,h,mode=0,side=1):
 # front of wall to outer frame. 0 casement, 1 round head, 2 tracery
 a=w/2;r=a if mode else 0;top=z+h-r
 mat='Pewter' if mode==2 else 'Beam'
 yy=lambda d:y+side*d
 rect(mat,x,yy(.016),z-.07,w+.18,h-r+.15,side)
 rect('Glaze',x,yy(.029),z,w,h-r,side,rng.uniform(.66,.95))
 if mode:
  p=[(x+a*cos(j*pi/10),top+a*sin(j*pi/10)) for j in range(11)]
  panel('Glaze',p,yy(.029),.86,side)
  arch('Paver',x,yy(.074),top,r,.16 if mode==1 else .22,10,side)
  for j in range(1,6 if mode==2 else 4):
   q=pi*j/(6 if mode==2 else 4)
   line(mat,(x,top),(x+a*cos(q),top+a*sin(q)),yy(.064),.047,side=side)
  rect(mat,x,yy(.071),top-.04,w,.09,side)
 else:box('Oak',x,yy(.066),top+.062,w+.33,.15,.13)
 for sign in (-1,1):
  box('Paver' if mode else 'Beam',x+sign*(a+.065),yy(.055),(z+top)/2,.13,.14,top-z+.05)
 cols=5 if mode==2 else 3 if w>1.82 else 2
 for j in range(1,cols):
  rect(mat,x-a+j*w/cols,yy(.052),z,.05 if mode==2 else .076,top-z,side)
 rows=max(2,round((top-z)/(.74 if mode==2 else 1.15)))
 for j in range(1,rows):rect(mat,x,yy(.057),z+(top-z)*j/rows,w,.055,side)
 box('Cut' if not mode else 'Paver',x,yy(.096),z-.102,w+.39,.25,.16)
 if mode==2:
  for sign in [-1,1]:
   box('Copper',x+sign*(a+.13),yy(.12),.5*(z+top),.064,.073,top-z)
  box('Paver',x,yy(.119),z+h+.08,.31,.22,.38)
def door(x,y,w,code,side=1,industrial=False):
 h=3.12 if industrial else 2.48;r=w/2
 yy=lambda q:y+side*q
 rect('Beam',x,yy(.028),0,w+.18,h+.1,side)
 for j in range(8):
  rect('Oak',x-r+(j+.5)*w/8,yy(.045),.04,w/8-.017,h-.05,side,.75+j%3*.093)
 for t in [-1,1]:
  box('Paver',x+t*(r+.166),yy(.106),h/2,.29,.26,h)
  box('Paver',x+t*(r+.16),yy(.12),.25,.41,.32,.5)
  box('Cut',x+t*(r+.16),yy(.11),h-.05,.42,.31,.19)
  for u in [.38,h-.42]:rect('Pewter',x+t*.29*w,yy(.059),u,w*.41,.111,side)
  box('gold',x+t*.126,yy(.096),1.19,.084,.093,.21)
 rect('Pewter',x,yy(.074),0,.05,h,side)
 if industrial:box('Beam',x,yy(.134),h+.15,w+.8,.31,.3)
 else:
  panel('Glaze',[(x+r*cos(j*pi/10),h+r*sin(j*pi/10)) for j in range(11)],yy(.036),.7,side)
  arch('Paver',x,yy(.152),h,r,.32,9,side,.11)
  for a in [pi/4,pi/2,3*pi/4]:line('Beam',(x,h),(x+r*cos(a),h+r*sin(a)),yy(.074),.06,side=side)
  box('Paver',x,yy(.205),h+r+.16,.39,.28,.46)
 if side==1:
  box('Pewter',x+r+.182,yy(.254),1.43,.17,.1,.33)
  box('gold',x+r+.182,yy(.315),1.45,.09,.04,.12)
def arcade(y,z,H,left,right,N):
 dx=(right-left)/N;R=(dx-.64)/2;spring=z+H-R-.54
 assert spring>z+1.85
 for j in range(N+1):
  x=left+dx*j
  for a,h,w in [(z,.47,.98),(z+.47,spring-z-.47,.64),(spring-.19,.22,.97),(spring,z+H-spring,.64)]:
   box('Paver',x,y,a+h/2,w,.78,h,True,.89+.07*(j%2))
  if j==N:continue
  cx=x+dx/2
  for q in range(10):
   a=pi*q/10;v=a+pi/10
   u=cx+R*cos(a);b0=cx+R*cos(v);h=spring+R*sin(a);l=spring+R*sin(v)
   prism('Lime',[(b0,l),(u,h),(u,z+H),(b0,z+H)],y-.33,y+.33,True,.82)
  arch('Paver',cx,y+.37,spring,R,.35,11,1,.116)
  box('Cut',cx,y+.47,spring+R+.218,.38,.175,.479)
 box('Paver',(left+right)/2,y,z+H-.135,right-left+1,.97,.27,True)
def standard(x,y,z,h,w,color):
 box('gold',x,y,z,w+.32,.105,.094)
 for t in [-1,1]:box('Pewter',x+t*w*.39,y-.12,z,.086,.36,.15)
 rect(color,x,y+.05,z-h,w,h)
 panel(color,[(x-w/2,z-h),(x,z-h-.41),(x+w/2,z-h)],y+.051)
 for t in [-1,1]:rect('Flax',x+t*w*.43,y+.064,z-h,.047,h)
 for t in [-1,1]:line('gold',(x,z-.38*h),(x+t*.28*w,z-.53*h),y+.078,.078)
 for t in [-1,1]:line('gold',(x,z-.68*h),(x+t*.28*w,z-.53*h),y+.078,.078)
 rect('gold',x,y+.067,z-.78*h,.068,h*.52)
def roof(L,R,B,F,H,rise,k,kind=0,dorm=True):
 # Pitched roofs, hipped ends or clipped gables. Raised tile courses laid on each slope.
 mid=(F+B)/2;run=(F-B)/2;hip=min(run*.69,(R-L)*.198) if kind==1 else 0
 for side in (-1,1):
  Y=mid+side*run
  def pt(x,t,lift=0):return (x,Y-side*t*run,H+rise*t+lift)
  roofplane(k,pt(L,0),pt(R,0),pt(R-hip,1),pt(L+hip,1),.21,True)
  box('Beam',(L+R)/2,Y-side*.15,H-.206,R-L,.27,.25,True)
  box('Copper' if kind==2 else 'Slate',(L+R)/2,Y-side*.059,H-.04,R-L,.118,.123)
  rows=round(hypot(run,rise)/.48)
  for j in range(rows):
   t=j/rows;u=(j+.129)/rows
   a=pt(L+hip*t,t,.027);b0=pt(R-hip*t,t,.027);c=pt(R-hip*u,u,.004);d=pt(L+hip*u,u,.004)
   trim.face(k,[a,b0,c,d] if side<0 else [d,c,b0,a],.64+.07*(j%3))
  if kind==2:
   N=int((R-L)/1.62)
   for j in range(1,N):
    x=L+j*(R-L)/N
    p=[pt(x-.033,0,.043),pt(x+.033,0,.043),pt(x+.033,1,.043),pt(x-.033,1,.043)]
    trim.face('Pewter',p if side<0 else p[::-1])
  if dorm and run>4:
   num=max(2,int((R-L-hip*1.6)/4))
   for j in range(num):
    x=L+hip*.81+(j+.5)*(R-L-hip*1.62)/num
    if side==1 and any(abs(x-q)<w+.96 for q,w in exclusions):continue
    z=H+.49;y=Y-side*.79;length=min(run-.82,run*2.35/rise)
    if kind==2:
     # long glazed roof lights
     a=1.12
     for i in range(4):
      d=x-a+i*.56
      q=[pt(d,.23,.06),pt(d+.52,.23,.06),pt(d+.52,.69,.06),pt(d,.69,.06)]
      trim.face('Glaze',q if side<0 else q[::-1],.85)
     continue
    box('Oak',x,y-side*length/2,z+.49,1.52,length,1.27)
    rect('Glaze',x,y+side*.012,z+.07,1.12,.93,side)
    rect('Beam',x,y+side*.033,z+.07,.08,.93,side)
    rect('Beam',x,y+side*.034,z+.61,1.15,.064,side)
    box('Cut',x,y+side*.034,z,1.66,.22,.102)
    gable(x,y+side*.13,y-side*length,z+1.12,.91,.72,k,False,side)
 for side in [-1,1]:
  x=L if side<0 else R;e=x-side*hip
  p=[(x,B,H),(x,F,H),(e,mid,H+rise)]
  if hip:
   core.face(k,p if side>0 else p[::-1])
  else:
   x-=side*.18
   p=[(x,B+.17,H-.2),(x,F-.17,H-.2),(x,mid,H+rise-.19)]
   core.face('Lime',p if side>0 else p[::-1])
 box('Pewter' if kind==2 else k,(L+R)/2,mid,H+rise,R-L-2*hip,.34,.19,True,.78)
def gable(x,y,back,z,a,h,k,solid=True,side=1):
 prism('Lime',[(x-a,z-.16),(x+a,z-.16),(x,z+h)],min(y,back),max(y,back),solid)
 for sign in (-1,1):
  X=x+sign*a
  roofplane(k,(X,y,z),(x,y,z+h),(x,back,z+h),(X,back,z),.13,solid)
  line('Beam',(X,z-.09),(x,z+h-.09),y+side*.018,.14,side=side)
def flue(x,y,z,height,industrial=False):
 if industrial:
  box('Paver',x,y,z+1,1.51,1.51,2,True)
  rod('Clay',x,y,z+1,.63,height-1,12,True)
  for u in [.31,.59,.92]:rod('Pewter',x,y,z+height*u,.687,.146)
  rod('Paver',x,y,z+height-.19,.765,.27)
  rod('Beam',x,y,z+height+.08,.513,.035)
 else:
  box('Paver',x,y,z+height/2,.83,.94,height,True)
  box('Slate',x,y,z+height,1.05,1.13,.19)
  for t in [-.19,.19]:box('Clay',x+t,y,z+height+.32,.26,.56,.52)
def sidewall(x,sign,B,F,H,num):
 # Blank party walls. Casements only on exposed ends.
 for i in range(1,num):
  z=H*i/num
  box('Beam',x+sign*.046,(B+F)/2,z,.135,F-B,.18)
 for j in range(3):
  y=B+(F-B)*(j+1)/4
  for i in range(num):
   z=(i+.52)*H/num
   box('Beam',x+sign*.042,y,z,.11,1.64,1.97)
   box('Glaze',x+sign*.098,y,z,.03,1.36,1.68)
   box('Oak',x+sign*.129,y,z,.055,.083,1.72)
   box('Cut',x+sign*.106,y,z-1.024,.23,1.86,.13)
def build(row,p):
 global ox,oy,oz,core,trim,seed,rng,exclusions
 core=Surface();trim=Surface();unit=row['unit'];district=row['district'];tier=int(district[1])
 seed=701*tier+(int(row['addresses'][1:4]) if row['addresses'] else 199)
 rng=random.Random(seed)
 xs,ys=zip(*p);ox=(min(xs)+max(xs))/2;oy=max(ys);oz=levels[tier-1]
 W=max(xs)-min(xs);D0=oy-min(ys)
 extra=unit.endswith('X');ids=row['addresses'].split()
 N=int(row['floors']);use=row['uses']
 guild='гильдии' in use
 mill=any(s in use for s in ['Стекло','Шерсть','Хлеб','Швейная','Посуда','Склад','Весовая','Ремонт','Кухня','Пробирная','мастерская','Мастерская'])
 civic=any(s in use for s in ['Управа','архив','Лазарет','Школа','Обменная','Печати'])
 inn='Постоялый' in use
 rich=guild or civic or inn
 glazed=mill or unit in ['T063','U4-044','U4-052','U4-057','U5-061']
 loggia=unit in ['T021','T051','T079','U1-000','U2-019','U4-044','U4-052','T081','U6-083','U5-069','T040','T016']
 service=bool(int(row.get('staff',0)))
 L=-W/2;R=W/2;B=-D0;F=0
 exclusions=[];entrances=[]
 def entry(x,y,code,w=1.77,side=1,wide=False):
  door(x,y,w,code,side,wide)
  entrances.append(dict(address=code,xyz_m=[round(ox+x,3),round(oy+y,3),oz],normal=[0,side,0]))
 if extra:
  # Rear wing 20 x 9 and forward wing 8 x 14. Interior court stays clear.
  for j,(a,b,c,d) in enumerate([(L,R,B,-14),(L,L+8,-14,0)]):
   w=b-a;x=(a+b)/2;h=(4.46+3.12*(N-1))+(1.23 if j==0 else 0)
   openbay=tier in (1,5,6) or j==0 and tier in (3,4)
   y=d-(2.15 if openbay else .61)
   back=c+.32;front=d-.42
   box('Lime' if tier!=4 else 'Paver',x,(back+y)/2,h/2,w-.56,y-back,h,True)
   if openbay:
    box('Beam',x,d-1.04,h-.23,w-.52,1.93,.36,True)
    bays=5 if not j else 2
    for i in range(bays+1):
     xx=a+.55+(w-1.1)*i/bays
     for z,sz,depth,m in [(0,.64,.62,'Paver'),(.64,h-.95,.36,'Oak')]:
      box(m,xx,d-.47,z+sz/2,depth,depth,sz,True)
     for sign in (-1,1):
      if (i==0 and sign<0) or (i==bays and sign>0):continue
      line('Beam',(xx,h-1.43),(xx+sign*1.25,h-.32),d-.26,.17)
   for u in range(1,N):box('Oak',x,y+.09,4+(u-1)*3.1,w-.46,.18,.27)
   if j:entry(x,y,unit,2.58,1,True)
   else:
    entry(x+3.81,y,unit,3.2,1,True)
    entry(x,back,unit,2.51,-1,True)
   for i in range(N):
    for t in range(2 if j else 3):
     xx=x+(-2.39+4.78*t if j else .42+3.43*t)
     if not j and not i and t==1:continue
     window(xx,y,1+i*3.23,1.52,1.98,1 if tier in (2,3) else 0)
   roof(a,b,c,d,h+.08,2.28 if j else 2.98,'Clay' if tier in (1,3,5) else 'Slate',1,False)
   if tier in (2,3) and not j:flue(x-5.3,c+4,h+1.2,5.86,tier==3)
  return entrances,'auxiliary'
 assert W==float(row['width']) and D0==float(row['depth'])
 # Facade datum behind the front extent. Retain the full lot envelope at the eaves.
 wid=W-.88;Y=-1.24;back=B+.57;low=4.83 if loggia else 4.41 if service or rich else 4.13
 story=3.46+.085*(seed%5)+(.32 if rich else 0)
 H=low+(N-1)*story
 GF=-3.32 if loggia else Y
 wall='Lime' if seed%7!=2 or rich else 'Clay'
 stone='Paver'
 roofmat='Clay' if (tier in (3,5,6) and seed%3==1) or unit=='T005' else 'Slate'
 shape=2 if glazed and not loggia else 1 if seed%3==1 else 0
 rise=round(D0*(.216 if shape==2 else .26+.024*(seed%4)),3)
 if loggia:arcade(-.64,0,low,L+.68,R-.68,math.ceil((W-1.36)/4.3))
 box(stone,0,(back+GF)/2,low/2,wid,GF-back,low,True,.89)
 box(wall,0,(back+Y)/2,(H+low)/2,wid,Y-back,H-low,True)
 for side,y in [(1,GF),(-1,back)]:
  for z,depth,hei in [(.29,.19,.58),(.64,.24,.14)]:
   # uninterrupted foundation trim is split at every door below
   pass
 entryCols=7 if W<26 else 9
 if glazed and W<26:entryCols=5
 if loggia:entryCols=math.ceil((W-1.36)/4.3)
 step=(W-1.36)/entryCols
 centers=[-step*(entryCols-1)/2+step*i for i in range(entryCols)]
 if len(ids)==3:slots=[1,entryCols//2,entryCols-2]
 elif len(ids)==2:slots=[1,entryCols-2]
 else:slots=[entryCols//2 if not inn else 1]
 if unit=='T079':slots=[1,entryCols-2]
 if len(set(slots))!=len(slots):slots=[0,entryCols//2,entryCols-1]
 if not ids:ids=[unit]
 gaps=[]
 for j,x in enumerate(centers):
  if j in slots:
   code=ids[min(slots.index(j),len(ids)-1)]
   wide=mill and j==slots[0];w=min(step-.98,2.65 if wide else 2.05 if rich else 1.77)
   entry(x,GF,code,w,1,wide)
   gaps.append((x-w*.5-.3,x+w*.5+.3))
  else:
   window(x,GF,.899,min(step-.74,2.32 if service else 1.69),low-1.58,1 if service or rich else 0)
   if not loggia and service and j%2==0:
    roofplane('Wine' if seed%2 else 'Wool',(x-1.2,GF+.14,low-.45),(x+1.2,GF+.14,low-.45),(x+1.2,GF+1.04,low-.87),(x-1.2,GF+1.04,low-.87),.086,False)
  if j==entryCols//2:entry(x,back,ids[0],2.42 if mill else 1.78,-1,mill)
  else:window(x,back,1.04,1.44,2.07,0,-1)
 t=L+.38
 for a,b in gaps+[(R-.38,R)]:
  if a>t:box('Paver',(t+a)/2,GF+.081,.32,a-t,.19,.64,True,.72)
  t=b
 for z in [low]+[low+j*story for j in range(1,N-1)]+[H-.12]:
  for side,y in [(1,Y),(-1,back)]:
   if side==1 and glazed and z==low+story:continue
   box('Paver' if rich else 'Beam',0,y+side*.094,z,W-.52,.23,.247)
   box('Cut' if not rich else 'Paver',0,y+side*.169,z+.135,W-.46,.28,.09)
 for j in range(N-1):
  z=low+j*story
  for x in centers:window(x,back,z+.7,1.43,story-1.36,0,-1)
 for sign in (-1,1):
  edge=ox+sign*W/2
  if not any(abs(e-edge)<.001 for e in neighbours[unit]):sidewall(sign*wid/2,sign,back,Y,H,N)
 panels=5 if glazed or guild else 7 if W<26 else 8 if W<29 else 9
 pitch=(W-1.65)/panels
 for j in range(panels+1):
  x=(j-panels/2)*pitch
  if j in (0,panels) or (j%2==0 and not glazed):
   box('Paver' if rich else 'Beam',x,Y+.103,(low+H)/2,.32 if rich else .23,.24,H-low)
   for u in [low+.25,H-.48]:box('Paver' if rich else 'Oak',x,Y+.166,u,.51,.34,.35)
  if j==panels:continue
  x+=pitch/2
  for i in range(N-1):
   if glazed and i==1:continue
   z=low+i*story
   if glazed and i==0:window(x,Y,z+.49,pitch-.76,story*2-1.21,2)
   elif guild and i==0:
    for side in [-1,1]:window(x+side*pitch*.218,Y,z+.52,pitch*.344,story-1.24,1)
   else:
    w=min(1.81,pitch-.82)
    window(x,Y,z+.65,w,story-1.32,int(rich and i==0))
    if not rich and seed%3==0:
     for sign in (-1,1):rect('Oak',x+sign*(w/2+.24),Y+.044,z+.67,.21,story-1.45)
    if not rich and not glazed and j in [0,panels-1]:
     sign=1 if j==0 else -1
     line('Beam',(x-sign*(pitch*.5-.21),z+.29),(x-sign*.28,z+story-.32),Y+.037,.13)
 # end pavilions or a central pediment
 if rich or seed%4==0:
  axes=[0] if panels%2 else [-pitch/2,pitch/2]
  if guild or civic:axes=[-(panels-1)*pitch/2,(panels-1)*pitch/2]
  if len(axes)==2 and abs(axes[0]-axes[1])<4:axes=[0]
  for x in axes:
   a=min(2.64,pitch*.5+.46,W/2-abs(x)-.29)
   gable(x,-.45,-D0*.37,H+.25,a,min(3.55,a*1.24),roofmat)
   box('Paver',x,-.84,H-.011,2*a,.82,.39,True)
   window(x,-.45,H+.55,.84,max(1.11,a*.71),1)
   exclusions.append((x,a))
 if guild or civic or inn:
  for sign in [-1,1]:
   x=sign*(panels//2-1.5)*pitch if panels%2==0 else sign*1.5*pitch
   if abs(x)<1:x=sign*pitch*.5
   standard(x,Y+.47,H-.55,min(4.53,story*1.22),1.01,'Wine' if tier%2 else 'Wool')
 if guild:
  for sign in [-1,1]:
   x=centers[slots[0]]+sign*1.29
   panel('Oak',[(x-.31,3.13),(x,2.85),(x+.31,3.13),(x+.31,3.85),(x-.31,3.85)],GF+.388)
   rect('gold',x,GF+.402,3.13,.076,.54)
 if not glazed and (inn or unit=='T021' or not rich and seed%4==1):
  for j in range(1,panels-1,3):
   x=(j-(panels-1)/2)*pitch
   z=low+.17
   box('Oak',x,Y+.46,z,pitch-.06,1.02,.16,True)
   box('Beam',x,Y+.926,z+1,pitch,.102,.107)
   for i in range(9):box('Beam',x+(i-4)*(pitch-.21)/8,Y+.926,z+.5,.069,.069,.98)
 for sign in [-1,1]:
  x=sign*(W/2-.54)
  rod('Copper' if service else 'Pewter',x,Y+.353,.12,.08,H-.24,8)
  for j in range(N):rod('gold' if rich else 'Beam',x,Y+.353,.88+j*story,.123,.13,8)
 roof(L,R,B,0,H+.21,rise,roofmat,shape)
 for j in range(2 if rich or mill else 1):
  x=(1 if j else -1)*(W*.22+rng.uniform(-.74,.65))
  flue(x,B*.58,H+rise*.44,2.83+rise*.48+(1.73 if mill else 0),mill and j==0)
 return entrances,('guild' if guild else 'works' if mill else 'civic' if civic else 'inn' if inn else 'residence')
def main():
 global neighbours
 allrows=list(inputs())
 neighbours={}
 for row,p in allrows:
  neighbours[row['unit']]=[x for other,poly in allrows if row['district']==other['district'] and row!=other for x,y in poly]
 manifest=dict(zone='Upper',meshes={},instances=[]);inventory={}
 for row,p in allrows:
  unit=row['unit']
  doors,kind=build(row,p)
  entry=dict(uses=row['uses'],addresses=row['addresses'].split(),level=row['district'],z=oz,storeys=int(row['floors']),polygon=p,doors=doors,kind=kind,files=[])
  for tag,mesh,collision in [('Body',core,'complex'),('Detail',trim,'none')]:
   name='Upper'+unit.replace('-','_')+tag
   fn=name+'.json.gz'
   points0=[v for part in mesh.parts.values() for v in part[0]]
   bounds=[[f(q[j] for q in points0) for j in range(3)] for f in (min,max)]
   assert len(mesh.parts) and mesh.count()<45000
   for x,y,z in points0:
    assert min(q[0] for q in p)*100<=x<=max(q[0] for q in p)*100 and min(q[1] for q in p)*100<=y<=max(q[1] for q in p)*100 and z>=oz*100,(unit,x,y,z,bounds,p)
    if unit.endswith('X'):assert x<=(p[0][0]+8)*100 or y<=(p[0][1]+9)*100,(unit,x,y)
   if 'dry' not in sys.argv:
    (D/fn).write_bytes(gzip.compress(json.dumps(mesh.parts,separators=(',',':'),allow_nan=False).encode(),compresslevel=2,mtime=0))
   entry['files'].append(dict(mesh=name,triangles=mesh.count(),bounds=bounds,slots=list(mesh.parts)))
   manifest['meshes'][name]=dict(file=fn,collision=collision)
   manifest['instances'].append(dict(id=name+'01',mesh=name,xyz=[0,0,0],yaw=0,scale=[1,1,1]))
  inventory[unit]=entry
  print(unit,kind,core.count(),trim.count(),flush=True)
 if 'dry' not in sys.argv:
  for name,data in [('inventory',inventory),('manifest',manifest)]:
   (D/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main()
