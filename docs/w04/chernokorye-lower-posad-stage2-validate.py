# Read-only guard for frozen planning evidence; not an Unreal authoring script.
SURVEY_SHA='617098B4DD076D5C458B8E65762983AD8D9874C2E7D3287E139665BBB02FC0B8'
import json,csv,math,pathlib,hashlib,itertools
D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');P=D/'lower_posad_stage2_candidate_survey.json';assert hashlib.sha256(P.read_bytes()).hexdigest().upper()==SURVEY_SHA
s=json.load(open(P));assert s['missing_top']==s['missing_terrain']==0 and s['pilot_overlap_max_error_cm']==0 and s['dirty_before']==s['dirty_after']==[];G={(v['x'],v['y']):v for v in s['coarse_2m_targeted_1m']};assert len(G)==7219
plan=json.load(open(R/'chernokorye-lower-posad-stage2-porch-options.json'));analysis=json.load(open(R/'chernokorye-lower-posad-stage2-actual-analysis.json'));assert len(plan)==4 and all(x['road']=='E_Porters' and x['max_local_grade_pct']<=12 and x['max_crossfall_pct']<=8 and not x['top_obstructions'] for x in analysis['roads'][:3])
def H(x,y):
 for pitch in (1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;k=[(i,j),(i+pitch,j),(i,j+pitch),(i+pitch,j+pitch)]
  if all(z in G for z in k):
   a=(x-i)/pitch;b=(y-j)/pitch;w=((1-a)*(1-b),a*(1-b),(1-a)*b,a*b);assert all(G[z]['top']['actor']=='Landscape' or G[z]['top']['z']-G[z]['terrain']['z']<=.05 for z,v in zip(k,w) if v>1e-8),(x,y);return sum(v*G[z]['terrain']['z'] for z,v in zip(k,w))
 raise AssertionError(('not surveyed',x,y))
def bbox(center,half,yaw):
 t=math.radians(yaw);u=(math.cos(t),math.sin(t));v=(-u[1],u[0]);return [(center[0]+u[0]*i*half[0]+v[0]*j*half[1],center[1]+u[1]*i*half[0]+v[1]*j*half[1]) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
def overlaps(A,B):
 for Q in (A,B):
  for i in range(2):
   p,q=Q[i],Q[(i+1)%4];u=(-(q[1]-p[1]),q[0]-p[0]);n=math.hypot(*u);u=(u[0]/n,u[1]/n);a=[x*u[0]+y*u[1] for x,y in A];b=[x*u[0]+y*u[1] for x,y in B];
   if max(a)<=min(b)+1e-5 or max(b)<=min(a)+1e-5:return False
 return True
rect=[];pilot=json.load(open(D/'manual_posad_pilot_result.json'));assert pilot['saved_layout'] and len(pilot['homes'])==10
for q in plan:
 X,Y,Z=q['root_local_xyz'];W,L=q['whole_dimensions_m'];yaw=q['yaw_world_deg']-74.61460876464841;t=math.radians(yaw);u=(math.cos(t),math.sin(t));v=(-u[1],u[0]);assert q['scale']==[1,1,1] and [W,L] in ([8.5,10.5],[9.5,11.2]);assert q['per_step_rise_m']<=.17 and q['tread_m']>=.25 and q['landing_length_m']>=1.2 and q['stair_width_m']>=1.38
 assert q.get('margin_m',q.get('stair_outer_edge_clearance_m'))>=.15
 pos=lambda a,b:(X+u[0]*a+v[0]*b,Y+u[1]*a+v[1]*b)
 z=[]
 for i in range(math.ceil(W)+1):
  for j in range(math.ceil(L)+1):z.append(H(*pos(-W/2+W*i/math.ceil(W),-L/2+L*j/math.ceil(L))))
 assert abs(max(z)+.055-Z)<.001 and max(z)-min(z)<1.8,(q['id'],z)
 for i in range(math.ceil(W)+1):
  for j in range(5):H(*pos(-W/2+W*i/math.ceil(W),L/2+3.5*j/4))
 rect.append((q['id'],bbox((X,Y),(W/2,L/2),yaw)))
 for old in pilot['homes']:
  # H07 actual irregular group conservative x and y envelope. Other 9 use exact measured roots.
  if old['id']=='H07':oldbox=bbox(((old['minx']+old['maxx'])/2,0),((old['maxx']-old['minx'])/2,7.3),0)
  else:
   x,y,_=old['root'];w,l=(8.5,10.5) if old['family']=='A' else (9.5,11.2);oldbox=bbox((x,y),(w/2,l/2),0)
  assert not overlaps(rect[-1][1],oldbox),(q['id'],old['id'])
for (a,A),(b,B) in itertools.combinations(rect,2):assert not overlaps(A,B),(a,b)
print('PASS frozen actual survey, 3 East segments, 4 exact whole-house/court footprints, unit scale, ≤.17 risers, ≥.25 treads, no pilot/new overlaps; live UE collision and owner approval still required.')
