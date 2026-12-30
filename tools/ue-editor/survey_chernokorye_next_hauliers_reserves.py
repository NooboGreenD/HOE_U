"""Read-only ACTUAL Hauliers future route + five conditional parcel survey; never placement or route approval."""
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
def section(q):
 x,y=q['p'];tx,ty=q['t'];N=(-ty,tx);out=[]
 for o in(-4.3,-3.78,-2.4,0.,2.4,3.78,4.3):
  a,b=x+N[0]*o,y+N[1]*o;g=ground(a,b);hh=trace(a,b,[]);hc=trace(a,b,[],cx=True)
  visible=info(hh);other=hh and hh[9]not in land and abs(local(hh[5])[2]-g)>.05
  expected_existing=q['s']<=10.35 and hh and hh[9].get_actor_label()in('C1WestT_HauliersStub','C1WestT_Surface','C1WestT_Curbs')
  if other and not expected_existing:report['issues'].append({'route_station_m':q['s'],'offset':o,'actual_occupied':visible})
  out.append({'offset_m':o,'xy':[a,b],'ground_z':g,'actual_top_simple':visible,'actual_top_complex':info(hc),'old_proposed_center_z':q['center'],'estimated_old_center_minus_ground':q['center']-g})
 return {'station_m':q['s'],'center_xy':[x,y],'cross_section':out,'actual_crossfall_pct':100*abs(out[5]['ground_z']-out[1]['ground_z'])/7.56,'old_profile_center_z':q['center'],'future_not_built':q['s']>10.35}
# <=1m longitudinal pitch along whole future Hauliers plan, both margin and carriage/shoulder edges.
chosen=[rows[i]for i in range(0,len(rows),2)]
if chosen[-1]!=rows[-1]:chosen.append(rows[-1])
if max(b['s']-a['s']for a,b in zip(chosen,chosen[1:]))>1.05:chosen=rows
for q in chosen:report['route_sections'].append(section(q))
route=report['route_sections'];grades=[];len12=0.;len18=0.
for A,B in zip(route,route[1:]):
 d=B['station_m']-A['station_m'];g=100*(B['cross_section'][3]['ground_z']-A['cross_section'][3]['ground_z'])/d;grades.append(abs(g));B['actual_raw_terrain_longitudinal_grade_pct']=g
 if abs(g)>12:len12+=d
 if abs(g)>18:len18+=d
report['route_summary']={'section_count':len(route),'raw_terrain_max_longitudinal_grade_pct':max(grades),'raw_terrain_length_over12m':len12,'raw_terrain_length_over18m':len18,'raw_terrain_max_crossfall_pct':max(a['actual_crossfall_pct']for a in route),'old_profile_grade_not_actual':net['roads']['Hauliers']['max_grade_pct'],'need_native_connected_T_Y_and_min_R14m_actual_solver':True,'no_final_road_grade_or_build_approval':True}
# Existing west-stub seam and east endpoint actual road surfaces, plus entire proposed east merge patch terrain.
def junction(name,center,extent,roadlabels):
 a=[];allowed=[n for n in roadlabels if n in by];only=[o for o in orig if o.get_actor_label()not in allowed]
 for i in range(-extent,extent+1):
  for j in range(-extent,extent+1):
   x=center[0]+i;y=center[1]+j;g=ground(x,y);h=trace(x,y,[]);hr=trace(x,y,only);hc=trace(x,y,only,cx=True)
   a.append({'xy':[x,y],'ground_z':g,'actual_top':info(h),'existing_route_simple':info(hr),'existing_route_complex':info(hc)})
 report['junctions'][name]={'samples':a,'center':center,'extent_m':extent,'existing_route_hits':sum(q['existing_route_simple']is not None and q['existing_route_complex']is not None for q in a),'not_constructed':True}
