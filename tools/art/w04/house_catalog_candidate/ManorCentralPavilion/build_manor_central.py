"""Independent central inhabited manor pavilion; source-only until exclusive coordinator slot."""
import bpy as b,math,random,json,sys
from pathlib import Path
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parent/'UpperCivicHall'))
sys.path.insert(0,str(ROOT.parent/'VariedPosadKit'))
sys.path.insert(0,str(ROOT.parent/'DenseRowKit'))
import build_dense_houses as h
from build_core import Mesh,col
from build_varied_posad import merge,roof_plane,lamp
from build_upper_civic import arched_wall,opening,masonry_arch,glass_arch,pilaster,dogleg,cut_floor
ID='SM_W04_ManorCentralPavilion_A'
W,D=24.,20.
FLOORS=[.20,4.95,9.0]; EAVE=12.82
STONE='W04_Ashlar'; OAK='W04_OakDark';IRON='W04_Iron'; COPPER='W04_Copper'
def make_leaf(name,x,y,z,width,height,collection,hinge_right=False):
 ob=h.door(name,x,y,z,width,height,collection)
 if hinge_right:
  for v in ob.data.vertices:v.co.x-=width
  ob.location.x+=width;ob.data.update()
 return ob
def two_leaves(name,c,x,y,z,w,height):
 n=w/2-.045
 return [make_leaf(ID+'_'+name+'L',x-w/4,y,z,n,height,c),make_leaf(ID+'_'+name+'R',x+w/4,y,z,n,height,c,True)]
def tracery(m,x,y,base,spring,w,side,rich):
 r=w/2
 if rich:
  # slender paired pointed tracery, secondary splayed jambs and free stone crest.
  for sign in (-1,1):
   cx=x+sign*w*.23;rr=w*.20
   for t in (cx-rr,cx+rr):m.box(OAK,(t,y,base+(spring-base)*.51),(.038,.065,(spring-base)*.94))
   z=spring-.20
   for i in range(12):
    a=math.pi*i/12;d=math.pi*(i+1)/12
    m.beam(OAK,(cx+rr*math.cos(a),y,z+rr*1.35*math.sin(a)),(cx+rr*math.cos(d),y,z+rr*1.35*math.sin(d)),.047,.055)
  m.plate(STONE,(x,y+side*.12,spring+r+.20),(.29,.25,.25),.025)
 # Metal diagonal lattice only lower panels; no opaque plate over actual window.
 for sign in (-1,1):
  for i in range(3):
   a=base+.23+i*(spring-base-.25)/3
   m.beam(IRON,(x-r+.12,y+side*.022,a),(x+r-.12,y+side*.022,min(spring-.08,a+.38*sign)if sign>0 else max(base+.10,a-.38)),.022,.025)
def manor_window(m,g,q,y,side,rich=True):
 x,w,z,s=q;glass_arch(m,g,x,y,z,s,w,side);tracery(m,x,y,z,s,w,side,rich)
 # Stone lintel shoulder returns, slight pediment over a few selected noble windows.
 if rich:
  R=w/2+.24;Z=s+w/2+.30
  m.beam(STONE,(x-R,y+side*.12,Z),(x,y+side*.12,Z+.25),.10,.14)
  m.beam(STONE,(x,y+side*.12,Z+.25),(x+R,y+side*.12,Z),.10,.14)
def capital_column(m,x,y,z0,z1,r=.24):
 m.plate(STONE,(x,y,z0+.075),(2*r+.20,2*r+.20,.15),.025)
 m.lathe(STONE,(x,y,z0),[(.15,r+.025),(.22,r),(.34,r*.90),(z1-z0-.42,r*.84),(z1-z0-.27,r*.96),(z1-z0-.19,r+.04)],'z',16)
 m.plate(STONE,(x,y,z1-.13),(2*r+.22,2*r+.22,.15),.027)
 m.plate(STONE,(x,y,z1-.025),(2*r+.31,2*r+.31,.08),.018)
