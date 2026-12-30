"""Additional whole-house reserves adjacent to actual-surveyed practical spine. Historical coarse grid only; no placement."""
import json,math,hashlib,importlib.util,bisect
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U/docs/w04');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
S=D/'ActualCorridor-20261230_042927.json';F=D/'intermediate_terrace_actual_prefit.json';A=R/'chernokorye-intermediate-public-spine-v1.json'
assert sha(S)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC' and sha(F)=='47B1F970B2BD0434DEB870DD427071511C1B4069675B0D1BAF5AACE85EF95587' and sha(A)=='9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B'
s,f,a=read(S),read(F),read(A);assert s['frame_cm_yaw']==f['frame_cm_yaw']==a['frame_cm_yaw']
modpath=R/'fit_chernokorye_intermediate_terrace_massing.py';assert sha(modpath)=='375CE48C28D78A31457FEA6392BF20F4AEE8B2C1EE96F37971E65ACE3E6FF8AE'
spec=importlib.util.spec_from_file_location('terrace',modpath);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
broad=next(q for q in s['rows']if q['name']=='BroadCorridorTerrainCurrent');BH,_=M.make_grid(broad)
# Densest actual windows first; if local occupancy is ambiguous do not bypass by falling through to broad.
grids=[(q['bounds'],M.make_grid(q)[0],q['name'])for q in s['rows']if 'bounds'in q and q is not broad]
def H(x,y):
 for B,h,n in grids:
  if B[0]<=x<=B[1] and B[2]<=y<=B[3]:return h(x,y)
 return BH(x,y)
rows=a['rows'];frame=a['frame_cm_yaw'];protected=[]
def add(name,P):protected.append((name,P))
# Wider reserved corridor around actual selected 2.4m spine. The 1.5m house frontage/setback is separate.
for i,(q,r)in enumerate(zip(rows,rows[1:])):
 if math.dist(q['center_xy'],r['center_xy'])>1e-8:
  x,y=q['center_xy'];X,Y=r['center_xy'];add('PublicSpine_'+str(i),M.rect((x+X)/2,(y+Y)/2,math.dist((x,y),(X,Y))+.10,max(q['width_m'],r['width_m'])+.6,math.degrees(math.atan2(Y-y,X-x))))
for g in f['groups']:
 if not g['lots']:continue
 add('PlannedAlley_'+g['name'],g['road']['polygon'])
 for q in g['lots']:
  add('PlannedRoof_'+q['id'],q['roof_polygon_upper_local']);W,L=q['footprint_m'];x,y=q['center_upper_local'];ang=q['yaw_upper_local_deg'];X,Y=M.pose(x,y,ang,0,-1.2);add('PlannedYard_'+q['id'],M.rect(X,Y,W+1.2,L+3.4,ang))
