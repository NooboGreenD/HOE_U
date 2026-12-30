"""Source-only shared rear courtyard infill, after saved main-only V4. No actor, map or ground mutation."""
import json,math,pathlib,hashlib,itertools
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');P=D/'lower_posad_stage2_candidate_survey.json';data=json.load(open(P));G={(v['x'],v['y']):v for v in data['coarse_2m_targeted_1m']};assert len(G)==7219 and data['missing_terrain']==data['missing_top']==data['pilot_overlap_max_error_cm']==0
V=DOC/'chernokorye-rear-court-plan-v4.json';main=json.load(open(V));S=D/'manual_rear_court_saved.json';saved=json.load(open(S));assert saved['status']=='REAR_COURT_EXPLICIT_SAVE_PASS' and saved['proof']['main_only'] and saved['proof']['actual_lod0_triangles']==4056 and saved['proof']['authored_triangles']==4056 and saved['proof']['physical_surface_probes']==225 and saved['proof']['walking_capsules']==151;assert main['turn_fix']['pairwise_positive_area_overlaps']==0
A=R/'tools/art/w04/house_catalog_candidate/DenseRowKit/UE_import_validation.json';imp=json.load(open(A));pilot=json.load(open(D/'manual_posad_pilot_result.json'));homes={q['id']:q for q in pilot['homes']};
def H(x,y):
 for pitch in(1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i+pitch,j+pitch),(i,j+pitch)]
  if all(k in G for k in keys):
   t=(x-i)/pitch;u=(y-j)/pitch;return sum(w*G[k]['terrain']['z'] for k,w in zip(keys,[(1-t)*(1-u),t*(1-u),t*u,(1-t)*u]))
 raise Exception(x,y)
