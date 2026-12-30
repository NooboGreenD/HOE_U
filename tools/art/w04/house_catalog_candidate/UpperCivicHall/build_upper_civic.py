"""Staged source only. Independent W04 civic hall, no map writes. CPU export only with coordinator slot."""
import bpy as b, math, random, json, sys
from pathlib import Path
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parent/'VariedPosadKit'))
sys.path.insert(0,str(ROOT.parent/'DenseRowKit'))
import build_dense_houses as h
from build_core import Mesh,col
from build_varied_posad import merge,roof_plane,lamp
NAME='SM_W04_UpperCivicHall_U1'
W,D=23.6,22.0
FRONT=11.0
PUBLIC_WALL=7.60
FLOORS=[.20,4.65,8.60]
EAVE=12.52
STONE='W04_Ashlar'; OAK='W04_OakDark'; IRON='W04_Iron'; COPPER='W04_Copper'
# Each aperture (x center,width, bottom,spring radius) has actual void to its semicircular crown.
def opening(x,w,bottom,spring):return (x,w,bottom,spring)
def shape_top(O,x):
 c,w,b,s=O;r=w/2
 return s+math.sqrt(max(0,r*r-(x-c)**2))
def prism_strip(m,x0,x1,y,depth,z0,z1,t0,t1,mat):
 if max(t0-z0,t1-z1)<=1e-6:return
 a=[(x0,y-depth/2,z0),(x1,y-depth/2,z1),(x1,y-depth/2,t1),(x0,y-depth/2,t0)]
 m.add(a+[(x,ly+depth,z)for x,ly,z in a],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],mat)
def arched_wall(m,width,y,depth,zbase,zend,holes,mat=STONE):
 # Exact shared sectional vertices on arch; no closed facade box behind.
 pts={-width/2,width/2}
 for x,w,bot,s in holes:
  assert -width/2<x-w/2 and x+w/2<width/2 and zbase<=bot and s+w/2<zend+1e-7
  for i in range(25):pts.add(x-w/2*math.cos(math.pi*i/24))
 xs=sorted(pts)
 for a,d in zip(xs,xs[1:]):
  mid=(a+d)*.5;active=sorted([q for q in holes if q[0]-q[1]/2+1e-8<mid<q[0]+q[1]/2-1e-8],key=lambda q:q[2])
  za=zd=zbase
  for q in active:
   bot=q[2];prism_strip(m,a,d,y,depth,za,zd,bot,bot,mat)
   za,zd=shape_top(q,a),shape_top(q,d)
  prism_strip(m,a,d,y,depth,za,zd,zend,zend,mat)
def masonry_arch(m,x,y,bottom,spring,r,thick=.24,depth=.46,n=19,side=1):
 # True wedge blocks, cut grooves at each radial joint. Arch face surrounding clear opening.
 for i in range(n):
  a=i*math.pi/n+.007;d=(i+1)*math.pi/n-.007
  vv=[(x+rr*math.cos(t),y+yyy,spring+rr*math.sin(t))for yyy in (-depth/2,depth/2)for rr,t in ((r,a),(r+thick,a),(r+thick,d),(r,d))]
  m.add(vv,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],STONE)
 for s in (-1,1):
  X=x+s*(r+thick/2);N=math.ceil((spring-bottom)/.34)
  for i in range(N):
   dz=(spring-bottom)/N;m.plate(STONE,(X,y,bottom+(i+.5)*dz),(thick,depth,dz-.006),min(.022,thick*.1))
 # Slightly projecting keystone, not intruding below inner arch.
 m.plate(STONE,(x,y+side*.04,spring+r+thick*.48),(.27,depth+.045,thick*.78),.018)
