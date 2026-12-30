"""Independent geometric exclusion audit from actual saved rail proof and reserved engineering routes. No UE mutation."""
import json,math,pathlib,hashlib,itertools
D=pathlib.Path(r'D:\HOEForgeboxBuilds\W04RailSurveyStaging');R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');P=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229')
route=json.load(open(D/'W04_QuarryCaveDepot_RouteCandidate.json'));ring=json.load(open(D/'W04_QuarryRingReservePlan.json'));saved=json.load(open(D/'W04_RebuildCandidate_PilotSaved_20261230_005040.json'));consist=json.load(open(D/'W04_RebuildCandidate_ConsistSavedReload_20261230_005648.json'));assert saved['status']=='SUPPORTED_PILOT_SAVED_PASS' and saved['existing_snapshot_same'] and saved['rail_head_hits']==10 and consist['status']=='CANDIDATE_CONSIST_SAVED_RELOAD_PASS'
O=(-2337128.629,-856211.793);t=math.radians(74.61460876464841);c,s=math.cos(t),math.sin(t);old=(-2314473.044,-905127.998);a=math.radians(102.35445404);C,S=math.cos(a),math.sin(a)
def world(x,y):return O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c)
def oldlocal(x,y):p,q=world(x,y);return ((p-old[0])*C+(q-old[1])*S)/100,(-(p-old[0])*S+(q-old[1])*C)/100
def oldworld(p):return ((p[0]-old[0])*C+(p[1]-old[1])*S)/100,(-(p[0]-old[0])*S+(p[1]-old[1])*C)/100
def rect(x,y,w,h,ang):a=math.radians(ang);c,s=math.cos(a),math.sin(a);return [(x+u*c-v*s,y+u*s+v*c)for u,v in ((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))]
def edges(p):return list(zip(p,p[1:]+p[:1]))
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def sub(a,b):return(a[0]-b[0],a[1]-b[1])
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def pointseg(p,a,b):d=sub(b,a);L=dot(d,d);t=max(0,min(1,dot(sub(p,a),d)/L))if L else 0;return math.hypot(p[0]-a[0]-t*d[0],p[1]-a[1]-t*d[1])
def segdist(a,b,c,d):
 u=sub(b,a);v=sub(d,c);q=sub(c,a);k=cross(u,v)
 if abs(k)>1e-10:
  x=cross(q,v)/k;y=cross(q,u)/k
  if 0<=x<=1 and 0<=y<=1:return 0.
 return min(pointseg(a,c,d),pointseg(b,c,d),pointseg(c,a,b),pointseg(d,a,b))
def inside(p,Q):
 return all(cross(sub(b,a),sub(p,a))>=-1e-8 for a,b in edges(Q)) or all(cross(sub(b,a),sub(p,a))<=1e-8 for a,b in edges(Q))
def pd(A,B):return 0. if inside(A[0],B)or inside(B[0],A)else min(segdist(a,b,c,d)for a,b in edges(A)for c,d in edges(B))
def pl(A,Q):return 0. if any(inside(p,A)for p in Q)else min(segdist(a,b,c,d)for a,b in edges(A)for c,d in zip(Q,Q[1:]))
def hermite(ctrl):
 out=[]
 for L,R in zip(ctrl,ctrl[1:]):
  p=L['point_world_cm'];q=R['point_world_cm'];m=L['leave_world_cm'];n=R['arrive_world_cm'];N=max(2,math.ceil(math.dist(p[:2],q[:2])/25))
  for i in range(N):
   t=i/N;t2=t*t;t3=t2*t;r=[(2*t3-3*t2+1)*p[k]+(t3-2*t2+t)*m[k]+(-2*t3+3*t2)*q[k]+(t3-t2)*n[k]for k in(0,1)];out.append(oldworld(r))
 out.append(oldworld(ctrl[-1]['point_world_cm']));return out
