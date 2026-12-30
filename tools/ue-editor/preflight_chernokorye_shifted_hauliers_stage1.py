"""Read-only shifted Hauliers stage 1 live re-probe; never placement or route approval."""
import unreal as u,json,math,os,hashlib,traceback
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1' and os.environ.get('HOE_C1_NEXT_MASS_READONLY')=='1'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';ART=R/'tools/art/w04/house_catalog_candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=DOC/'chernokorye-lower-massing-next-reserves-v1.json';assert sha(P)==os.environ.get('HOE_C1_NEXT_PLAN_SHA','').upper();plan=load(P)
assert plan['baseline_map_sha256']=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326' and plan['baseline_actor_count']==297
assert sha(D/'west_massing_saved_snapshot.json')==plan['baseline_snapshot_sha256'] and sha(DOC/'chernokorye-rear-court-infill-v3.json')==plan['rear_infill_v3_sha256']
assert sha(D/'lower_posad_stage2_candidate_survey.json')==plan['survey_sha256']
for folder,h in plan['source_manifest_sha256'].items():assert sha(ART/folder/'manifest.json')==h
lots=[q for q in plan['lots']if q['road']=='Future_Hauliers'];assert len(lots)==5
net=load(DOC/'chernokorye-lower-street-network-v3.json');rows=net['roads']['Hauliers']['rows'];assert len(rows)>100
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def actors():return list(sub.get_all_level_actors())
orig=actors();orig_names={a.get_name():a.get_actor_label()for a in orig};by={a.get_actor_label():a for a in orig}
assert set(v[0]for v in load(D/'west_massing_saved_snapshot.json').values())<=set(by)
assert all(n in by for n in ('C1WestT_HauliersStub','C1WestT_Surface','C1Stage2A_EastStreet','C1WestT_Market','C1RearCourt_WalkwayAndGuards'))
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land]
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ignore,high=180.,low=-180.,cx=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,cx,ignore,u.DrawDebugTrace.NONE,True)
 hh=r[1]if isinstance(r,tuple)else r;return hh.to_tuple()if hh and hh.to_tuple()[0]else None
def info(h):return {'actor':h[9].get_actor_label(),'component':h[10].get_name()if h[10]else None,'xyz':local(h[5]),'normal':str(h[6])} if h and h[9]else None
def ground(x,y):
 h=trace(x,y,ign);hc=trace(x,y,ign,cx=True)
 assert h and hc and h[9]in land and hc[9]in land,('Landscape missing',x,y)
 a=local(h[5])[2];b=local(hc[5])[2];assert abs(a-b)<.035,('Landscape disagreement',x,y,a,b);return a
def pos(q,a,b):
 angle=math.radians(q['yaw_world_deg']-YAW);x,y=q['root_local_xyz'][:2];return x+a*math.cos(angle)-b*math.sin(angle),y+a*math.sin(angle)+b*math.cos(angle)
def grid(q,W,L,pitch=1.,dy=0):
 nx,ny=math.ceil(W/pitch),math.ceil(L/pitch);return [pos(q,-W/2+W*i/nx,dy-L/2+L*j/ny)for i in range(nx+1)for j in range(ny+1)]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
def worldbox(poly):
 v=[at(x+dx,y+dy)for x,y in poly for dx in(-.35,.35)for dy in(-.35,.35)]
 return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
physical=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in physical+['W04_Candidate_Train_Network'])
rail={}
for n in physical:
 o,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;rail[n]=[o.x-e.x,o.y-e.y,o.x+e.x,o.y+e.y]
