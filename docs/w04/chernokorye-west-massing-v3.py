"""Frozen measured parcel layout (5) after verified West T save. No UE/placement."""
import json,math,pathlib,hashlib,statistics
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');ART=R/'tools/art/w04/house_catalog_candidate';P=D/'lower_posad_stage2_candidate_survey.json';WS=D/'manual_west_t_saved.json';west=json.load(open(WS));assert west['status']=='WEST_T_EXPLICIT_SAVE_PASS' and west['prior_actor_count']==253 and west['total_actor_count']==257 and west['proof']['old_profile_exact'];d=json.load(open(P));G={(v['x'],v['y']):v for v in d['coarse_2m_targeted_1m']};assert len(G)==7219 and d['missing_terrain']==d['missing_top']==d['pilot_overlap_max_error_cm']==0
B=ART/'LowerPosadBlockoutCatalog/manifest.json';V=ART/'VariedPosadKit/manifest.json';block=json.load(open(B));varied=json.load(open(V));catalog={v['catalog_code']:(k,v,'LowerPosadBlockoutCatalog')for k,v in block.items()};catalog.update({k.split('_')[-1]:(k,v,'VariedPosadKit')for k,v in varied.items()})
def H(x,y):
 for pitch in (1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i+pitch,j+pitch),(i,j+pitch)]
  if all(k in G for k in keys):
   t=(x-i)/pitch;u=(y-j)/pitch;weights=[(1-t)*(1-u),t*(1-u),t*u,(1-t)*u];a=[G[k]for k in keys];return sum(w*q['terrain']['z']for w,q in zip(weights,a)),pitch,sorted({q['top']['actor']for w,q in zip(weights,a)if w>1e-8 and q['top']['actor']!='Landscape'and q['top']['z']-q['terrain']['z']>.05})
 raise ValueError(f'not surveyed {x},{y}')
def h(x,y):return H(x,y)[0]
# Actual triangles from saved collision proof, not frozen terrain projection; all Paver cells retain both faces.
TR={};RT={}
for q in west['proof']['surface_records']:
 for v in q['union']:
  if v['kind']=='Paver':TR[(v['cell'],v['triangle'])]=v['vertices']
  elif v['kind']=='Road':RT[(v['cell'],v['triangle'])]=v['vertices']
assert TR and RT

def atx(v,x):
 out=[]
 for p,q in zip(v,v[1:]+v[:1]):
  if min(p[0],q[0])-1e-8<=x<=max(p[0],q[0])+1e-8 and abs(q[0]-p[0])>1e-8:
   t=(x-p[0])/(q[0]-p[0]);out.append((p[1]+t*(q[1]-p[1]),p[2]+t*(q[2]-p[2])))
 return out

def edge(x,side):
 candidates=[(y,z,k)for k,v in TR.items()for y,z in atx(v,x)if(y>12.4 if side>0 else y<12.4)];assert candidates,x;return(max if side>0 else min)(candidates,key=lambda p:p[0])
# Local pilot coordinates; source axis +Y becomes actual UE -Y, north front yaw74.6146, south yaw254.6146.
layout=[('WT_N1_H9','H9',-35.9,19.8,1),('WT_N2_F7','F7',-46.2,20.6,1),('WT_N3_J10','J10',-54.4,19.8,1),('WT_N4_D5','D5',-63.3,20.8,1),('WT_S1_E6','E6',-52.5,4.8,-1)];lots=[];O=(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def world(x,y,z):return [O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c),O[2]+100*z]
def rect(x,y,W,L,ang=0.):a=math.radians(ang);c,s=math.cos(a),math.sin(a);return[(x+u*c-v*s,y+u*s+v*c)for u,v in((-W/2,-L/2),(W/2,-L/2),(W/2,L/2),(-W/2,L/2))]
def edges(p):return list(zip(p,p[1:]+p[:1]))
def sub(a,b):return(a[0]-b[0],a[1]-b[1])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def inside(p,Q):return all(cross(sub(b,a),sub(p,a))>=-1e-9 for a,b in edges(Q))or all(cross(sub(b,a),sub(p,a))<=1e-9 for a,b in edges(Q))
def pointseg(p,a,b):d=sub(b,a);L=dot(d,d);t=max(0,min(1,dot(sub(p,a),d)/L))if L else 0;return math.hypot(p[0]-a[0]-t*d[0],p[1]-a[1]-t*d[1])
def segdist(a,b,c,d):
 u=sub(b,a);v=sub(d,c);q=sub(c,a);k=cross(u,v)
 if abs(k)>1e-10 and 0<=cross(q,v)/k<=1 and 0<=cross(q,u)/k<=1:return 0.
 return min(pointseg(a,c,d),pointseg(b,c,d),pointseg(c,a,b),pointseg(d,a,b))
