"""Source-only graded route study from actual Hauliers survey. No UE/Blender, no road generation."""
import json,math,pathlib,hashlib,statistics,bisect
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
AP=D/'next_hauliers_actual_route_survey.json';a=load(AP);assert a['status']=='ACTUAL_READONLY_ROUTE_SURVEY_COMPLETE_CONDITIONAL_ONLY' and a['no_save'] and a['actual_actor_count']==297
PLAN_FILE=DOC/'chernokorye-lower-massing-next-reserves-v1.json';p=load(PLAN_FILE);assert sha(PLAN_FILE)==a['plan_sha256']
N=DOC/'chernokorye-lower-street-network-v3.json';net=load(N);assert sha(N)==a['network_sha256']
samplep=D/'lower_posad_stage2_candidate_survey.json';assert sha(samplep)==p['survey_sha256']
G={(v['x'],v['y']):v for v in load(samplep)['coarse_2m_targeted_1m']}
def H(x,y):
 for pitch in(1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i+pitch,j+pitch),(i,j+pitch)]
  if all(k in G for k in keys):
   t=(x-i)/pitch;u=(y-j)/pitch;w=[(1-t)*(1-u),t*(1-u),t*u,(1-t)*u]
   return sum(q*G[k]['terrain']['z']for q,k in zip(w,keys))
 raise ValueError((x,y))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,k):return tuple(x*k for x in a)
def unit(a):return mul(a,1/math.hypot(*a))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def norm(a):return(-a[1],a[0])
def line(a,b,step=.20):
 n=max(1,math.ceil(math.dist(a,b)/step));return [add(a,mul(sub(b,a),i/n))for i in range(n+1)]
def fillet(P,r):
 out=[];last=P[0];prev_d=0.
 for i in range(1,len(P)-1):
  a,b,c=P[i-1:i+2];u=unit(sub(b,a));v=unit(sub(c,b));theta=math.atan2(cross(u,v),dot(u,v));d=r*math.tan(abs(theta)/2)
  if prev_d+d>=math.dist(a,b)-.05:raise ValueError((i,prev_d,d))
  if abs(theta)<1e-6:continue
  q=add(b,mul(u,-d));e=add(b,mul(v,d));C=add(q,mul(norm(u),r*(1 if theta>0 else-1)));ang=math.atan2(q[1]-C[1],q[0]-C[0]);n=max(2,math.ceil(r*abs(theta)/.20))
  arc=[add(C,(r*math.cos(ang+theta*j/n),r*math.sin(ang+theta*j/n)))for j in range(n+1)];assert math.dist(arc[-1],e)<1e-7
  out+=line(last,q)[:-1]+arc[:-1];last=e;prev_d=d
 if prev_d>=math.dist(P[-2],P[-1]):raise ValueError('final arc does not fit')
 return out+line(last,P[-1])
def resample(P,step=.75):
 d=[0.]
 for x,y in zip(P,P[1:]):d.append(d[-1]+math.dist(x,y))
 N=math.ceil(d[-1]/step);out=[]
 for ss in(i*d[-1]/N for i in range(N+1)):
  i=min(len(P)-2,max(0,bisect.bisect_right(d,ss)-1));t=(ss-d[i])/(d[i+1]-d[i]);out.append((ss,add(P[i],mul(sub(P[i+1],P[i]),t)),unit(sub(P[i+1],P[i]))))
 return out
def pointseg(p,a,b):
 d=sub(b,a);L=dot(d,d);t=max(0,min(1,dot(sub(p,a),d)/L))if L else 0
 return math.dist(p,add(a,mul(d,t)))
def segdist(a,b,c,d):
 u=sub(b,a);v=sub(d,c);q=sub(c,a);k=cross(u,v)
 if abs(k)>1e-10 and 0<=cross(q,v)/k<=1 and 0<=cross(q,u)/k<=1:return 0.
 return min(pointseg(a,c,d),pointseg(b,c,d),pointseg(c,a,b),pointseg(d,a,b))