report={'status':'READONLY_FUTURE_ROUTE_AND_CONDITIONAL_PARCELS','plan_sha256':sha(P),'actual_actor_count':len(orig),'network_sha256':sha(DOC/'chernokorye-lower-street-network-v3.json'),'current_umap_sha256':sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap'),'route_not_built':True,'no_placement':True,'no_save':True,'route_sections':[],'junctions':{},'lots':{},'issues':[]}
OPT=DOC/'chernokorye-hauliers-route-optimization-v1.json'
assert sha(OPT)==os.environ.get('HOE_C1_SHIFTED_HAULIERS_SHA','').upper();opt=load(OPT)
assert opt['baseline_plan_sha256']==sha(P) and opt['actual_survey_sha256']==sha(D/'next_hauliers_actual_route_survey.json')
assert opt['analytic_fillet_radius_m']>=14.
# Require explicitly validated latest baseline, not a version number.
mh=report['current_umap_sha256']
if mh==plan['baseline_map_sha256']:
 assert len(orig)==297 and set(v[0]for v in load(D/'west_massing_saved_snapshot.json').values())==set(by)
else:
 rp=Path(os.environ['HOE_C1_NEXT_REBASELINE_REPORT'])
 assert sha(rp)==os.environ['HOE_C1_NEXT_REBASELINE_SHA'].upper()
 rb=load(rp);assert rb['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and rb['old_map_sha256']==plan['baseline_map_sha256'] and rb['current_map_sha256']==mh
 assert sha(Path(rb['current_snapshot_path']))==rb['current_snapshot_sha256'] and rb['current_actor_count']==len(orig)
 assert set(v[0]for v in load(Path(rb['current_snapshot_path'])).values())==set(by)
report.update(status='SHIFTED_STAGE1_ACTUAL_READONLY_IN_PROGRESS',optimization_sha256=sha(OPT),scope='temporary controlled dead-end ONLY, no permanent work or turning geometry approved',route_sections=[],issues=[])
Q=[q for q in opt['new_horizontal_sections'] if q['s']<=52.00001]
assert 51.7<Q[-1]['s']<51.8 and Q[0]['xy']==[-43.,-7.6] and Q[0]['t']==[0.,-1.]
offsets=(-4.3,-3.78,-3.6,-2.4,-1.2,0.,1.2,2.4,3.6,3.78,4.3)
only_stub=[a for a in orig if a.get_actor_label() not in ('C1WestT_HauliersStub','C1WestT_Surface')]
for i,q in enumerate(Q):
 x,y=q['xy'];tx,ty=q['t'];N=(-ty,tx);out=[]
 for o in offsets:
  a,b=x+N[0]*o,y+N[1]*o;g=ground(a,b);hs=trace(a,b,[]);hc=trace(a,b,[],cx=True)
  visible=info(hs);other=any(h is None or(h[9]not in land and abs(local(h[5])[2]-g)>.05)for h in(hs,hc))
  expected=i==0 and hs and hc and hs[9].get_actor_label() in ('C1WestT_HauliersStub','C1WestT_Surface','C1WestT_Curbs') and hc[9].get_actor_label() in ('C1WestT_HauliersStub','C1WestT_Surface','C1WestT_Curbs')
  if other and not expected:report['issues'].append({'s':q['s'],'offset':o,'simple':info(hs),'complex':info(hc)})
  p={'offset':o,'xy':[a,b],'ground_z':g,'actual_simple':info(hs),'actual_complex':info(hc)}
  if i==0:p.update(stub_simple=info(trace(a,b,only_stub)),stub_complex=info(trace(a,b,only_stub,cx=True)))
  out.append(p)
 report['route_sections'].append({'s':q['s'],'xy':q['xy'],'t':q['t'],'cross_section':out})
secs=report['route_sections']
# Validate measured tie only inside existing carriage width; no requirement that shoulder beyond stub exists.
seam=[r for r in secs[0]['cross_section'] if abs(r['offset'])<=2.4]
seam_ok=all(q['stub_simple'] and q['stub_complex'] and abs(q['stub_simple']['xyz'][2]-q['stub_complex']['xyz'][2])<.025 for q in seam)
z0=next(q for q in seam if q['offset']==0.)['stub_simple']
center=z0['xyz'][2] if z0 else opt['actual_west_stub_tie']['existing_route_simple']['xyz'][2];seam_ok=seam_ok and bool(z0) and abs(center-opt['actual_west_stub_tie']['existing_route_simple']['xyz'][2])<.025
l,r=seam[0]['stub_simple'],seam[-1]['stub_simple'];K=(r['xyz'][2]-l['xyz'][2])/4.8 if l and r else opt['west_native_crossfall_pct_from_actual_edge_samples']/100.
report['west_tie']={'center_z':center,'measured_crossfall_pct':K*100,'all_carriage_offsets_match':seam_ok,'tangent':[0.,-1.]}
# Raw feasible envelope at measured 7.2m support width, 35mm minimum above soil.
# No smooth-native approval: interval only. Grade step and seam deviation reported.
lim=[];ks=[];targets=[];reach=[];stop=None
for i,q in enumerate(secs):
 data=[v for v in q['cross_section'] if abs(v['offset'])<=3.60001];g=[v['ground_z']for v in data];oo=[v['offset']for v in data]
 k=max(-.04,min(.04,(g[-1]-g[0])/7.2));b=min(1.,q['s']/10.);k=(1-b)*K+b*k;ks.append(k)
 lo=max(z-k*o+.035 for z,o in zip(g,oo));hi=min(z-k*o+.85 for z,o in zip(g,oo));lim.append([lo,hi]);targets.append(max(g[len(g)//2]+.0435,lo))
 if i==0:reach.append([center,center]);continue
 ds=q['s']-secs[i-1]['s'];L=max(lo,reach[-1][0]-.12*ds);U=min(hi,reach[-1][1]+.12*ds)
 if L>U:stop={'s':q['s'],'required':[lo,hi],'reach':[L,U]};break
 reach.append([L,U])
j=len(reach)-1;Z=[0.]*(j+1);Z[j]=min(reach[j][1],max(reach[j][0],targets[j]))
for i in range(j-1,-1,-1):
 ds=secs[i+1]['s']-secs[i]['s'];L=max(reach[i][0],Z[i+1]-.12*ds);U=min(reach[i][1],Z[i+1]+.12*ds);Z[i]=min(U,max(L,targets[i]))
grades=[];fills=[]
for i,z in enumerate(Z):
 q=secs[i];q.update(nominal_center_z=z,nominal_crossfall_pct=ks[i]*100,feasible_interval=lim[i])
 if i:
  grades.append(100*(z-Z[i-1])/(q['s']-secs[i-1]['s']))
  fills.extend(z+ks[i]*p['offset']-p['ground_z']for p in q['cross_section'] if abs(p['offset'])<=3.60001)
report['actual_feasibility']={'complete':stop is None,'stop':stop,'max_abs_grade_pct':max(map(abs,grades),default=0),'max_grade_step_pct':max((abs(x-y)for x,y in zip(grades,grades[1:])),default=0),'max_fill_m':max(fills,default=0),'min_clearance_m':min(fills,default=0),'native_profile_smoothing_required':True}
boxes=[worldbox([a['cross_section'][0]['xy'],a['cross_section'][-1]['xy'],b['cross_section'][-1]['xy'],b['cross_section'][0]['xy']])for a,b in zip(secs,secs[1:])]
report['actual_route_rail_AABB_gap_m']=min((gap(a,b),i,n)for i,a in enumerate(boxes)for n,b in rail.items())
# Terminal is not a permanent turning head: probe clear extension only, require barricade and separate emergency/turning review.
last=Q[-1];tx,ty=last['t'];N=(-ty,tx);x,y=last['xy'];terminal=[]
for d in(0.,1.,2.,3.,4.,5.,6.):
 for o in(-4.3,-2.4,0.,2.4,4.3):
  a,b=x+tx*d+N[0]*o,y+ty*d+N[1]*o;g=ground(a,b);h=trace(a,b,[]);hc=trace(a,b,[],cx=True)
  terminal.append({'forward_m':d,'offset_m':o,'xy':[a,b],'ground_z':g,'simple':info(h),'complex':info(hc),'clear':bool(h and hc and all(v[9]in land or abs(local(v[5])[2]-g)<=.05 for v in(h,hc)))})
report['terminal']={'endpoint':last['xy'],'station_m':last['s'],'ahead_survey':terminal,'safe_turn_not_proven':True,'temporary_barrier_required':True,'permanent_connection_not_approved':True}
report['conditional_lots']=[q for q in opt['served_conditional_lots'] if q['frontage_inside_preferred_prefix']]
assert dirty()==([],[]) and {a.get_name():a.get_actor_label()for a in actors()}==orig_names and sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')==mh
report['status']='SHIFTED_STAGE1_READONLY_COMPLETE_NOT_APPROVAL'
report['screen']='FEASIBLE_ENVELOPE_ONLY_REQUIRES_NATIVE_SMOOTHING_AND_CONTROLLED_END' if seam_ok and not stop and not report['issues'] and report['actual_route_rail_AABB_gap_m'][0]>=15 else 'REPLAN_REQUIRED'
(D/'shifted_hauliers_stage1_actual_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('SHIFTED HAULIERS STAGE1 '+report['screen']+' '+str(report['actual_feasibility']))