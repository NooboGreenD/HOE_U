"""Independent right hand standard turnout (logical X,Y,Z metres). Blender source Y=-logical Y."""
import sys,math,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
root=Path(__file__).parent
sys.path.insert(0,str(root.parent))
from build_core import *
reset();c=col('10 Turnout rigid parts')
R=150.;g=.7525;angle=math.radians(10);L=R*math.sin(angle);toe=3.5;heel=12.;yaw=math.asin(.12/(heel-toe))
froglo=19.75;froghi=22.75
cross=[(-.075,.100),(.075,.100),(.075,.112),(.064,.119),(.029,.125),(.014,.138),(.009,.151),(.009,.224),(.022,.238),(.035,.249),(.035,.280),(-.035,.280),(-.035,.249),(-.022,.238),(-.009,.224),(-.009,.151),(-.014,.138),(-.029,.125),(-.064,.119),(-.075,.112)]
def yy(x,s):return R-math.sqrt((R-s*g)**2-x*x)
def theta(x,s):return math.asin(x/(R-s*g))
def endx(s):return (R-s*g)*math.sin(angle)
def rotate_xy(x,y,p,a):
 dx=x-p[0];dy=y-p[1];return p[0]+dx*math.cos(a)-dy*math.sin(a),p[1]+dx*math.sin(a)+dy*math.cos(a)
def geom_rail(m,x0,x1,yfun,hfun=None,scale=lambda x:1.,step=.15,pivot=None,rot=0,terminal=False,zoff=0):
 n=len(cross);N=math.ceil((x1-x0)/step)
 v=[]
 for i in range(N+1):
  x=x0+(x1-x0)*i/N;y=yfun(x)
  h=0 if hfun is None else hfun(x)
  # Internal stations use common vertical X planes; external branch end exact normal.
  h=(h if terminal and i==N else 0)
  for dy,z in cross:
   dy=dy*scale(x)
   a=x-math.sin(h)*dy;b=y+math.cos(h)*dy
   if pivot:a,b=rotate_xy(a,b,pivot,rot)
   v.append((a,b,z+zoff))
 f=[];mat=[]
 for i in range(N):
  for j in range(n):
   k=(j+1)%n;z0=cross[j][1];z1=cross[k][1]
   f.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
   mat.append('Steel' if min(z0,z1)>=.249 and max(z0,z1)>=.28 else ('BlackIron' if max(z0,z1)<.139 else 'IronOxide'))
 f.extend([tuple(reversed(range(n))),tuple(range(N*n,(N+1)*n))]);mat+=['IronOxide']*2
 k=len(m.v);m.v.extend(v);m.f.extend([tuple(i+k for i in p)for p in f]);m.m.extend(mat);m.s.extend([False]*len(f))
def reflect(mesh):
 mesh.v=[(x,-y,z) for x,y,z in mesh.v];mesh.f=[tuple(reversed(f)) for f in mesh.f]
def obj(mesh,name,p=(0,0,0)):
 reflect(mesh);return mesh.obj(name,(p[0],-p[1],p[2]),c)
parts=[]
fixed=Mesh()
# Continuous outside stock rails. Positive curved stock begins exactly on common stem.
geom_rail(fixed,0,L,lambda x:-g)
geom_rail(fixed,0,endx(1),lambda x:yy(x,1),lambda x:theta(x,1),terminal=True)
# Closure rails flank the cast common crossing. At heels, exact matching cross sections.
geom_rail(fixed,heel,froglo,lambda x:g)
geom_rail(fixed,froghi,L,lambda x:g)
geom_rail(fixed,heel,froglo,lambda x:yy(x,-1))
geom_rail(fixed,froghi,endx(-1),lambda x:yy(x,-1),lambda x:theta(x,-1),terminal=True)
parts.append(obj(fixed,'SM_StdTurnout_StockClosure'))
# Pivot at respective heel; branch blade is exported in straight-selected pose, inverse of deployed position.
Ps=(heel,g,0); Pd=(heel,yy(heel,-1),0)
def taper(x):return min(1.,.045+.955*(x-toe)/2.15)
sb=Mesh();geom_rail(sb,toe,heel,lambda x:g,scale=taper,step=.10)
db=Mesh();geom_rail(db,toe,heel,lambda x:yy(x,-1),scale=taper,step=.10,pivot=Pd,rot=-yaw)
parts.append(obj(sb,'SM_StdTurnout_BladeStraight',Ps));parts.append(obj(db,'SM_StdTurnout_BladeDiverge',Pd))
# Cast frog: railhead union with two flange-groove strips removed. One cast metal head, no overlapping rail duplicates.
# Use 0.045m flangeway around the actual innermost 0.077m offset from tread center.
def union(intervals):
 out=[]
 for a,b in sorted(intervals):
  if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(out[-1][1],b))
  else:out.append((a,b))
 return out