def edges(P):return list(zip(P,P[1:]+P[:1]))
def inside(q,P):return all(cross(sub(b,a),sub(q,a))>=-1e-8 for a,b in edges(P))or all(cross(sub(b,a),sub(q,a))<=1e-8 for a,b in edges(P))
def pl(P,L):
 def bbox(q):return [min(v[0]for v in q),min(v[1]for v in q),max(v[0]for v in q),max(v[1]for v in q)]
 a=bbox(P)
 def bdist(b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
 best=1e9
 for x,y in sorted(zip(L,L[1:]),key=lambda v:bdist(bbox(v))):
  if bdist(bbox((x,y)))>=best:continue
  if inside(x,P)or inside(y,P):return 0.
  best=min(best,min(segdist(u,v,x,y)for u,v in edges(P)))
 return best
raw_route=[tuple(q['center_xy'])for q in a['route_sections']]
# Exact existing west stub terminal plane and existing east current-road cut, not approximate previous alignment.
west=a['junctions']['west_stub_tie_in'];east=a['junctions']['east_existing_cut']
def center(j):return next(q for q in j['samples']if q['xy']==j['center'])
W=center(west);E=center(east);assert W['existing_route_simple']['actor']=='C1WestT_HauliersStub' and E['existing_route_simple']['actor']=='C1Stage2A_EastStreet'
P0=tuple(west['center']);WESTZ=W['existing_route_simple']['xyz'][2];EASTZ=E['existing_route_simple']['xyz'][2]
left=next(q for q in west['samples']if q['xy']==[-46.,-7.6])['existing_route_simple']['xyz'][2];right=next(q for q in west['samples']if q['xy']==[-40.,-7.6])['existing_route_simple']['xyz'][2];WESTK=(right-left)/6
 # centerline source original fillets R16; re-anchor exactly at current stub end, tangent straight -Y.
controls=[tuple(x)for x in net['roads']['Hauliers']['control']];cands=[]
for RADIUS in(16.,15.,14.):
 for cy in(-14.8,-15.5,-16.,-16.5,-17.,-17.5):
  P=[P0,(-43.,cy)]+controls[2:]
  try:path=fillet(P,RADIUS);Q=resample(path)
  except ValueError:continue
  # Exact source alignment must avoid current houses and reserve lots, exclude road's own stub-widening polygon.
  blocks={**p['protected'],**{k:v for k,v in p['reserves'].items()if k not in ('StubWidening','FutureEastMergeJunction')}}
  # Keep new planned conditional parcels available; if route changes against one, defer that parcel.
  cur=[q for _,q,_ in Q];margin=min((pl(v,cur)-3.78,k)for k,v in blocks.items())
  if margin[0]<.15:continue
  dev=max(min(pointseg(q,x,y)for x,y in zip(raw_route,raw_route[1:]))for _,q,_ in Q if math.dist(q,P0)<24.)
  cands.append((dev,-RADIUS,cy,P,Q,margin))
assert cands,'No exact tie R>=14 connector fits protected layout; do not extend until new horizontal survey.'
dev,negR,cy,controls_new,Q,margin=min(cands,key=lambda z:(z[1],z[0]))
assert Q[0][1]==P0 and abs(Q[0][2][0])<1e-7 and Q[0][2][1]<-.99999
# Collect cross-slope estimates along re-anchored route; label only old survey track points with near-exact match.
offsets=(-3.6,-2.4,0.,2.4,3.6);section=[]
for ss,xy,t in Q:
 nn=norm(t);npts=[add(xy,mul(nn,o))for o in offsets];meas=[H(*v)for v in npts]
 old=min(a['route_sections'],key=lambda x:math.dist(x['center_xy'],xy));delta=math.dist(old['center_xy'],xy)
 # Do not silently substitute actual points of shifted alignment. Use frozen-grid interpolation, label gap.
 section.append({'s':ss,'xy':xy,'t':t,'terrain':meas,'nearest_actual_old_section_s':old['station_m'],'nearest_actual_old_section_offset_m':delta,'ground_evidence':'frozen actual grid interpolation; actual route-section resurvey required'})
# Compute vertical feasible intervals with center-height anchor and seam slope blending.
def solve(rows,cap=.04,fill=.85,cut=.0,grade=.12,exact_end=None):
 limits=[];kv=[];targets=[]
 for i,q in enumerate(rows):
  ss=q['s'];g=q['terrain'];raw=(g[-1]-g[0])/7.2;k=max(-cap,min(cap,raw));blend=min(1.,ss/10.);k=(1-blend)*WESTK+blend*k;kv.append(k)
  low=max(z-k*o+.035-cut for z,o in zip(g,offsets));high=min(z-k*o+fill for z,o in zip(g,offsets))
  target=max(g[2]+.0435,low);targets.append(target);limits.append([low,high])
 limits[0]=[WESTZ,WESTZ];targets[0]=WESTZ
 if exact_end is not None:limits[-1]=[exact_end,exact_end];targets[-1]=exact_end
 reach=[limits[0]];stop=None
 for i in range(1,len(rows)):
  lo,hi=limits[i];ds=rows[i]['s']-rows[i-1]['s'];L=max(lo,reach[-1][0]-grade*ds);U=min(hi,reach[-1][1]+grade*ds)
  if L>U:stop={'station_m':rows[i]['s'],'reason':'grade/crossfall/support interval infeasible','required_center_range':[lo,hi],'reachable_from_previous':[reach[-1][0]-grade*ds,reach[-1][1]+grade*ds]};break
  reach.append([L,U])
 j=len(reach)-1;Z=[0.]*(j+1);Z[j]=min(reach[j][1],max(reach[j][0],targets[j]))
 for i in range(j-1,-1,-1):
  ds=rows[i+1]['s']-rows[i]['s'];L=max(reach[i][0],Z[i+1]-grade*ds);U=min(reach[i][1],Z[i+1]+grade*ds)
  Z[i]=min(U,max(L,targets[i]))
 rec=[];fills=[];cuts=[];grades=[]
 for i,z in enumerate(Z):
  q=rows[i];d=[z+kv[i]*o-g for o,g in zip(offsets,q['terrain'])];fills.extend(d if i else []);cuts.extend(d if i else [])
  g=0. if i==0 else 100*(z-Z[i-1])/(q['s']-rows[i-1]['s']);grades.append(g)
  rec.append({'s':q['s'],'xy':q['xy'],'center_z':z,'crossfall_pct':100*kv[i],'longitudinal_grade_pct':g,'fill_minus_cut_m':d,'ground_source':q['ground_evidence']})
 return {'crossfall_cap_after_transition_pct':cap*100,'max_grade_pct_goal':grade*100,'max_fill_allowance_m':fill,'max_cut_allowance_m':cut,'complete':stop is None,'prefix_length_m':rows[j]['s'],'failure':stop,'max_fill_m':max(fills,default=0),'max_cut_m':max(0.,-min(cuts,default=0)),'actual_profile_max_grade_pct':max((abs(x)for x in grades),default=0),'max_grade_step_pct':max((abs(x-y)for x,y in zip(grades,grades[1:])),default=0),'profile':rec}
scenarios=[solve(section,cap,f,cut,.12)for cap,f,cut in[(.04,.85,0.),(.06,.85,0.),(.08,.85,0.),(.04,.85,.10),(.06,.85,.10),(.08,.85,.10),(.06,1.10,.10),(.08,1.10,.10)]]
# Public-work scope: highest feasible fill-only prefix preferred; cut option remains separate and not approved.
preferred=scenarios[0] # retain conservative 4% post-seam crossfall; wider options diagnostic
if preferred['prefix_length_m']<20:preferred=max(scenarios[:6],key=lambda q:q['prefix_length_m'])
# Candidate future lots to be placed only where vertical profile covers their frontage and rear terrace can be resolved.
serves=[]
for q in p['lots']:
 if q['road']!='Future_Hauliers':continue
 reach=preferred['profile'];closest=min(section,key=lambda z:math.dist(z['xy'],q['station_xy']))
 served=closest['s']+q['footprint_m'][0]/2+3.0<=preferred['prefix_length_m']
 serves.append({'lot':q['id'],'new_nearest_station_m':closest['s'],'frontage_inside_preferred_prefix':served,'existing_actual_ground_relief_m':a['lots'][q['id']]['ground_relief_m'],'terrace_review':a['lots'][q['id']]['ground_relief_m']>1.53,'actual_lot_road_not_built':True})
result={'status':'OFFLINE_ROUTE_OPTIMIZATION_NOT_APPROVED_OR_BUILT','actual_survey_sha256':sha(AP),'baseline_plan_sha256':sha(PLAN_FILE),'actual_west_stub_tie':W,'actual_east_existing_cut':E,'west_native_crossfall_pct_from_actual_edge_samples':WESTK*100,'new_horizontal_controls':controls_new,'analytic_fillet_radius_m':-negR,'max_modified_prefix_lateral_distance_to_prior_actual_axis_m':dev,'protected_minimum_clearance_m':margin,'horizontal_length_m':Q[-1][0],'new_horizontal_sections':section,'vertical_scenarios':scenarios,'preferred_prefix':{k:v for k,v in preferred.items()if k!='profile'},'recommended_first_stage_length_m':min(52.,preferred['prefix_length_m']-3.),'served_conditional_lots':serves,'east_merge_provisional':net['east_merge'],'warnings':['Current stump actual start exact position/z and tangent -Y. Actual roadway edge cross section at seam must be re-probed at all offsets; existing crossfall and grade transition unknown at intermediate points.','Modified R>=14 fillet source candidate must receive fresh actual landscape/top/rail cross section survey before implementation; old actual survey proves original path only.','Vertical envelope uses frozen grid interpolation and constrained grade, not smoothed UE native spline, not construction profile; check grade change and smooth transitions further, and do not cut landscape without approval.','No automatic full route. Build connecting stretch only after feasible end junction/turnaround and route surface/support/capsule proof. East merge needs native T/Y solver with exact actual east cut Z; no arbitrary vertical tie or forced radius.','Future terrace/porch lots subject to re-screen on new route, no automatic house placement.']}
out=DOC/'chernokorye-hauliers-route-optimization-v1.json';out.write_text(json.dumps(result,indent=2),encoding='utf8')
print('R',-negR,'controls',controls_new,'dev',dev,'minclear',margin,'length',Q[-1][0])
print('scenario',[(q['crossfall_cap_after_transition_pct'],q['max_fill_allowance_m'],q['max_cut_allowance_m'],round(q['prefix_length_m'],2),q['complete'],round(q['max_fill_m'],2),round(q['max_cut_m'],2))for q in scenarios]);print('lots',serves,'SHA',sha(out))