def glass_arch(m,g,x,y,bottom,spring,w,side):
 r=w/2;rw=r-.075
 # Deep lower panes plus semicircular fan glazing, frame fully peripheral.
 masonry_arch(m,x,y+side*.06,bottom,spring,r,.15,.28,13,side)
 for s in (-1,1):m.box(OAK,(x+s*(r-.04),y,(bottom+spring)/2),(.08,.14,spring-bottom))
 m.box(OAK,(x,y,bottom+.045),(w,.14,.09));m.box(OAK,(x,y,spring),(w,.14,.075));m.box(OAK,(x,y,(bottom+spring)/2),(.065,.13,spring-bottom))
 for t in (bottom+(spring-bottom)/3,bottom+2*(spring-bottom)/3):
  m.box(OAK,(x,y,t),(w-.10,.12,.045))
 g.box('W04_Glass',(x,y-side*.04,(bottom+spring)/2),(w-.13,.024,spring-bottom-.095))
 # Semi-circle glazing: individual flat fan segments behind arch frame.
 N=20;vs=[(x,y-side*.04,spring)]
 vs.extend((x+rw*math.cos(math.pi*i/N),y-side*.04,spring+rw*math.sin(math.pi*i/N))for i in range(N+1))
 g.add(vs,[(0,i+1,i+2)for i in range(N)],'W04_Glass')
 for i in (0,1,2,3,4):
  a=math.pi*i/4;m.beam(OAK,(x,y,spring),(x+rw*math.cos(a),y,spring+rw*math.sin(a)),.044,.05)
 for i in range(18):
  a=math.pi*i/18;d=math.pi*(i+1)/18
  m.beam(OAK,(x+rw*math.cos(a),y,spring+rw*math.sin(a)),(x+rw*math.cos(d),y,spring+rw*math.sin(d)),.07,.08)
 m.plate(STONE,(x,y+side*.11,bottom-.045),(w+.40,.46,.115),.026)
def pilaster(m,x,y,z0,z1,w=.46,depth=.32):
 m.plate(STONE,(x,y,z0+.09),(w+.18,depth+.16,.18),.025)
 m.box(STONE,(x,y,(z0+z1)/2),(w,depth,z1-z0-.22))
 m.plate(STONE,(x,y,z1-.13),(w+.14,depth+.11,.12),.018)
 m.plate(STONE,(x,y,z1-.025),(w+.26,depth+.19,.09),.021)
 # Vertical flat inset ribs and cap carving restrained, not crenellated fortification.
 for sx in (-1,1):
  m.box(STONE,(x+sx*w*.30,y+.016,(z0+z1)/2),(.045,depth+.035,z1-z0-.48))
def cut_floor(m,xb,yb,z,holes,mat=OAK,thick=.25):
 xs=sorted({xb[0],xb[1],*[a for q in holes for a in q[:2]]})
 ys=sorted({yb[0],yb[1],*[a for q in holes for a in q[2:]]})
 for a,b1 in zip(xs,xs[1:]):
  for c,d in zip(ys,ys[1:]):
   x,y=(a+b1)/2,(c+d)/2
   if any(x0<x<x1 and y0<y<y1 for x0,x1,y0,y1 in holes):continue
   m.box(mat,(x,y,z-thick/2),(b1-a,d-c,thick))
def dogleg(m,rail,x,y,z,delta,N=28):
 # 1.52m wide flights, 0.31m treads, two equal runs and continuous 1.60m landing.
 assert N%2==0;steps=N//2;run=steps*.31;rise=delta/N
 assert rise<=.175 and rise>=.13
 left=x-.86;right=x+.86;width=1.5;end=y+run
 for i in range(steps):
  a=y+(i+.5)*.31;top=z+(i+1)*rise
  m.plate(STONE,(left,a,top-.10),(width,.31,.20),.018)
  b1=end-(i+.5)*.31;top=z+(i+steps+1)*rise
  m.plate(STONE,(right,b1,top-.10),(width,.31,.20),.018)
 for cx,run_end,low,high in [(left,end,z,z+delta/2),(right,y,z+delta/2,z+delta)]:
  sy=y if cx==left else end
  for s in (-1,1):
   xx=cx+s*.65;m.beam(STONE,(xx,sy,low-.14),(xx,run_end,high-.14),.21,.26)
   rail.beam(IRON,(xx,sy,low+.95),(xx,run_end,high+.95),.038,.052)
   for j in (0,4,8,12,14):rail.box(IRON,(xx,sy+(run_end-sy)*j/14,low+(high-low)*j/14+.475),(.038,.038,.95))
 m.box(STONE,(x,end+.80,z+delta/2-.13),(3.44,1.60,.26))
 rail.box(IRON,(x,end+1.53,z+delta/2+.92),(3.44,.05,.06))
 for k in (-1.6,-.8,0,.8,1.6):rail.box(IRON,(x+k,end+1.53,z+delta/2+.46),(.045,.045,.92))
 return (x-1.79,x+1.79,y-.045,end+1.62)