def subtract(intervals,sub):
 for a,b in sub:
  out=[]
  for l,r in intervals:
   if b<=l or a>=r:out.append((l,r));continue
   if l<a:out.append((l,a))
   if b<r:out.append((b,r))
  intervals=out
 return intervals
def frog_head(x):
 y=yy(x,-1)
 gro=[(g-.077-.024,g-.077+.024),(y+.077-.024,y+.077+.024)]
 return subtract(union([(g-.035,g+.035),(y-.035,y+.035)]),gro)
frog=Mesh()
# One common cast head discretized into 1.5cm strips. Adjacent strip boundaries meet, never overlap area.
N=math.ceil((froghi-froglo)/.015)
for j in range(N):
 a=froglo+(froghi-froglo)*j/N;b=froglo+(froghi-froglo)*(j+1)/N;x=(a+b)/2
 for l,r in frog_head(x):
  if r-l>.00015:frog.box('Steel',(x,(l+r)/2,.258),(b-a,r-l,.044))
 # Supporting recessed cast web/base (below flange sweep), merging only on crossing throat.
 for l,r in union([(g-.075,g+.075),(yy(x,-1)-.075,yy(x,-1)+.075)]):
  frog.box('IronOxide',(x,(l+r)/2,.169),(b-a,r-l,.138))
parts.append(obj(frog,'SM_StdTurnout_CastFrog'))
# Separate check rails run inside opposing rails, lower than railhead.
checks=Mesh()
geom_rail(checks,19.1,23.5,lambda x:-g+.118,scale=lambda x:min(1.,.35+min(x-19.1,23.5-x)/.45),zoff=-.022)
geom_rail(checks,19.1,23.5,lambda x:yy(x,1)-.118,scale=lambda x:min(1.,.35+min(x-19.1,23.5-x)/.45),zoff=-.022)
# Support onto chairs from .10 ground top.
for x in np.arange(19.25,23.5,.65):
 for y in (-g+.118,yy(x,1)-.118):checks.box('BlackIron',(float(x),y,.101),(.17,.14,.045))
parts.append(obj(checks,'SM_StdTurnout_CheckRails'))
# Turnout timber ties, age material and realistic chairs. No floating rail at toes/crossing.
ties=Mesh();chairs=Mesh()
for x in np.arange(.18,L-.15,.65):
 x=float(x);outerlo=-g-0.5475;outerhi=yy(x,1)+.5475
 ties.plate('WoodDark',(x,(outerlo+outerhi)/2,.05),(.25,outerhi-outerlo,.10),.018)
 fixedys=[-g,yy(x,1)]
 if x>=heel:fixedys.extend([g,yy(x,-1)])
 if toe-.2<=x<=heel+.2:
  for y in [g,yy(x,-1)]:chairs.plate('BlackIron',(x,y,.104),(.23,.36,.008),.018)
 for y in sorted(set(fixedys)):
  chairs.plate('IronOxide',(x,y,.104),(.21,.22,.008),.018)
  for s in (-1,1):
   # no clip on moving blade side near stock (flat gliding plate instead).
   if x<heel and ((y<0 and s==1)or(y>0 and s==-1)):continue
   if froglo-.25<x<froghi+.25 and abs(y-g)<.35:continue
   chairs.plate('BlackIron',(x,y+s*.088,.123),(.14,.028,.030),.006)
   for dx in (-.064,.064):chairs.rivet('Steel',(x+dx,y+s*.095,.139),(0,0,1),.012,.01,8)