junction('west_stub_tie_in',[-43.,-7.6],3,['C1WestT_HauliersStub','C1WestT_Surface'])
junction('east_existing_cut',net['east_merge']['existing_cut'],3,['C1Stage2A_EastStreet'])
# Exact proposed junction footprint AABB at 1m grid, conservative survey, not authorization.
poly=net['east_merge']['patch_outer_provisional'];center=[(min(q[0]for q in poly)+max(q[0]for q in poly))/2,(min(q[1]for q in poly)+max(q[1]for q in poly))/2]
extent=math.ceil(max(max(abs(q[j]-center[j])for j in(0,1))for q in poly));junction('east_merge_provisional_zone',center,extent,['C1Stage2A_EastStreet'])
# Conditional lot fit: exact <1m shell/rear ground, proposed verge ground and source profile nearby;
# no claim of actual pavers or approach design until roadway exists.
def parcel(q):
 r={'status':'CONDITIONAL_ONLY_NO_ROAD','terrain_samples':[],'doors':[],'issues':[]};report['lots'][q['id']]=r;W,L=q['footprint_m'];soil=[]
 for kind,coords in [('shell',grid(q,W,L)),('rear',grid(q,W,3.5,dy=L/2+1.75)),('overall',q['whole_source_roof_polygon'])]:
  for x,y in coords:
   g=ground(x,y);h=trace(x,y,[]);hc=trace(x,y,[],cx=True);r['terrain_samples'].append({'zone':kind,'xy':[x,y],'ground_z':g,'actual_top_simple':info(h),'actual_top_complex':info(hc)})
   if kind=='shell':soil.append(g)
   if not h or not hc or ((h[9]not in land or hc[9]not in land)and max(abs(local(h[5])[2]-g),abs(local(hc[5])[2]-g))>.05):r['issues'].append({'actual_occupied':info(h),'xy':[x,y]})
 root=max(soil)+.055;relief=max(soil)-min(soil);r['actual_root_local_xyz']=q['root_local_xyz'][:2]+[root];r['ground_relief_m']=relief;r['root_delta_m']=root-q['root_local_xyz'][2]
 if relief>1.53:r['issues'].append({'engineered_terrace_review':True,'relief_m':relief})
 if abs(r['root_delta_m'])>.10:r['issues'].append({'rederive_root_datum':True})
 for d in q['doors']:
  px,py,pz=d['door_local'];vx,vy,_=d['paver_or_verge'];z=ground(vx,vy);near=min(rows,key=lambda a:math.dist(a['p'],[vx,vy]));run=math.hypot(px-vx,py-vy);threshold=pz+r['root_delta_m'];oldgrade=(threshold-(near['center']+.12))*100/max(.001,run)
  r['doors'].append({'kind':d['kind'],'threshold_local':[px,py,threshold],'provisional_verge_local':[vx,vy,z],'verge_actual_top':info(trace(vx,vy,[])),'nearest_future_profile_station_m':near['s'],'prior_proposed_center_plus_shoulder_z':near['center']+.12,'illustrative_grade_vs_old_profile_pct':oldgrade,'actual_door_to_paver_proof':'NOT POSSIBLE UNTIL ROAD SOLVED/BUILT'})
 rr=min((gap(worldbox(poly),bb),k)for poly in(q['whole_source_roof_polygon'],q['rear_court_polygon'])for k,bb in rail.items());r['actual_rail_AABB_gap_m']=rr
 if rr[0]<15:r['issues'].append({'rail_gap_below_15m':rr})
for q in lots:
 try:parcel(q)
 except Exception:report['lots'].setdefault(q['id'],{})['status']='CONDITIONAL_READONLY_SURVEY_FAILED';report['lots'][q['id']]['error']=traceback.format_exc()
# Conservative rail gap from entire route cross-section strips, exact currently present physical rail AABBs.
boxes=[]
for a,b in zip(route,route[1:]):
 poly=[a['cross_section'][0]['xy'],a['cross_section'][-1]['xy'],b['cross_section'][-1]['xy'],b['cross_section'][0]['xy']]
 boxes.append(worldbox(poly))
report['actual_route_rail_AABB_gap_m']=min((gap(a,b),i,n)for i,a in enumerate(boxes)for n,b in rail.items())
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in actors()}==orig_names
report['status']='ACTUAL_READONLY_ROUTE_SURVEY_COMPLETE_CONDITIONAL_ONLY'
(D/'next_hauliers_actual_route_survey.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('NEXT HAULIERS ACTUAL READONLY SURVEY COMPLETE; route NOT approved '+str(report['route_summary']))