def pd(A,B):return 0. if inside(A[0],B)or inside(B[0],A)else min(segdist(a,b,c,d)for a,b in edges(A)for c,d in edges(B))
def grid(W,L):return [(-W/2+W*i/math.ceil(W),-L/2+L*j/math.ceil(L))for i in range(math.ceil(W)+1)for j in range(math.ceil(L)+1)]
for id,code,x,front,side in layout:
 key,m,family=catalog[code];W,L=m['footprint_m'];y=front+side*L/2;rot=0 if side==1 else 180;sign=side
 def pos(a,b):return (x+sign*a,y+sign*b)
 shell=[(*pos(a,b),*H(*pos(a,b)))for a,b in grid(W,L)];terrain=[q[2]for q in shell];root=max(terrain)+.055;relief=max(terrain)-min(terrain);assert relief<=1.5;assert all(not q[4]for q in shell)
 court=[(*pos(a,L/2+1.75+b),*H(*pos(a,L/2+1.75+b)))for a,b in grid(W,3.5)];assert all(not q[4]for q in court)
 roof_bounds=[[min(p['bounds_local_m'][0][i] for p in m['parts'])for i in(0,1,2)],[max(p['bounds_local_m'][1][i] for p in m['parts'])for i in(0,1,2)]]
 # Source Y is reflected on import. Part overall XY reserve including roof and trim, no party side geometry beyond exact actual source bounds.
 roof=[pos(a,-b)for a,b in((roof_bounds[0][0],roof_bounds[0][1]),(roof_bounds[1][0],roof_bounds[0][1]),(roof_bounds[1][0],roof_bounds[1][1]),(roof_bounds[0][0],roof_bounds[1][1]))]
 voids=m.get('window_and_door_voids',m.get('facade_openings',[]));doors=[]
 for q in voids:
  if q['axis']!='Y'or q['side']!=1:continue
  kind=q.get('kind','work_bay'if q['box'][2]==.2 else 'window')
  if kind not in('pedestrian door','work_bay','carriage through passage'):continue
  a,b,z0,z1=q['box'];dx=(a+b)/2;px,py=pos(dx,-L/2);ey,ez,tri=edge(px,side);rise=root+z0-ez;run=abs(py-ey);n=math.ceil(max(0,rise)/.17);need=n*.26+1.2
  doors.append(dict(kind=kind,door_local=[px,py,root+z0],width_m=b-a,height_m=z1-z0,actual_saved_paver_edge=[px,ey,ez],paver_source_triangle=tri,rise_m=rise,run_m=run,stairs_min_risers=n,stairs_run_with_landing_m=need,straight_stairs_fit=need<=run-.1,straight_ramp_grade_pct=100*rise/run))
 # Actual lane center under J10 stays soil and open, no whole foundation slab permitted.
 lane=None
 if code=='J10':
  lane_poly=[pos(a,b)for a,b in((-3.49,-L/2),(-1.09,-L/2),(-1.09,L/2),(-3.49,L/2))];samples=[]
  for i in range(29):
   p=pos(-2.29,-L/2+i*.5);samples.append((*p,h(*p)))
  lane=dict(width_m=2.4,headroom_m=2.6,length_m=L,footprint=lane_poly,center_ground=samples,max_ground_grade_pct=max(abs(a[2]-b[2])/.5*100 for a,b in zip(samples,samples[1:])),foundation_exclusion='No bearing slab/solid plinth under lane; support dwelling sides only; future exact physical cart and capsule verification required.')
 # South E6 parallel stairs: reserve full facade external strip, no narrowing existing 1.2m sidewalk or 10m stub.
 parallel=None
 if id=='WT_S1_E6':
  upper_x=doors[0]['door_local'][0];landing=[upper_x-.6,upper_x+.6];N=8;tread=.26;lower=[landing[0]-N*tread-1.2,landing[0]-N*tread];base_x=sum(lower)/2;ey,ez,tri=edge(base_x,-1);soil=max(h(xx,yy)for xx in lower for yy in(front+.06,front+1.44));base=max(soil+.055,ez);rise=root+.2-base;assert 0<rise/N<=.17;parallel=dict(stairs_steps=N,tread_m=tread,riser_m=rise/N,landing_upper_x=landing,landing_lower_x=lower,clear_width_m=1.38,front_external_strip_y=[front+.06,front+1.44],base_z=base,actual_paver_entry=[base_x,ey,ez],base_to_sidewalk_grade_pct=100*abs(base-ez)/max(.001,ey-(front+1.44)),warning='Exact lower threshold ramp, stair foundation and door capsule need actual live geometry; preserve as entrance pocket, no massing save if unsupported.')
 lots.append(dict(id=id,catalog=code,asset_key=key,catalog_folder=family,root_local_xyz=[x,y,root],root_world_cm=world(x,y,root),yaw_world_deg=YAW+rot,unit_scale=[1,1,1],front_y=front,footprint_m=[W,L],shell_polygon=rect(x,y,W,L),whole_source_roof_polygon=roof,source_overall_bounds_m=roof_bounds,ground_min=min(terrain),ground_max=max(terrain),ground_relief_m=relief,root_datum_m=root,estimated_support_fill_m3=W*L*(root-statistics.mean(terrain)),max_grid_pitch_m=max(q[3]for q in shell),rear_court_polygon=rect(x,y+side*(L/2+1.75),W,3.5),rear_court_relief_m=max(q[2]for q in court)-min(q[2]for q in court),floor_levels_m=m.get('floor_levels_m',m.get('floor_z_m')),stairs_reserve=m.get('stairs_reserve_m',m.get('stairs_openings')),doors=doors,lane=lane,parallel_stair_reserve=parallel,frontage_status='Exact current sidewalk approach measured, actual support/opening/preflight required',source_parts=m['parts']))