parts.append(obj(ties,'SM_StdTurnout_LongSleepers'));parts.append(obj(chairs,'SM_StdTurnout_Chairs'))
# Lever stand bolted to a dedicated wide tie; moving handle rotates about logical X (Blender same X).
leverpos=(4.15,2.1,.38)
stand=Mesh();stand.plate('WoodDark',(4.15,1.65,.05),(.26,2.15,.10),.018)
stand.plate('BlackIron',(4.15,2.1,.13),(.44,.55,.06),.04)
for x in (4.02,4.28):
 stand.plate('IronOxide',(x,2.1,.265),(.10,.24,.28),.012)
 stand.tube('Steel',(x-.06,2.1,.38),(x+.06,2.1,.38),.052,n=16)
 for y in (1.90,2.30):stand.rivet('Steel',(x,y,.16),(0,0,1),.025,.015,8)
parts.append(obj(stand,'SM_StdTurnout_LeverStand'))
lever=Mesh()
lever.tube('Steel',(4.15,2.1,.38),(4.15,2.1,.99),.028,n=12)
lever.tube('BlackIron',(4.05,2.1,.99),(4.25,2.1,.99),.038,n=14)
lever.tube('Brass',(4.15,2.1,.40),(4.15,2.1,.28),.047,n=14)
parts.append(obj(lever,'SM_StdTurnout_Lever',leverpos))
# Stretcher at x4.15, connects feet below flange and carries long actuator to stand.
bar=Mesh();barpivot=(4.15,0,.0)
bar.plate('Steel',(4.15,.65,.176),(.065,2.80,.028),.009)
for y in (g,yy(4.15,-1)+.11):
 bar.plate('IronOxide',(4.15,y,.198),(.14,.115,.032),.009)
 bar.rivet('Steel',(4.15,y,.215),(0,0,1),.025,.009,10)
parts.append(obj(bar,'SM_StdTurnout_Stretcher',barpivot))
# Blade tips move toward logical -Y. Y reflection = Blender negative yaw, positive Y translation.
man=dict(role='Right hand standard gauge turnout',coordinate_contract='Unreal logical X,+Y diverges,Z up. Blender source Y=-logical Y; import existing profile convention yaw +90 as other rolling stock.',datum='Ground z0, sleeper top .10, railhead z.28',rail_top_z_m=.28,head_width_m=.07,foot_width_m=.15,gauge_inner_m=1.435,stem=[0,0,0],straight_exit=[L,0,0],straight_heading_deg=0,branch_exit=[L,R*(1-math.cos(angle)),0],branch_heading_deg=10,branch_radius_m=R,branch_length_m=R*angle,branch_exit_railheads_logical_m=[[endx(s),yy(endx(s),s),.28] for s in (-1,1)],straight_exit_railheads_logical_m=[[L,s*g,.28]for s in(-1,1)],toe_x_m=toe,heel_x_m=heel,frog_crossing_range_x_m=[froglo,froghi],frog_nominal_flange_groove_width_m=.048,check_clear_gap_head_m=.048,lever_interact_logical_m=[4.15,2.55,.1],poses={
'SM_StdTurnout_BladeStraight':{'pivot_logical_m':Ps,'straight_yaw_deg':0,'diverge_yaw_deg':math.degrees(yaw)},
'SM_StdTurnout_BladeDiverge':{'pivot_logical_m':Pd,'straight_yaw_deg':0,'diverge_yaw_deg':math.degrees(yaw)},
'SM_StdTurnout_Lever':{'pivot_logical_m':leverpos,'straight_roll_deg':-30,'diverge_roll_deg':30},
'SM_StdTurnout_Stretcher':{'pivot_logical_m':barpivot,'straight_translation_m':[0,0,0],'diverge_translation_m':[0,-(heel-4.15)*math.sin(yaw),0]}},
notes=['Fixed stock/closure excludes moving rails and frog region','Cast common crossing models 48 mm flange channels via union-minus grooves; wheel tread gap sampled in verification','Check rails top .258, 22mm below running top','Lever visual uses roll; stretcher has local translation; blade yaw positive logical corresponds negative source Z rotation','No UE/physics/collision authoring here'])
dest=export_modules('StandardTurnout',parts,man)
m=json.loads((dest/'manifest.json').read_text());m.update(rail_top_z_m=.28,gauge_inner_m=1.435)
m.pop('coupler_z_m',None)
for p in m['parts']:p['pivot_blender_m']=p['pivot_m'];p['pivot_logical_m']=[p['pivot_m'][0],-p['pivot_m'][1],p['pivot_m'][2]]
(dest/'manifest.json').write_text(json.dumps(m,indent=2))
# Verification actual Blender geometry, selected tread sampling (head contact within actual 128mm tread).
def apply_pose(div):
 for o in parts:
  o.rotation_euler=(0,0,0)
  if 'Blade' in o.name:o.rotation_euler.z=-yaw if div else 0
  if o.name.endswith('_Lever'):o.rotation_euler.x=math.radians(-30 if div else 30)
  if o.name.endswith('_Stretcher'):o.location.y=(heel-4.15)*math.sin(yaw) if div else 0
 bpy.context.view_layer.update()
