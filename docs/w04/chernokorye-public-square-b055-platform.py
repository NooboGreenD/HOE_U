"""Frozen-grid mini-square exact contour plane and retained soil pockets. No UE mutation."""
import json,math,pathlib,hashlib
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');P=D/'lower_posad_stage2_candidate_survey.json';data=json.load(open(P));assert data['missing_terrain']==data['missing_top']==0 and data['pilot_overlap_max_error_cm']==0
G={(v['x'],v['y']):v for v in data['coarse_2m_targeted_1m']};assert len(G)==7219
reserve=json.load(open(R/'chernokorye-public-square-b055.json'));assert reserve['footprint_m']==[10.,6.];X,Y=reserve['pilot_center'];t=math.radians(135);c,s=math.cos(t),math.sin(t)
def pos(x,y):return X+x*c-y*s,Y+x*s+y*c
def H(x,y):
 for pitch in(1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i,j+pitch),(i+pitch,j+pitch)]
  if all(k in G for k in keys):
   a=(x-i)/pitch;b=(y-j)/pitch;wg=((1-a)*(1-b),a*(1-b),(1-a)*b,a*b);assert all(G[k]['top']['actor']=='Landscape' or G[k]['top']['z']-G[k]['terrain']['z']<.05 for k,w in zip(keys,wg)if w>1e-8),(x,y);return sum(w*G[k]['terrain']['z']for k,w in zip(keys,wg))
 raise ValueError((x,y))
def ground(x,y):return H(*pos(x,y))
# Longitudinal plane follows actual contour (~1.1%); 1.5% crossfall. High edge min .06 above ground, no cut.
long=.0125;cross=.015;xs=[-5+i*.25 for i in range(41)];datum=max(ground(x,1.55)-long*x-cross*1.55 for x in xs)+.065
def top(x,y):return datum+long*x+cross*y
# Lower side bench pads flush with central strip edge: 2.8 x1.45 each, no full-width fill over unneeded soil.
# Tree pockets remain natural soil, outside clear central path; raised tree bands only small dry-set stone edging, not platform.
segments=[]
def cell(kind,x0,x1,y0,y1,fn):
 pts=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];zz=[fn(*q)for q in pts];g=[ground(x,y)for x in(x0,(x0+x1)/2,x1)for y in(y0,(y0+y1)/2,y1)];clear=[fn(x,y)-ground(x,y)for x in(x0,(x0+x1)/2,x1)for y in(y0,(y0+y1)/2,y1)];assert min(clear)>=.035;avg=sum(clear)/len(clear);segments.append(dict(kind=kind,rect_local=[x0,x1,y0,y1],top_z=zz,corners_pilot=[pos(*q)for q in pts],ground_min=min(g),ground_max=max(g),min_clearance=min(clear),max_fill=max(clear),fill_m3=avg*(x1-x0)*(y1-y0)))
for i in range(20):cell('central_paver',-5+i*.5,-4.5+i*.5,-1.55,1.55,top)
for center in(-3.3,3.3):
 for i in range(7):cell('bench_pad',center-1.4+i*.4,center-1+i*.4,-3.,-1.55,lambda x,y:top(x,-1.55)+.012*(y+1.55))
props=[]
for x in(-3.3,3.3):
 y=-2.32;props.append(dict(kind='bench',asset='/Game/HOE/World/West/Ashwood/SM_W05_Bench',source_proof='build_w05_courts.py bench: Y long2.27m, Xdepth~.60m, legs minimum Z−.125m; actual mesh UE bounds required',square_xy=[x,y],pilot_xy=pos(x,y),yaw_world_deg=reserve['yaw_world_deg']+90,top_z=top(x,-1.55)+.012*(y+1.55),measured_max_long_m=2.40,measured_max_depth_m=.80,require_unit_scale=True,face='towards central aisle',embed_base_m=.0))
for x in(-3.6,3.6):
 y=2.3;props.append(dict(kind='tree',asset='/Game/HOE/World/West/Ashwood/SM_W05_Sapling',source_proof='build_west_nature.py base.larch(71,420,6,9,.08), trunk local ground0 with −60cm root, crown radial .135*420*1.1=.624m maximum',square_xy=[x,y],pilot_xy=pos(x,y),yaw_world_deg=reserve['yaw_world_deg']+(18 if x<0 else -23),soil_z=ground(x,y),pocket_radius_m=.60,measured_max_radius_m=.70,require_unit_scale=True,source_root_datum_m=0.0,collision='NoCollision tree mesh; root pocket border outside public path only'))
# Exact 1.8m future link corridors reserved, no construction until actual guild entrance and road endpoints become present; link from long center-axis end.
links=[]
for kind,local_endpoint,points in [('GuildEntrance',(-5.,0.),[pos(-5,0),(-32.,-44.2),(-33.2,-45.0)]),('HauliersWalk',(5.,0.),[pos(5,0),(-38.5,-32.2),(-38.,-26.)])]:
 zz=[H(*q)for q in points];length=sum(math.dist(a,b)for a,b in zip(points,points[1:]));grades=[abs(B-A)/math.dist(a,b)*100 for A,B,a,b in zip(zz,zz[1:],points,points[1:])];links.append(dict(kind=kind,width_m=1.8,points_pilot_m=points,ground_z=zz,center_platform_z=top(*local_endpoint),length_m=length,max_sampled_chord_grade_pct=max(grades),status='RESERVE_ONLY_REQUIRE_ACTUAL_INSTITUTION_ENTRY_AND_ROAD'))
rail=json.load(open(R/'chernokorye-stage2-rail-exclusion-v2.json'));sep=rail['per_area']['MiniPublicSquare_B055'];assert min(sep.values())>100
out=dict(status='MINI_PUBLIC_SQUARE_ACTUAL_GRID_PLATFORM_PLAN_NO_PLACEMENT',survey_sha256=hashlib.sha256(P.read_bytes()).hexdigest().upper(),institution='B055 future guild/public hall; require actual established entrance and road before placement',center_pilot=reserve['pilot_center'],yaw_world=reserve['yaw_world_deg'],footprint_m=[10.,6.],central_clear_width_m=3.1,central_crossfall_pct=cross*100,longitudinal_grade_pct=long*100,central_datum_z=datum,segments=segments,props=props,links=links,rail_offline_minimums_m=sep,fill_m3=sum(q['fill_m3']for q in segments),max_fill_m=max(q['max_fill']for q in segments),min_clearance_m=min(q['min_clearance']for q in segments),untouched_soil_area_m2=60-(10*3.1+2*2.8*1.45),notes='Central contour plane + two localized flush bench pads, not a 10×6 solid cube. Retaining stone apron segments; guard only exposed perimeter drop >.45m, no guard crossing aisle or links. Natural soil pockets around saplings, no random grass. No tree resizing or seat scale; actual mesh bounds required. Bench facing aisle, front area extends into public strip only when occupied by player, structure remains outside. Future link corridors not authorized for construction by this plan.')
with open(R/'chernokorye-public-square-b055-platform.json','x',encoding='utf8')as f:json.dump(out,f,indent=2)
print('platform fill',out['fill_m3'],'max fill',out['max_fill_m'],'min coverage',out['min_clearance_m'],'untouched soil',out['untouched_soil_area_m2'],'links',links)