for q in s['rows']:
 if q['name']in('Historical_ore','Historical_supply'):
  for i,p in enumerate(M.path_polys(q['control_points'],12.)):add(q['name']+str(i),p)
 if q['name']in('IndustrialLiftAndShaftReserve','UpperCliffShelfTransition','CivicAndUpperGateApproach'):
  x0,x1,y0,y1=q['bounds'];add(q['name'],M.rect((x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0,0))
for i,(u,v)in enumerate(zip(a['freight_west_spur_reserved'],a['freight_west_spur_reserved'][1:])):
 add('FreightWestSpur'+str(i),M.rect((u[0]+v[0])/2,(u[1]+v[1])/2,math.dist(u,v)+1,8.,math.degrees(math.atan2(v[1]-u[1],v[0]-u[0]))))
S0=[q['station_m']for q in rows];bounds=broad['bounds'];codes=['E6','K11','F7','G8','H9']
def route(ss):
 i=min(len(rows)-2,max(0,bisect.bisect_right(S0,ss)-1));q,r=rows[i:i+2];t=(ss-q['station_m'])/(r['station_m']-q['station_m']);x,y=[v+t*(w-v)for v,w in zip(q['center_xy'],r['center_xy'])]
 dx,dy=r['center_xy'][0]-q['center_xy'][0],r['center_xy'][1]-q['center_xy'][1];L=math.hypot(dx,dy);return x,y,math.degrees(math.atan2(dy,dx)),q['width_m']+t*(r['width_m']-q['width_m']),q['center_screen_z']+t*(r['center_screen_z']-q['center_screen_z']),i
# Source corridor candidate stations every 3m, only where actual grid covers entire full house and backyard.
candidates=[];reject={}
for ss in (i*3. for i in range(3,int(S0[-1]/3)-2)):
 x,y,ang,roadw,roadz,i=route(ss)
 # Reject switchback corners where front door might land behind another route segment.
 if i>0 and i+2<len(rows):
  prev=route(max(0.,ss-4.))[2];nexta=route(min(S0[-1]-.01,ss+4.))[2]
  if abs((nexta-prev+180)%360-180)>30:continue
 for side in(-1,1):
  for code in codes:
   W,L=M.catalog[code]['footprint_m']
   for setback in(2.,2.8,3.8):
    cx,cy=M.pose(x,y,ang,0,side*(roadw/2+setback+L/2));yaw=ang+(180 if side>0 else 0)
    # Private rear yard and side breathing room, not house wall to wall.
    rx,ry=M.pose(cx,cy,yaw,0,-1.75);yard=M.rect(rx,ry,W+1.2,L+3.5, yaw)
    bb=M.box(yard)
    if bb[0]<bounds[0]+.2 or bb[2]>bounds[1]-.2 or bb[1]<bounds[2]+.2 or bb[3]>bounds[3]-.2:continue
    nearest=[(n,p)for n,p in protected if M.intersects(yard,p)]
    if nearest:continue
    # Ground confidence includes yard perimeter+mid points; old occupied roof in source grid conservatively blocks.
    vals=[H(*v)for v in yard]
    if any(v is None for v in vals)or max(vals)-min(vals)>3.:continue
    q=M.candidate_lot(code,cx,cy,yaw,H,bounds,[p for n,p in protected],[],frame)
    if not q or q['max_local_basement_m']>1.8:continue
    # Front door midpoint reserve approximate only; actual source portal is offset, preserve 1.4m throat.
    # Ramp or 2-step reserve if rise <=.40 and sufficient depth; reject forced cliff/stair.
    front=M.pose(cx,cy,yaw,0,L/2);edge=M.pose(x,y,ang,0,side*roadw/2);run=math.dist(front,edge);rise=q['root_screen_z']+.2-roadz
    samples=[H(*(front[0]+(edge[0]-front[0])*t,front[1]+(edge[1]-front[1])*t))for t in(.15,.35,.55,.75)]
    if any(v is None for v in samples):continue
    if abs(rise)/run>.125 and (abs(rise)>.40 or run<2.8):continue
    q.update(station_m=ss,side=side,route_center_xy=[x,y],road_screen_z=roadz,front_setback_m=setback,front_reserve={'threshold_screen_z':q['root_screen_z']+.2,'source_door_center_approx':front,'public_edge_approx':edge,'run_m':run,'rise_m':rise,'max_grade_pct_nominal':abs(rise)/run*100,'mode':'LEVEL_OR_RAMP_RESERVE'if abs(rise)/run<=.125 else'SMALL_STAIR_RESERVE_NOT_DESIGNED'},rear_yard_polygon=yard,protected_whole_envelope=yard,actual_dense_reprobe_required=True,source_grid='Broad 5m actual interpolation with denser surveyed windows prioritized; no placement approval')
    candidates.append(q)
    break
# Spread houses by path station bins and avoid dominant narrow-house repetition. Greedy choose best support, access and catalog variety.
selected=[];counts={c:0 for c in codes};bins={};remaining=candidates[:]
while remaining and len(selected)<25:
 def rank(q):
  bin=int(q['station_m']//35)
  return (bins.get(bin,0)*2.5+counts[q['catalog']]*.40+q['max_local_basement_m']*.75+q['front_reserve']['max_grade_pct_nominal']*.025+q['front_setback_m']*.10, q['station_m'],q['side'])
 q=min(remaining,key=rank);remaining.remove(q)
 if any(M.intersects(q['protected_whole_envelope'],v['protected_whole_envelope']) or M.intersects(q['roof_polygon_upper_local'],v['roof_polygon_upper_local']) for v in selected):continue
 selected.append(q);counts[q['catalog']]+=1;bin=int(q['station_m']//35);bins[bin]=bins.get(bin,0)+1
selected.sort(key=lambda q:(q['station_m'],q['side']))
for i,q in enumerate(selected):q['id']='SpineInfill_'+str(i+1).zfill(2)+'_'+q['catalog']
# Explicit bounded reprobe windows around actual candidates. 5m broad support data cannot certify a small lane or house.
windows=[]
for q in selected:
 P=q['protected_whole_envelope']+[q['front_reserve']['public_edge_approx']];b=M.box(P);windows.append({'id':q['id'],'bounds_upper_local':[b[0]-.6,b[2]+.6,b[1]-.6,b[3]+.6],'terrain_grid_pitch_m':.75,'roof_and_entrance_capsule_required':True,'actual_path_edge_reprobe_required':True})
out={'status':'BOUNDED_HISTORIC_ACTUAL_GRID_INFILL_RESERVES_NOT_PLACEMENT_READY','source_actual_survey_sha256':sha(S),'source_terrace_prefit_sha256':sha(F),'source_public_spine_sha256':sha(A),'frame_cm_yaw':frame,'source_occupied_map_sha256':s['map_sha256'],'source_actor_count':s['actor_count'],'candidate_pool_count':len(candidates),'selected_count':len(selected),'catalog_counts':counts,'station_bin_counts':bins,'lots':selected,'dense_reprobe_windows':windows,'excluded':['exact public spine strip + margin','all 27 prior roof+yard and 6 terrace pads','historical ore/supply and West freight spur','industrial lift reserve, upper cliff and civic approach'],'scope':'Historic actual coarse 5m and local 2.5m terrain grid; full whole roof/yard reserve and actual route adjacency. No current clearance, terrain support, access, or placement certification. Missing grid around y220 not inferred; future dense live reprobe needed before infill there.'}
dest=R/'chernokorye-spine-infill-reserves-v1.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('INFILL',len(candidates),len(selected),counts,bins,'SHA',sha(dest))