def lerp(a,b,t):return [(1-t)*x+t*y for x,y in zip(a,b)]
def pt(A,B,u,v):return lerp(lerp(A[0],A[1],v),lerp(B[0],B[1],v),u)
def area(P):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(P,P[1:]+P[:1]))/2
def cross(a,b,c):return(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def clip(P,Q):
 Q=Q if area(Q)>0 else Q[::-1];p=P[:]
 for a,b in zip(Q,Q[1:]+Q[:1]):
  if not p:return []
  out=[]
  for x,y in zip(p,p[1:]+p[:1]):
   X,Y=cross(a,b,x),cross(a,b,y);ix,iy=X>=-1e-10,Y>=-1e-10
   if ix!=iy:
    t=X/(X-Y);out.append(lerp(x,y,t))
   if iy:out.append(y)
  p=out
 return p
thresholds={}
for id in ('F4','F5'):
 q=homes[id];x,y,z=q['root'];key='SM_W04_DenseResidence_A'if q['family']=='A'else'SM_W04_DenseCraftHome_B';box=next(b for b in imp['threshold_simple_collision_boxes'][key]if b['center_cm'][1]>0);cx,cy,cz=[k/100 for k in box['center_cm']];ex,ey,ez=[k/100 for k in box['extent_cm']];thresholds[id]=dict(door_center_x=x+cx,outer_y=y+cy+ey,inner_y=y+cy-ey,outer_width=ex*2,nominal_top=z+cz+ez,door_floor_z=z+.2,source_box=box,foundation_actor='C1Pilot_Foundations',foundation_mesh='SM_W04_ManualPilot_StreetscapeV2',actual_previous_overlap_hit={'xy':[14.940375,29.153535],'z':-3.250079}if id=='F4'else None)
assert abs(thresholds['F4']['outer_y']-29.235)<1e-7 and abs(thresholds['F5']['outer_y']-29.935)<1e-7
C=[]
def cell(owner,kind,A,B,z0,z1):
 P=[A[0],B[0],B[1],A[1]];cr=[cross(P[i-1],P[i],P[(i+1)%4])for i in range(4)];assert abs(area(P))>1e-8 and not(min(cr)<-1e-8 and max(cr)>1e-8),(owner,kind,P)
 g=[];gap=[]
 for u in(0,.25,.5,.75,1):
  for v in(0,.25,.5,.75,1):
   x,y=pt(A,B,u,v);h=H(x,y);z=(1-u)*((1-v)*z0[0]+v*z0[1])+u*((1-v)*z1[0]+v*z1[1]);g.append(h);gap.append(z-h)
 assert min(gap)>=-.015 and max(gap)<=1.1,(owner,kind,min(gap),max(gap),P)
 C.append(dict(owner=owner,kind=kind,A=A,B=B,z0=z0,z1=z1,ground_min=min(g),ground_max=max(g),min_clearance=min(gap),max_plinth=max(gap)))
def rect(owner,kind,x0,x1,y0,y1,z):cell(owner,kind,[[x0,y0],[x1,y0]],[[x0,y1],[x1,y1]],[z,z],[z,z])
def split(owner,kind,A,B,z0,z1,n):
 for i in range(n):
  a,b=i/n,(i+1)/n;cell(owner,kind,[lerp(A[k],B[k],a)for k in(0,1)],[lerp(A[k],B[k],b)for k in(0,1)],lerp(z0,z1,a),lerp(z0,z1,b))
# Main V4 south guard at ordinal18 explicitly closed. Candidate revision must open ONLY that 1.2m guard, never cut paving/step or existing threshold. F5 main guard stays closed.
start_z=main['segments'][18]['z0'][0];assert main['segments'][18]['kind']=='landing' and main['segments'][18]['A'][0]==[17.2,33.2];F4=thresholds['F4'];F5=thresholds['F5'];f4end=F4['outer_y'];f4x=F4['door_center_x'];z4=F4['nominal_top'];z5=F5['nominal_top'];f5end=F5['outer_y'];f5x=F5['door_center_x']
# Shared lower landing 1.2x1.2, exact main edge. Direct F4 5 rises with full 1.2m upper landing; no threshold overlap.
rect('F4','shared_lower_landing',17.2,18.4,32.0,33.2,start_z);A=[[17.2,32.0],[18.4,32.0]];B=[[f4x-.6,f4end+1.2],[f4x+.6,f4end+1.2]];N=5;rise=(z4-start_z)/N;assert .10<rise<.17
for i in range(N):
 a,b=i/N,(i+1)/N;z=start_z+(i+1)*rise;cell('F4','tread',[lerp(A[k],B[k],a)for k in(0,1)],[lerp(A[k],B[k],b)for k in(0,1)],[z,z],[z,z])
rect('F4','upper_landing',f4x-.6,f4x+.6,f4end,f4end+1.2,z4)
# Single shared courtyard branch from F4 landing east. No F5 guard opening; grade <=8%, 1.2m width, no path on main.
zshared=-4.4;A=[[18.4,32.0],[18.4,33.2]];B=[[23.25,31.75],[23.25,32.95]];assert (start_z-zshared)/(23.25-18.4)<=.08;split('Shared','ramp',A,B,[start_z]*2,[zshared]*2,10)
# F5 corner landing exact 1.2m square, lower extension + single .097m rise, upper landing ends on actual old threshold outer face.
rect('F5','corner_landing',23.25,24.45,31.75,32.95,zshared);upperY=f5end+1.2;treadStart=upperY+.30;rect('F5','lower_landing',23.25,24.45,treadStart,31.75,zshared);rect('F5','tread',23.25,24.45,upperY,treadStart,z5);rect('F5','upper_landing',23.25,24.45,f5end,upperY,z5);assert .06<=z5-zshared<=.17
# Service pocket on south side of shared ramp, ties directly into its lower edge between x18.885..20.825. Retain 0.7m wall breathing strip.
# Use exact selected shared ramp edges instead of a floating isolated pad.
shared=[q for q in C if q['owner']=='Shared'];service=[]
for i in range(1,5):
 q=shared[i];A=[q['A'][0],[q['A'][0][0],29.65]];B=[q['B'][0],[q['B'][0][0],29.65]];Z0=[q['z0'][0]]*2;Z1=[q['z1'][0]]*2;cell('ServiceCourt','service_pad',A,B,Z0,Z1);service.append(q['A'][0]);
# Bench shared terrace east of F5 upper landing. Natural ground lower than F5 threshold, short 6-step side approach, no main walkway overlap.
bench_bounds=(27.5,30.2,29.935,31.95);x0,x1,y0,y1=bench_bounds;bench_ground=[H(x0+(x1-x0)*i/6,y0+(y1-y0)*j/4)for i in range(7)for j in range(5)];benchZ=max(bench_ground)+.20;startx=24.45;endx=x0;bayN=math.ceil((z5-benchZ)/.17);assert 1<=bayN<=8;stepL=(endx-startx-1.2)/bayN;assert stepL>=.26,(bayN,stepL);riseB=(z5-benchZ)/bayN
for i in range(bayN):rect('BenchAccess','tread',startx+i*stepL,startx+(i+1)*stepL,f5end,f5end+1.2,z5-(i+1)*riseB)
rect('BenchAccess','lower_landing',startx+bayN*stepL,endx,f5end,f5end+1.2,benchZ);rect('BenchCourt','bench_pad',x0,x1,y0,y1,benchZ)
# Actual V4 main surface pieces (incl exact polyline seam). No positive face overlap with any newly planned surface.
M=[]
for q in main['segments']:
 pairs=[(q['A'],q['B'])]if 'A_poly'not in q else[(q['A_poly'][k:k+2],q['B_poly'][k:k+2])for k in(0,1)]
 M.extend([A[0],B[0],B[1],A[1]]for A,B in pairs)
Q=[[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]for q in C];overlap=[]
for i,P in enumerate(Q):
 for j,T in enumerate(M+Q[i+1:]):
  a=abs(area(clip(P,T))); 
  if a>1e-7:overlap.append((i,j,a))
assert not overlap,overlap
# Practical natural soil pockets. Tree near east side of old arch ramp, actual asset from approved B055 source; one bench only, no random scatter.
props=[dict(kind='tree',asset='/Game/HOE/World/West/Ashwood/SM_W05_Sapling',xy=[12.7,31.3],ground_z=H(12.7,31.3),radius_m=.70,role='One living courtyard tree in untouched soil pocket, not on staircase/guard'),dict(kind='bench',asset='/Game/HOE/World/West/Ashwood/SM_W05_Bench',xy=[28.85,31.62],top_z=benchZ,yaw_local_deg=90,footprint_m=[2.27,.60],role='Bench faces shared lower yard, 1.4m clear approach; no foliage overlap')]
# Tree actual radius clearance to existing main, new paths, rear walls; reserve small ring of soil, don't place gravel over roots.
tree=props[0]['xy'];circle=[(tree[0]+.7*math.cos(i*math.tau/32),tree[1]+.7*math.sin(i*math.tau/32))for i in range(32)];assert all(abs(area(clip(circle,T)))<1e-7 for T in M+Q)
# Historical rail frozen exact geometry against all new cells/props, root live guard remains separate.
e={};exec((DOC/'chernokorye-stage2-rail-exclusion.py').read_text(encoding='utf-8-sig').split('areas={}')[0],e);polys=Q+[circle];rail={}
for key in('ballastrect','depotrect'):
 rail[key]=min(e['pd']([e['oldlocal'](*p)for p in poly],e[key])for poly in polys)-(5 if key=='depotrect'else 0)
for key,buffer in(('full',6),('ringline',6),('caveline',20)):
 rail[key]=min(e['pl']([e['oldlocal'](*p)for p in poly],e[key])-buffer for poly in polys)
assert min(rail.values())>2
result=dict(status='REAR_COURT_INFILL_OFFLINE_PLAN_NO_PLACEMENT',survey_sha256=hashlib.sha256((D/'lower_posad_stage2_candidate_survey.json').read_bytes()).hexdigest().upper(),main_v4_plan_sha256=hashlib.sha256(V.read_bytes()).hexdigest().upper(),saved_main_sha256=hashlib.sha256(S.read_bytes()).hexdigest().upper(),threshold_source_sha256=hashlib.sha256((R/'tools/art/w04/house_catalog_candidate/DenseRowKit/UE_import_validation.json').read_bytes()).hexdigest().upper(),thresholds=thresholds,guard_revision=dict(required=True,main_actor='C1RearCourt_WalkwayAndGuards',existing_mesh='SM_W04_ManualRearCourtV4_MainOnly',remove_only_south_guard_ordinal=18,opening_x=[17.2,18.4],opening_y=33.2,retain_F5_guard_ordinal=27,warning='Explicit later owner authorization to swap only existing component to new exact V4 geometry with that guard removed; no other existing actor change. Do not construct blocked adjacent branch without opening or approved alternative.'),cells=C,all_new_vs_main_positive_area_overlaps=0,props=props,service_court=dict(kind='working pad for future movable firewood/tool rack; no unsupported prop currently',access='direct shared path edge, no guard between pad/path'),bench_pad=dict(bounds=bench_bounds,top=benchZ,stairs=bayN,riser=riseB,tread=stepL),shared_ramp_grade_pct=(start_z-zshared)/(23.25-18.4)*100,F4_5_risers=rise,F5_single_riser=z5-zshared,rail_offline_minimums_m=rail,rail_source_audit_sha256=hashlib.sha256((DOC/'chernokorye-stage4-rail-exclusion.json').read_bytes()).hexdigest().upper(),limitations=['Actual F4 prior threshold overlap at x14.940375/y29.153535 avoided: new F4 spur ends outward of exact authored threshold boundary y29.235, top nominal root+.10 not root+.20; scan actual source outer edge/height before placement. F5 threshold boundary y29.935.','F5 uses shared F4 courtyard branch, no separate F5 guard revision and no cramped staircase. All door thresholds preserved, actual height may need small live fit of stair/landing within documented limits.','Actual current map actors and actual guard face geometry, soil, tree/bench asset bounds and physical collision readback required; no main map edits.','Leave all areas outside planned pads/paths actual soil; no blanket concrete, random grass or tree scatter. Practical service pocket and single bench/tree, not ornamental clutter.'])
out=DOC/'chernokorye-rear-court-infill-v2.json';out.write_text(json.dumps(result,indent=2),encoding='utf8');print(hashlib.sha256(out.read_bytes()).hexdigest().upper(),'cells',len(C),'service',service,'bench',benchZ,bayN,stepL,'rail',rail)