# Accepted actor footprints; conservative old market goods reserve actual historical AABB converted to pilot coordinates.
pilot=json.load(open(D/'manual_posad_pilot_result.json'));east=json.load(open(DOC/'chernokorye-lower-posad-stage2-porch-options.json'));assert len(pilot['homes'])+len(east)==14;protected={}
for q in pilot['homes']:
 if q['id']=='H07':protected['H07']=rect(-2.35,.26,18.78,13.68);continue
 x,y,z=q['root'];protected[q['id']]=rect(x,y,q['maxx']-q['minx'],10.5 if q['family']=='A'else 11.2)
for q in east:
 x,y,z=q['root_local_xyz'];W,L=q['whole_dimensions_m'];protected[q['id']]=rect(x,y,W,L,q['yaw_world_deg']-YAW)
old=(-2314473.044,-905127.998);t=math.radians(102.35445404);C,S=math.cos(t),math.sin(t)
def historic(x,y):X,Y=old[0]+100*(x*C-y*S),old[1]+100*(x*S+y*C);dx,dy=(X-O[0])/100,(Y-O[1])/100;return(dx*c+dy*s,-dx*s+dy*c)
oldactors=json.load(open(D/'city_live_survey_initial.json'))['actors'];by={q['label']:q for q in oldactors};reserve={}
for label in ('W04_C1B03_Market','W04_C1B03_Goods','W04_C1B03_Lamp0','W04_C1B03_Lamp1','W04_C1B03_Lamp2','W04_C1B03_Lamp3'):
 q=by[label];X,Y,Z=q['bounds_center'];ex,ey=q['bounds_extent_cm'][:2];x,y=historic(X,Y);reserve[label]=[(x+(a*c+b*s)/100,y+(-a*s+b*c)/100)for a,b in((-ex,-ey),(ex,-ey),(ex,ey),(-ex,ey))]