def roof(m,rng):
 # Low central slate ridge and two taller end mansards; differentiated silhouette and real tiles.
 H=EAVE;C=7.25
 for s in (-1,1):
  roof_plane(m,(-C,s*11.22,H),(C,s*11.22,H),(C,0,H+3.45),(-C,0,H+3.45),38,46,rng,'W04_Slate')
 m.tube(STONE,(-C,0,H+3.51),(C,0,H+3.51),.105,n=18)
 for sn in (-1,1):
  x=sn*9.52;a=x-2.52;d=x+2.52;ya=-11.26;yd=11.26
  # Mansard hips: broad shallow lower faces, steep upper roof, short ridge, no duplicate equal-height boxes.
  outer=[(a,ya,H),(d,ya,H),(d,yd,H),(a,yd,H)]
  mid=[(a+.48,ya+.76,H+1.75),(d-.48,ya+.76,H+1.75),(d-.48,yd-.76,H+1.75),(a+.48,yd-.76,H+1.75)]
  ridge=[(x-.035,-7.60,H+4.62),(x+.035,-7.60,H+4.62),(x+.035,7.60,H+4.62),(x-.035,7.60,H+4.62)]
  for i in range(4):
   j=(i+1)%4;cols=13 if i%2==0 else 69
   roof_plane(m,outer[i],outer[j],mid[j],mid[i],8,cols,rng,'W04_Slate')
   roof_plane(m,mid[i],mid[j],ridge[j],ridge[i],12,cols,rng,'W04_Slate')
   m.beam(STONE,mid[i],mid[j],.12,.10)
  m.tube(COPPER,(x,-7.60,H+4.67),(x,7.60,H+4.67),.08,n=14)
  for yy in (-7.15,7.15):
   m.lathe(COPPER,(x,yy,H+4.65),[(0,.16),(.15,.16),(.33,.10),(.72,.04),(.89,.01)],'z',18)
 for x,y in [(-5.3,-4.2),(4.1,-3.9)]:
  m.plate(STONE,(x,y,H+3.35),(.77,.97,2.4),.065);m.plate(STONE,(x,y,H+4.55),(.96,1.14,.20),.04)