def railing(m,a,d,z,stone=False):
 # 1.05m continuous cap and 115mm max gap if used as gameplay guard.
 x0,y0=a;x1,y1=d;length=math.hypot(x1-x0,y1-y0);N=math.ceil(length/(.13 if stone else .125))
 mat=STONE if stone else IRON
 m.beam(mat,(x0,y0,z+1.02),(x1,y1,z+1.02),.105 if stone else .055,.10 if stone else .055)
 for i in range(N+1):
  t=i/N;x=x0+(x1-x0)*t;y=y0+(y1-y0)*t
  if stone:m.lathe(STONE,(x,y,z),[(0,.044),(.07,.048),(.13,.04),(.37,.032),(.53,.047),(.69,.032),(.94,.048),(.99,.052)],'z',10)
  else:m.box(IRON,(x,y,z+.51),(.024,.024,1.02))
def split_stair(m,guard,z,delta,n,center_x=0,y0=-.60):
 assert n%2==0;N=n//2;rise=delta/n;tread=.32;assert .13<=rise<=.175
 run=N*tread;y1=y0-run
 for j in range(N):
  yy=y0-(j+.5)*tread;top=z+(j+1)*rise
  m.plate(STONE,(center_x,yy,top-.10),(3.10,tread,.20),.018)
  for s in (-1,1):
   x=center_x+s*2.52;yy=y1+(j+.5)*tread;top=z+(N+j+1)*rise
   m.plate(STONE,(x,yy,top-.10),(1.60,tread,.20),.018)
 # First broad flight up to landing, then two opposite return flights.
 for x,w,ya,yb,za,zb in [(center_x,3.10,y0,y1,z,z+delta/2),(center_x-2.52,1.60,y1,y0,z+delta/2,z+delta),(center_x+2.52,1.60,y1,y0,z+delta/2,z+delta)]:
  for s in (-1,1):
   xx=x+s*(w/2-.08)
   m.beam(STONE,(xx,ya,za-.17),(xx,yb,zb-.17),.22,.28);guard.beam(IRON,(xx,ya,za+1.02),(xx,yb,zb+1.02),.05,.06)
   for i in range(0,N+1):
    t=i/N;guard.box(IRON,(xx,ya+(yb-ya)*t,za+(zb-za)*t+.50),(.035,.035,1.0))
 m.plate(STONE,(center_x,y1-.81,z+delta/2-.13),(6.74,1.62,.26),.035)
 railing(guard,(center_x-3.34,y1-1.56),(center_x+3.34,y1-1.56),z+delta/2)
 return (center_x-3.44,center_x+3.44,y1-1.68,y0+.025)