reserve.update(B055Square=rect(-34,-39.3,10,6,135),B055Institution=rect(-33.2,-50.8,20,15),StubWidening=rect(-43,-4.8,10,14.4),B134=rect(-21.26,44.16,12,16),B135=rect(-5.61,44.84,12,16),RearC4=rect(28,44.5,10.2,18.4),RearD5=rect(15,44.2,11,18))
for q in lots:
 A=q['whole_source_roof_polygon'];q['protected_shell_clearance_m']={k:pd(A,v)for k,v in protected.items()};q['reserve_clearance_m']={k:pd(A,v)for k,v in reserve.items()};q['road_paver_clearance_m']=min(pd(A,[v[:2]for v in tr])for tr in list(TR.values())+list(RT.values()));assert min(q['protected_shell_clearance_m'].values())>.05;assert q['road_paver_clearance_m']>.4;assert q['reserve_clearance_m']['StubWidening']>.05 and q['reserve_clearance_m']['W04_C1B03_Market']>.05 and q['reserve_clearance_m']['W04_C1B03_Goods']>.05
for i,a in enumerate(lots):
 for b in lots[i+1:]:assert pd(a['whole_source_roof_polygon'],b['whole_source_roof_polygon'])>.05,(a['id'],b['id'])
# Exact frozen rail source/reserve checks for whole roof and rear court. No live guard claim.
e={};exec((DOC/'chernokorye-stage2-rail-exclusion.py').read_text(encoding='utf-8-sig').split('areas={}')[0],e)
for q in lots:
 Q=[[e['oldlocal'](*p)for p in poly]for poly in (q['whole_source_roof_polygon'],q['rear_court_polygon'])];q['rail_offline_m']={'actual_ballast':min(e['pd'](p,e['ballastrect'])for p in Q),'haul_reserved':min(e['pl'](p,e['full'])-6 for p in Q),'depot_reserved':min(e['pd'](p,e['depotrect'])-5 for p in Q),'ring_reserved':min(e['pl'](p,e['ringline'])-6 for p in Q),'cavern_reserved':min(e['pl'](p,e['caveline'])-20 for p in Q)};assert min(q['rail_offline_m'].values())>2
result=dict(status='FIVE_ACTUAL_GRID_MASSING_RESERVES_NOT_PLACEMENT_APPROVAL',survey_sha256=hashlib.sha256(P.read_bytes()).hexdigest().upper(),west_saved_proof_sha256=hashlib.sha256(WS.read_bytes()).hexdigest().upper(),west_saved_snapshot_sha256=west['saved_snapshot_sha256'],source_manifest_hashes={B.parent.name:hashlib.sha256(B.read_bytes()).hexdigest().upper(),V.parent.name:hashlib.sha256(V.read_bytes()).hexdigest().upper()},lots=lots,protected_roof_shells=protected,reserves=reserve,limitations=['Source catalog E6/F7/H9/J10 currently verified source, actual UE import/readback must be checked. D5 actual UE prior import.','Temporary blockouts only; all future room/interior access, stair shafts, floors/doors and exact root scale preserved. No new full details or finished interior claim.','Five units only. Keep north corner exposed +X and separate ≥3.1m passage near old frontage, J10 lane open. South E6 parallel porch; if actual approach fails defer only that unit.','No automatic placement or old market/B03 composite destruction. Historic lamps recorded as advisory; actual occupied actor preflight required.','C4/K11 west south reserve reject market overlap / relief. G8 and K11 future parcel only. B055 and 10m widened stub kept unoccupied.'])
out=DOC/'chernokorye-west-massing-v3.json';out.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8');print(hashlib.sha256(out.read_bytes()).hexdigest().upper());print([(q['id'],q['root_local_xyz'],q['ground_relief_m'],q['road_paver_clearance_m'],min(q['rail_offline_m'].values()),min(q['reserve_clearance_m'].values()))for q in lots])