def build():
 c=col(NAME);rng=random.Random(47924);shell=Mesh();tr=Mesh();gl=Mesh();roofmesh=Mesh();fl=Mesh();guard=Mesh();doors=[]
 allholes=[]
 # Five true street arcade voids. Portico entire depth 3.4m, unblocked from pavement (apart from .20 entry rise).
 arcade=[opening(x,3.15,.20,2.85)for x in (-7.6,-3.8,0,3.8,7.6)]
 arched_wall(shell,W,FRONT-.245,.49,0,FLOORS[1],arcade)
 for q in arcade:masonry_arch(tr,q[0],FRONT-.08,q[2],q[3],q[1]/2,.31,.78,21)
 allholes.extend({'axis':'Y','side':1,'wall_y_m':FRONT,'holes':q,'aperture':'open gallery'}for q in arcade)
 # Separate inner facade, main public double door open cut with side arched windows.
 public=opening(0,2.50,.20,3.05);inner=[public]+[opening(x,2.14,.92,2.85)for x in(-7.55,-4.10,4.10,7.55)]
 arched_wall(shell,W-.78,PUBLIC_WALL,.64,0,FLOORS[1],inner)
 for q in inner:
  if q==public:masonry_arch(tr,q[0],PUBLIC_WALL+.29,q[2],q[3],q[1]/2,.25,.38,19)
  else:glass_arch(tr,gl,q[0],PUBLIC_WALL+.29,q[2],q[3],q[1],1)
 allholes.extend({'axis':'Y','side':1,'wall_y_m':PUBLIC_WALL+.32,'holes':q,'aperture':'public door'if q==public else'glass'}for q in inner)
 # Main public double leaves, hinge origins independent. Flat doors below stone arch with arched transom empty above.
 doors.append(h.door(NAME+'_DoorPublicLeft',-.625,PUBLIC_WALL+.19,.20,1.20,2.65,c))
 right=h.door(NAME+'_DoorPublicRight',.625,PUBLIC_WALL+.19,.20,1.20,2.65,c)
 for v in right.data.vertices:v.co.x-=1.20
 right.location.x+=1.20;right.data.update();doors.append(right)
 # Upper street windows: five paired tall arches, two narrower end bay windows.
 upperfront=[]
 for i,(base,sp) in enumerate([(5.36,7.10),(9.24,10.96)]):
  for x in (-9.8,-6.5,-3.25,0,3.25,6.5,9.8):
   w=1.35 if abs(x)>9 else 1.80
   upperfront.append(opening(x,w,base,sp))
 arched_wall(shell,W,FRONT-.245,.49,FLOORS[1],EAVE,upperfront)
 for q in upperfront:glass_arch(tr,gl,q[0],FRONT-.04,q[2],q[3],q[1],1)
 allholes.extend({'axis':'Y','side':1,'wall_y_m':FRONT,'holes':q,'aperture':'glass'}for q in upperfront)
 # Rear service access separate from public gallery; true accessible entry and windows.
 rearDoor=opening(8.15,1.22,.20,2.43)
 rear=[rearDoor]+[opening(x,1.74,1.10,2.70)for x in(-8.8,-5.2,-1.7,1.7,5.1)]
 for base,sp in [(5.40,7.08),(9.24,10.96)]:
  rear.extend(opening(x,1.56,base,sp)for x in(-9.1,-5.5,-1.83,1.83,5.5,9.1))
 arched_wall(shell,W,-FRONT+.245,.49,0,EAVE,rear)
 for q in rear:
  if q==rearDoor:masonry_arch(tr,q[0],-FRONT+.08,q[2],q[3],q[1]/2,.20,.30,15,-1)
  else:glass_arch(tr,gl,q[0],-FRONT+.04,q[2],q[3],q[1],-1)
 doors.append(h.door(NAME+'_DoorService',8.15,-FRONT+.16,.20,1.16,2.20,c))
 allholes.extend({'axis':'Y','side':-1,'wall_y_m':-FRONT,'holes':q,'aperture':'service door'if q==rearDoor else'glass'}for q in rear)
 # Both end elevations use actual arched openings. Side galleries show solid corner piers, not open roof boxes.
 for side in (-1,1):
  sm=Mesh();tm=Mesh();gm=Mesh();holes=[]
  for base,sp in [(1.15,2.75),(5.4,7.08),(9.24,10.96)]:
   holes.extend(opening(x,1.60,base,sp)for x in(-7.0,-3.5,0,3.5,7.0) if not(base<2 and -side*x>6))
  arched_wall(sm,D-.98,W/2-.245,.49,0,EAVE,holes)
  for q in holes:glass_arch(tm,gm,q[0],W/2-.04,q[2],q[3],q[1],1)
  for z in (4.65,8.60,12.37):
   tm.plate(STONE,(0,W/2+.025,z),(D-.98,.42,.18),.03)
  for x in (-10.0,-5.25,.25,5.25,10.0):
   for z0,z1 in zip(FLOORS,[4.49,8.43,EAVE-.23]):pilaster(tm,x,W/2+.06,z0+.07,z1,w=.37)
  xf=(lambda p:(p[1],-p[0],p[2])) if side==1 else (lambda p:(-p[1],p[0],p[2]))
  for target,src in ((shell,sm),(tr,tm),(gl,gm)):merge(target,src,xf)
  allholes.extend({'axis':'X','side':side,'wall_x_m':side*W/2,'holes':q,'aperture':'glass','mapped_local_x_to_y':-side}for q in holes)
 # Facade mouldings and defined civic order. Deep pier members stay outside the opening lanes.
 for y in (FRONT+.04,-FRONT-.04):
  for z in (4.65,8.60,12.37):
   tr.plate(STONE,(0,y,z),(W,.46,.22),.03)
   tr.box(STONE,(0,y,z+.145),(W,.38,.07))
 for x in (-11.40,-9.60,-5.70,-1.90,1.90,5.70,9.60,11.40):
  pilaster(tr,x,FRONT+.09,.24,4.53,.39 if abs(x)<10 else .53,.32)
 for x in (-11.40,-8.22,-4.88,-1.62,1.62,4.88,8.22,11.40):
  pilaster(tr,x,FRONT+.075,4.84,8.39,.36,.25)
  pilaster(tr,x,FRONT+.075,8.76,12.25,.36,.25)
 # Central civic crest plinth blank for later heraldry. Copper gutter and downspout, front gallery lamps.
 tr.plate(STONE,(0,FRONT+.18,12.05),(1.6,.24,.52),.06)
 for x in (-10.85,10.85):
  tr.tube(COPPER,(x,FRONT+.28,.23),(x,FRONT+.28,EAVE-.10),.063,n=16)
  for z in (1.2,3.1,5.0,7.0,9.2,11.3):tr.ring(IRON,(x,FRONT+.28,z),0,.072,.012,'z',16)
 for x in (-9.48,-5.7,-1.9,1.9,5.7,9.48):lamp(tr,x,FRONT+.14,2.73)
 # Gallery ground is continuous, upper floors open stair wells and landings. No roof access asserted.
 cut_floor(fl,(-W/2+.49,W/2-.49),(-D/2+.49,D/2-.49),FLOORS[0],[],STONE,.24)
 holes_all=[]
 for i in range(2):
  hh=[]
  for x in (-7.7,7.7):hh.append(dogleg(fl,guard,x,-8.28,FLOORS[i],FLOORS[i+1]-FLOORS[i],28))
  holes_all.append(hh)
  cut_floor(fl,(-W/2+.49,W/2-.49),(-D/2+.49,D/2-.49),FLOORS[i+1],hh,OAK,.20)
  z=FLOORS[i+1]
  for a,d,l,r in hh:
   for x in (a,d):
    guard.beam(IRON,(x,l,z+.98),(x,r,z+.98),.06,.06)
    for yy in (l,(l+r)/2,r):guard.box(IRON,(x,yy,z+.48),(.045,.045,.96))
   guard.beam(IRON,(a,r,z+.98),(d,r,z+.98),.06,.06)
   mid=(a+d)*.5;guard.beam(IRON,(a,l,z+.98),(mid-.10,l,z+.98),.06,.06)
   for xx in (a,mid-.10):guard.box(IRON,(xx,l,z+.48),(.045,.045,.96))
 # Low entry plinth treads and roof. Structural stair meshes separate from decorative stone.
 for x in (-7.6,-3.8,0,3.8,7.6):fl.plate(STONE,(x,FRONT+.23,.05),(3.18,.46,.10),.025)
 fl.plate(STONE,(8.15,-FRONT-.23,.05),(1.46,.46,.10),.025)
 roof(roofmesh,rng)
 data=[(shell,'Shell'),(tr,'Trim'),(gl,'Glass'),(roofmesh,'Roof'),(fl,'FloorsStairs'),(guard,'StairGuards')]
 objects=[m.obj(NAME+'_'+suffix,(0,0,0),c)for m,suffix in data]+doors
 meta={'name':NAME,'footprint_m':[W,D],'roof_eave_m':EAVE,'gallery_depth_m':FRONT-PUBLIC_WALL,'arcade_clear_m':[3.15,4.225],'floors_m':FLOORS,'public_door_clear_rect_m':[2.5,2.85],'service_entry_clear_rect_m':[1.22,2.23],'stairs':{'flights_per_stair':2,'count':2,'flight_width_m':1.5,'tread_m':.31,'risers_each_storey':28,'rise_m':[(FLOORS[i+1]-FLOORS[i])/28 for i in range(2)],'floor_holes':holes_all},'facade_openings':allholes,'origin_m':[0,0,0],'front_source_axis':'+Y','roof_silhouette':'slate center saddle and two end mansard hips, vent chimneys','scope':'source candidate; no engine placement/collision/visual proof'}
 return objects,meta
def main():
 h.init();b.context.preferences.filepaths.save_version=0;objects,meta=build();records=[]
 for ob in objects:
  h.align_wood_uv(ob);b.ops.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
  pivot=ob.location.copy();ob.location=(0,0,0);b.context.view_layer.update();f=ROOT/(ob.name+'.fbx')
  b.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
  bb=[[float(fx(v.co[i]for v in ob.data.vertices))for i in range(3)]for fx in(min,max)]
  ob.location=pivot;records.append(dict(name=ob.name,file=f.name,pivot_source_m=list(pivot),bounds_local_m=bb,materials=[q.name for q in ob.data.materials],vertices=len(ob.data.vertices),polygons=len(ob.data.polygons)))
 meta['parts']=records;(ROOT/'manifest.json').write_text(json.dumps(meta,indent=2));b.ops.wm.save_as_mainfile(filepath=str(ROOT/'UpperCivicHall_Candidate.blend'),compress=True)
 print('UPPER CIVIC SOURCE EXPORT DONE; NO RENDER',flush=True)
if __name__=='__main__':main()