def bvh(objs):
 vv=[];ff=[]
 for o in objs:
  k=len(vv);vv.extend(o.matrix_world@v.co for v in o.data.vertices);ff.extend(tuple(k+i for i in p.vertices)for p in o.data.polygons)
 return BVHTree.FromPolygons(vv,ff)
def ray(t,x,y):
 p=t.ray_cast((x,-y,.5),(0,0,-1))[0];return None if p is None else p.z
report={}
for div in (False,True):
 apply_pose(div);tree=bvh(parts[:4]);rows=[]
 for side in (-1,1):
  missing=[];exact_miss=[];xmax=endx(side) if div else L
  for x in np.linspace(.001,xmax-.001,math.ceil(xmax/.02)):
   x=float(x);y=yy(x,side) if div else side*g
   z=ray(tree,x,y)
   if z is None or abs(z-.28)>.0005:exact_miss.append(x)
   # tread support contact within ±.060m, sampling 1cm.
   if not any((q:=ray(tree,x,y+dy)) is not None and abs(q-.28)<.0005 for dy in np.linspace(-.06,.06,13)):missing.append(x)
  def spans(a):
   out=[]
   for x in a:
    if out and x-out[-1][-1]<.04:out[-1].append(x)
    else:out.append([x])
   return [[round(q[0],4),round(q[-1],4),len(q)]for q in out]
  rows.append(dict(side=side,center_head_gap_spans=spans(exact_miss),full_tread_gap_spans=spans(missing),samples=math.ceil(xmax/.02)))
 report['diverge' if div else 'straight']=rows
(dest/'verification_tread.json').write_text(json.dumps(report,indent=2))
apply_pose(False)
cam=stage_scene(29,rail=False)
floor=bpy.data.objects['STUDIO_FLOOR'];floor.location=(13,-.7,.32)
for o in bpy.data.objects:
 if o.type=='LIGHT':o.location.x+=13
s=bpy.context.scene
# Additional high sunlight for legible rail details.
ld=bpy.data.lights.new('High daylight','SUN');ld.energy=2.2;ld.angle=.18;light=bpy.data.objects.new('High daylight',ld);s.collection.objects.link(light);light.rotation_euler=(.5,-.35,-.3)
save_scene(dest,'StandardTurnout')
def render(name,size,pos,target,scale):
 s.render.resolution_x,s.render.resolution_y=size;setcam(cam,pos,target,scale);s.render.filepath=str(dest/(name+'.png'));bpy.ops.render.render(write_still=True)
render('straight_overview',(1400,680),(10,-21,23),(13,-.8,.1),28)
render('straight_points',(1050,760),(4.4,-5,4.7),(4.4,-.3,.18),4.4)
apply_pose(True)
render('diverge_overview',(1400,680),(10,-21,23),(13,-.8,.1),28)
render('diverge_points',(1050,760),(4.4,-5,4.7),(4.4,-.3,.18),4.4)
render('frog_detail',(1100,820),(21,-4,4.4),(21,-.7,.2),4.6)
print('BUILD PASS',flush=True)