full=hermite(route['full_haul_to_depot_axis']['controls']);pilot=route['depot_pilot_30m']['controls'];pilotline=[tuple(x['point_local_m'][:2])for x in pilot];depot=route['depot'];depotrect=rect(*depot['center_local_m'][:2],*depot['footprint_m'],depot['axis_local_degrees']);ballastrect=rect(640,100,31,4.5,120);ringline=[tuple(x[:2])for x in ring['centerline_samples_local_m']];ringline.append(ringline[0]);cave=route['cavern_recon_only'];caveline=[tuple(cave['portal_approach_local_m'][:2]),tuple(cave['roof_cover_recon_local_m'][:2])]
areas={}
porch=json.load(open(R/'chernokorye-lower-posad-stage2-porch-options.json'))
for q in porch:
 x,y,z=q['root_local_xyz'];W,L=q['whole_dimensions_m'];Y=q['yaw_world_deg']-74.61460876464841;t=math.radians(Y); # conservatively include full depth 3.5m rear + front pocket, side margins 0.5m all around
 areas[q['id']]=[oldlocal(*p) for p in rect(x,y,W+1,L+8,Y)]
# Whole road reserve expanded 5m each side around all planned east segments.
for i,(A,B)in enumerate(zip([(33,12.4),(36,11.8),(67,-1.7)],[(36,11.8),(67,-1.7),(72,-8.3)])):
 dx,dy=B[0]-A[0],B[1]-A[1];L=math.hypot(dx,dy);areas['EastRoad'+str(i)]=[oldlocal(*p)for p in rect((A[0]+B[0])/2,(A[1]+B[1])/2,L+2,10,math.degrees(math.atan2(dy,dx)))]
rear=json.load(open(R/'chernokorye-rear-court-plan-v2.json'));rearareas={f'RearPath{i}':[oldlocal(*p)for p in [q['A'][0],q['B'][0],q['B'][1],q['A'][1]]]for i,q in enumerate(rear['segments'])};areas.update(rearareas)
for spur in json.load(open(R/'chernokorye-rear-court-spurs.json')):
 for i,q in enumerate(spur['segments']):areas['RearSpur_'+spur['id']+'_'+str(i)]=[oldlocal(*p)for p in [q['A'][0],q['B'][0],q['B'][1],q['A'][1]]]
for q in rear['variants']:
 x,y,z=q['root_local_xyz'];areas[q['id']+'_reserve']=[oldlocal(*p)for p in rect(x,y,q['shell_width_m']+1,q['shell_depth_m']+8,0)]
# Public square reserve near lower B055: contour-oriented, not build approval.
areas['MiniPublicSquare_B055']=[oldlocal(*p)for p in rect(-34,-39.3,10,6,135)]
# Rail clearance thresholds: actual pilot physical pad 31x4.5m, proposed full axis and ring engineering reserve 6m each side, depot 5m perimeter, cavern 20m. Additional 2m caution margin around planned city geometry.
results={}
for label,A in areas.items():
 results[label]={'actual_pilot_ballast_m':pd(A,ballastrect),'actual_pilot_centerline_m':pl(A,pilotline),'reserved_haul_axis_m':pl(A,full)-6.,'reserved_depot_perimeter_m':pd(A,depotrect)-5.,'reserved_quarry_ring_m':pl(A,ringline)-6.,'reserved_cavern_approach_m':pl(A,caveline)-20.}
# Keep full precision and identify nearest actual/reserved geometry. Ring and full haul are unvalidated proposed envelopes only.
summary={k:min((v[k],a)for a,v in results.items())for k in next(iter(results.values()))};assert all(x[0]>2 for x in summary.values()),summary
out=dict(status='OFFLINE_RAIL_EXCLUSION_GEOMETRY_PASS_NOT_LIVE_WORLD_GUARD',actual_pilot_source='W04_RebuildCandidate_PilotSaved_20261230_005040.json and actual consist reload; exact 31x4.5m support',source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest().upper()for p in [D/'W04_QuarryCaveDepot_RouteCandidate.json',D/'W04_QuarryRingReservePlan.json',D/'W04_RebuildCandidate_PilotSaved_20261230_005040.json',D/'W04_RebuildCandidate_ConsistSavedReload_20261230_005648.json']},reserved_buffers_m={'haul_axis':6,'quarry_ring':6,'depot_perimeter':5,'cavern_approach':20},minimums=summary,per_area=results,limitations='Hermite sampled <=~0.25m nominal, ring 180 segments. Actual pad dimensions from saved author source. Future corridor and depot reserves remain proposed; root must verify latest current map actor bounds and any newly changed rail plan before enabling runtime guard.')
with open(R/'chernokorye-stage2-rail-exclusion-v2.json','x',encoding='utf8')as f:json.dump(out,f,indent=2)
print(summary)