def manor_roof(m,attic,attic_gl,rng):
 # Entire main roof with distinct central lantern/pavilion cap. Eaves intentionally inside structural 24×20 envelope,
 # gutters and cast metal drain spouts may project a little.
 z=EAVE
 outer=[(-11.98,-9.98,z),(11.98,-9.98,z),(11.98,9.98,z),(-11.98,9.98,z)]
 lower=[(-10.63,-8.63,z+1.96),(10.63,-8.63,z+1.96),(10.63,8.63,z+1.96),(-10.63,8.63,z+1.96)]
 ridge=[(-6.40,-.045,z+4.04),(6.40,-.045,z+4.04),(6.40,.045,z+4.04),(-6.40,.045,z+4.04)]
 for i in range(4):
  j=(i+1)%4;C=68 if i%2==0 else 58
  roof_plane(m,outer[i],outer[j],lower[j],lower[i],9,C,rng,'W04_Slate')
  roof_plane(m,lower[i],lower[j],ridge[j],ridge[i],20,max(12,C//2),rng,'W04_Slate')
  m.beam(COPPER,lower[i],lower[j],.085,.08)
 # Central roof pavilion ("lantern") is a real separate decorative attic shell, not a solid block.
 aw,ad=6.9,6.1;z0=z+3.50;z1=z+6.04
 front_holes=[opening(x,1.10,z0+.36,z0+1.37)for x in(-2.10,0,2.10)]
 for s in (-1,1):
  arched_wall(attic,aw,s*(ad/2-.16),.32,z0,z1,front_holes)
  for q in front_holes:manor_window(attic,attic_gl,q,s*(ad/2-.03),s,False)
  side=Mesh();ti=Mesh();g=Mesh();holes=[opening(x,1.08,z0+.36,z0+1.37)for x in(-1.85,0,1.85)]
  arched_wall(side,ad-.64,aw/2-.16,.32,z0,z1,holes)
  for q in holes:manor_window(ti,g,q,aw/2-.03,1,False)
  xf=(lambda p:(p[1],-p[0],p[2])) if s>0 else (lambda p:(-p[1],p[0],p[2]))
  merge(attic,side,xf);merge(attic,ti,xf);merge(attic_gl,g,xf)
 for x in (-aw/2+.21,aw/2-.21):
  for y in (-ad/2+.08,ad/2-.08):pilaster(attic,x,y,z0+.08,z1-.16,.32,.19)
 M=[(-aw/2-.09,-ad/2-.09,z1),(aw/2+.09,-ad/2-.09,z1),(aw/2+.09,ad/2+.09,z1),(-aw/2-.09,ad/2+.09,z1)]
 T=[(-1.10,-.04,z1+2.58),(1.10,-.04,z1+2.58),(1.10,.04,z1+2.58),(-1.10,.04,z1+2.58)]
 for i in range(4):
  j=(i+1)%4;roof_plane(m,M[i],M[j],T[j],T[i],14,22,rng,'W04_Slate')
 m.tube(COPPER,(-1.10,0,z1+2.66),(1.10,0,z1+2.66),.09,n=18)
 for x in (-1.10,1.10):m.lathe(COPPER,(x,0,z1+2.66),[(0,.14),(.16,.14),(.35,.07),(.84,.018)],'z',18)
 # Distinct dormer pairs on main front/back roof: actual surrounding shells and window opening; decorative attic only.
 for x in (-8.35,8.35):
  for s in (-1,1):
   yy=s*7.68;B=z+1.40;E=B+1.60;dw=1.65;dd=1.35
   sm=Mesh();a=Mesh();gg=Mesh();q=opening(0,.82,B+.23,B+1.03)
   arched_wall(sm,dw,.53,.18,B,E,[q]);manor_window(a,gg,q,.61,1,False)
   for sx in (-1,1):sm.box(STONE,(sx*(dw/2-.10),-.08,(B+E)/2),(.20,1.24,E-B))
   # Dormer cap slopes, triangular front gable actual open wall below window, no blocked pane.
   sm.add([(-dw/2,.62,E),(dw/2,.62,E),(0,.62,E+.66),(-dw/2,.43,E),(dw/2,.43,E),(0,.43,E+.66)],[(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],STONE)
   for target,src in ((attic,sm),(attic,a),(attic_gl,gg)):merge(target,src,lambda p:(x+s*p[0],yy+s*p[1],p[2]))
   for ss in (-1,1):
    roof_plane(m,(x+ss*.94,yy-s*.76,E),(x+ss*.94,yy+s*.77,E),(x,yy+s*.77,E+.69),(x,yy-s*.76,E+.69),4,6,rng,'W04_Slate')
 for x,y in [(-7.3,-4.4),(7.7,-3.3)]:
  m.plate(STONE,(x,y,z+3.18),(.74,.90,2.45),.06);m.plate(STONE,(x,y,z+4.41),(.97,1.09,.20),.04)
def build():
 c=col(ID);rng=random.Random(47977);sh=Mesh();tr=Mesh();gl=Mesh();ro=Mesh();fl=Mesh();guard=Mesh();att=Mesh();attg=Mesh();doors=[];ap=[]
 def info(axis,side,pos,qs,kind='window',map_sign=None):
  for q in qs:ap.append({'axis':axis,'side':side,'surface_m':pos,'opening':q,'kind':kind,'map_sign':map_sign})
 # Ground central loggia open, side saloon windows. Main structure never exceeds 24m×20m.
 arc=[opening(x,3.65,.20,2.85)for x in(-4.45,0,4.45)]
 sidewins=[opening(x,2.06,1.0,2.86)for x in(-9.45,9.45)]
 arched_wall(sh,W,9.76,.48,0,FLOORS[1],arc+sidewins)
 for q in arc:masonry_arch(tr,q[0],9.93,q[2],q[3],q[1]/2,.33,.62,23)
 for q in sidewins:manor_window(tr,gl,q,9.96,1)
 info('Y',1,10,arc,'open loggia');info('Y',1,10,sidewins)
 # Ground inner loggia wall (only central section), palace entrance and two arched windows.
 main=opening(0,3.18,.20,2.97);groundin=[main]+[opening(x,2.08,.88,2.80)for x in(-4.70,4.70)]
 arched_wall(sh,14.18,6.68,.56,0,FLOORS[1],groundin)
 for q in groundin:
  if q==main:masonry_arch(tr,q[0],6.92,q[2],q[3],q[1]/2,.31,.40,21)
  else:manor_window(tr,gl,q,6.92,1)
 doors+=two_leaves('DoorCeremonial',c,0,6.87,.20,3.18,2.73)
 info('Y',1,6.96,groundin,'inner entry')
 for sx in (-1,1):
  sh.box(STONE,(sx*7.09,8.30,2.475),(.44,3.0,4.95))
 # Piano nobile central facade recessed: accessible balcony remains inside main footprint, roofed by upper storey.
 noble=[opening(0,1.98,FLOORS[1],7.28),opening(-4.45,2.12,5.55,7.53),opening(4.45,2.12,5.55,7.53)]
 arched_wall(sh,14.18,8.53,.48,FLOORS[1],FLOORS[2],noble)
 for q in noble:
  if q==noble[0]:masonry_arch(tr,q[0],8.74,q[2],q[3],q[1]/2,.23,.30,17)
  else:manor_window(tr,gl,q,8.74,1)
 doors+=two_leaves('DoorBalcony',c,0,8.69,FLOORS[1],1.98,2.27)
 info('Y',1,8.77,noble,'balcony interior')
 # Side projecting saloons are full dimensional, not ornament in front of sealed surfaces.
 for sx in (-1,1):
  sm=Mesh();tm=Mesh();gm=Mesh();q=opening(0,2.04,5.55,7.53)
  arched_wall(sm,4.91,9.76,.48,FLOORS[1],FLOORS[2],[q]);manor_window(tm,gm,q,9.96,1)
  for target,src in ((sh,sm),(tr,tm),(gl,gm)):merge(target,src,lambda p:(p[0]+sx*9.545,p[1],p[2]))
  info('Y',1,10,[opening(sx*9.545,2.04,5.55,7.53)])
  # Side section return walls close recess edges and support third floor.
  sh.box(STONE,(sx*7.15,9.13,(FLOORS[1]+FLOORS[2])/2),(.34,1.26,FLOORS[2]-FLOORS[1]))
 atticwin=[opening(x,1.55 if abs(x)>8 else 1.75,9.62,11.44)for x in(-9.55,-6.12,-2.95,0,2.95,6.12,9.55)]
 arched_wall(sh,W,9.76,.48,FLOORS[2],EAVE,atticwin)
 for i,q in enumerate(atticwin):manor_window(tr,gl,q,9.96,1,i%2==0)
 info('Y',1,10,atticwin)
 # Columns at outer balcony edge carry the upper facade (not floating); masonry capitals + balustrades.
 for x in(-6.85,-3.10,3.10,6.85):capital_column(sh,x,9.55,FLOORS[1],FLOORS[2]-.16,.27)
 railing(guard,(-6.88,9.70),(6.88,9.70),FLOORS[1],True)
 for x in (-6.89,6.89):railing(guard,(x,8.77),(x,9.70),FLOORS[1],True)
 # Rear service access separate. Ground rear generous saloon apertures and restrained upper rhythm.
 rearDoor=opening(8.7,1.30,.20,2.53)
 rear=[rearDoor]+[opening(x,1.90,1.02,2.80)for x in(-9.0,-5.0,-1.9,1.9,5.0)]
 for base,sp,ww in [(5.56,7.53,1.84),(9.60,11.42,1.58)]:
  rear.extend(opening(x,ww,base,sp)for x in(-9.5,-5.0,-1.9,1.9,5.0,9.5) if base<6)
  rear.extend(opening(x,ww,base,sp)for x in(-9.5,-5.7,-1.9,1.9,5.7,9.5) if base>9)
 arched_wall(sh,W,-9.76,.48,0,EAVE,rear)
 for q in rear:
  if q==rearDoor:masonry_arch(tr,q[0],-9.93,q[2],q[3],q[1]/2,.20,.30,15,-1)
  else:manor_window(tr,gl,q,-9.96,-1,False)
 doors.append(make_leaf(ID+'_DoorService',8.7,-9.87,.20,1.24,2.28,c));info('Y',-1,-10,rear)
 # Both wing connection planes fixed at ±12m. Actual two connection doors (ground and piano nobile), local openings on y=−1.4.
 for side in (-1,1):
  a=Mesh();tm=Mesh();gm=Mesh();qs=[]
  # For +X end local X=-Y, for -X local X=+Y. Define connection center from common global Y=-1.4.
  x0=1.4*side;con=[opening(x0,1.72,.20,2.66),opening(x0,1.72,FLOORS[1],7.36)]
  for base,sp,ww in [(1.0,2.85,1.65),(5.56,7.55,1.65),(9.62,11.42,1.52)]:
   qs.extend(opening(xx,ww,base,sp)for xx in(-6.9,-3.45,5.94)if abs(xx-x0)>2.0)
  arched_wall(a,D-.96,W/2-.24,.48,0,EAVE,con+qs)
  for q in qs:manor_window(tm,gm,q,W/2-.035,1,False)
  for q in con:masonry_arch(tm,q[0],W/2-.05,q[2],q[3],q[1]/2,.23,.29,17)
  xf=(lambda p:(p[1],-p[0],p[2])) if side>0 else (lambda p:(-p[1],p[0],p[2]))
  for target,src in ((sh,a),(tr,tm),(gl,gm)):merge(target,src,xf)
  info('X',side,side*12,con,'wing connector',-side);info('X',side,side*12,qs,'window',-side)
  # Hinged leaf along side wall, preserve source axis and right-handed rotation by transforming vertices and origin.
  for j,q in enumerate(con):
   ob=make_leaf(ID+'_DoorWing'+('East'if side>0 else'West')+str(j),x0,W/2-.12,q[2],1.66,2.41,c)
   p=ob.location.copy();p1=xf(p)
   for v in ob.data.vertices:v.co=xf(v.co)
   ob.location=p1;ob.data.update();doors.append(ob)
 # Rich stone facade tiers, relief, columns, cornice; no battlements in the manor itself.
 for s in (-1,1):
  for z in(4.95,9.0,EAVE-.14):
   tr.plate(STONE,(0,s*9.98,z),(W,.42,.24),.029);tr.box(STONE,(0,s*9.98,z+.165),(W,.34,.08))
 for x in(-11.60,-7.10,-6.59,-2.22,2.22,6.59,7.10,11.60):
  pilaster(tr,x,9.99,.24,FLOORS[1]-.20,.43,.32)
 for x in(-11.62,-7.03,7.03,11.62):
  pilaster(tr,x,9.99,FLOORS[1]+.14,FLOORS[2]-.18,.43,.28)
 for x in(-11.6,-7.86,-4.51,-1.48,1.48,4.51,7.86,11.6):
  pilaster(tr,x,9.99,FLOORS[2]+.16,EAVE-.27,.34,.24)
 # Ceremonial arch keystone cartouche without fabricated faction text, decorative frieze.
 tr.plate(STONE,(0,9.995,12.53),(2.36,.27,.39),.035)
 tr.ring(STONE,(0,10.15,12.53),0,.28,.036,'y',24)
 for x in(-.70,.70):tr.plate(STONE,(x,10.12,12.53),(.48,.15,.23),.03)
 for x in(-11.15,11.15):
  tr.tube(COPPER,(x,10.20,.24),(x,10.20,EAVE-.09),.068,n=16)
  for z in(1.3,3.3,5.3,7.3,9.3,11.3):tr.ring(IRON,(x,10.20,z),0,.078,.012,'z',16)
 for x in(-6.7,-2.22,2.22,6.7):lamp(tr,x,10.08,2.72)
 # Distinct traversable rooms. Central ceremony/private spine with side salons/library/service zones.
 # Openings are true shell voids, not closed door pictures. Later furnishing and individual interior leaves.
 interior=[]
 for i,z0 in enumerate(FLOORS):
  ztop=(FLOORS[i+1]-.20) if i<2 else EAVE-.16
  partition_x=6.20 if i<2 else 4.50;side_room_w=11.52-partition_x;side_room_c=(11.52+partition_x)/2
  # Main demising walls flank the central stair and retain >.9m flank paths.
  for side in (-1,1):
   sm=Mesh();tm=Mesh();ys=[-6.75,-.10,3.8] if i<2 else [-6.75,-.10,3.8,6.8]
   # side transforms local X into source Y, preserve 1.18m door clear and 2.15m tall rectangular opening.
   ylo=-9.52;yhi=[6.38,8.24,9.52][i];yc=(ylo+yhi)/2
   qs=[opening(-side*(y-yc),1.18,z0,z0+2.15) for y in ys]
   arched_wall(sm,yhi-ylo,partition_x,.24,z0,ztop,qs,'W04_LimeWarm')
   for q in qs:masonry_arch(tm,q[0],partition_x+.14,q[2],q[3],q[1]/2,.105,.17,13)
   xf=(lambda p:(p[1],-p[0]+yc,p[2])) if side>0 else (lambda p:(-p[1],p[0]+yc,p[2]))
   merge(sh,sm,xf);merge(tr,tm,xf)
   for q in qs:interior.append({'axis':'X','side':side,'surface_m':side*(partition_x+.12),'opening':q,'map_sign':-side,'map_offset_y':yc,'level':i,'kind':'interior side room door'})
  # Transverse side-room walls: keep service stair shaft rear and courtyard wing links clear.
  for side in (-1,1):
   for yy in ([2.35] if i<2 else [2.35,-1.45]):
    sm=Mesh();tm=Mesh();q=opening(-side*.65,1.18,z0,z0+2.15)
    arched_wall(sm,side_room_w,yy,.24,z0,ztop,[q],'W04_LimeWarm')
    masonry_arch(tm,q[0],yy+.13,q[2],q[3],q[1]/2,.105,.17,13)
    for target,src in ((sh,sm),(tr,tm)):merge(target,src,lambda p:(p[0]+side*side_room_c,p[1],p[2]))
    qq=opening(q[0]+side*side_room_c,q[1],q[2],q[3]);interior.append({'axis':'Y','side':1,'surface_m':yy+.12,'opening':qq,'level':i,'kind':'interior cross room door'})
 # Interior real floor slabs and two distinct stair systems. Central bifurcated public stairs, rear service dogleg.
 xb=(-11.52,11.52);yb=(-9.52,9.52);cut_floor(fl,xb,yb,FLOORS[0],[],STONE,.24)
 holes_all=[]
 for i,N in enumerate([30,28]):
  delta=FLOORS[i+1]-FLOORS[i];hole=split_stair(fl,guard,FLOORS[i],delta,N);serv=dogleg(fl,guard,8.90,-8.08,FLOORS[i],delta,28)
  hh=[hole,serv];holes_all.append(hh);cut_floor(fl,xb,yb,FLOORS[i+1],hh,'W04_Oak',.20)
  z=FLOORS[i+1];a,d,l,r=hole
  railing(guard,(a,l),(d,l),z);railing(guard,(a,l),(a,r),z);railing(guard,(d,l),(d,r),z)
  railing(guard,(-1.62,r),(1.62,r),z) # center lower flight protected; two return landings stay open
  a,d,l,r=serv;railing(guard,(a,l),(a,r),z);railing(guard,(d,l),(d,r),z);railing(guard,(a,r),(d,r),z);railing(guard,(a,l),((a+d)/2-.10,l),z)
 # Actual balcony floor within facade line. Gallery and doors thresholds shallow.
 fl.box(STONE,(0,9.76,FLOORS[1]-.10),(14.16,.48,.20))
 for x in(-4.45,0,4.45):fl.plate(STONE,(x,9.76,.10),(3.66,.48,.20),.018)
 # Rear service threshold inside main envelope. Separate approach fit after terrain survey.
 fl.plate(STONE,(8.7,-9.76,.10),(1.60,.48,.20),.018)
 manor_roof(ro,att,attg,rng)
 data=[(sh,'Shell'),(tr,'Trim'),(gl,'Glass'),(ro,'Roof'),(fl,'FloorsStairs'),(guard,'Guards'),(att,'AtticDecor'),(attg,'AtticGlass')]
 obs=[m.obj(ID+'_'+k,(0,0,0),c)for m,k in data]+doors
 meta={'name':ID,'structural_footprint_m':[24,20],'origin_m':[0,0,0],'front_source_axis':'+Y','floor_levels_m':FLOORS,'eave_m':EAVE,'gallery_depth_m':3.04,'three_open_loggia_bays_clear_m':[3.65,2.65],'main_entry_clear_m':[3.18,2.77],'balcony_entry_clear_m':[1.98,2.33],'rear_service_door_clear_m':[1.30,2.33],'wing_connection_interfaces':[{'source_plane_x_m':s*12,'source_y_m':-1.4,'floor_levels_m':FLOORS[:2],'clear_width_m':1.72,'clear_height_rect_m':2.41,'connection_requires_independently_verified_wing_door_clearance':True}for s in(-1,1)],'stairs':{'split_stairs_width_m':3.1,'return_width_m':1.60,'tread_m':.32,'risers':[30,28],'service_tread_m':.31,'service_risers':[28,28],'floor_holes':holes_all},'roof_attic':'separate decorative lantern and dormers, no access/collision claim','apertures':ap,'interior_room_apertures':interior,'interior_room_layout':'central ceremony spine and independent side salons, archive/private rooms, service staircase; unfurnished','scope':'staged source candidate; no export/UE/map fit proof'}
 return obs,meta
def main():
 h.init();b.context.preferences.filepaths.save_version=0
 obs,meta=build();records=[]
 for ob in obs:
  h.align_wood_uv(ob);b.ops.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
  pivot=ob.location.copy();ob.location=(0,0,0);b.context.view_layer.update();f=ROOT/(ob.name+'.fbx')
  b.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
  bb=[[float(fx(v.co[i]for v in ob.data.vertices))for i in range(3)]for fx in (min,max)]
  ob.location=pivot;records.append(dict(name=ob.name,file=f.name,pivot_source_m=list(pivot),bounds_local_m=bb,materials=[q.name for q in ob.data.materials],vertices=len(ob.data.vertices),polygons=len(ob.data.polygons)))
 meta['parts']=records;(ROOT/'manifest.json').write_text(json.dumps(meta,indent=2));b.ops.wm.save_as_mainfile(filepath=str(ROOT/'ManorCentralPavilion_Candidate.blend'),compress=True)
 print('MANOR CENTRAL SOURCE EXPORT DONE; NO RENDER',flush=True)
if __name__=='__main__':main()




