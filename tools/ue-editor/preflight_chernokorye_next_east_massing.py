"""Read-only ACTUAL East reserve preflight; never spawns/saves/changes actors or packages."""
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
lots=[q for q in plan['lots']if q['road']=='Current_East'];assert 1<=len(lots)<=3
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def actors():return list(sub.get_all_level_actors())
orig=actors();orig_names={a.get_name():a.get_actor_label()for a in orig};by={a.get_actor_label():a for a in orig}
baseline=load(D/'west_massing_saved_snapshot.json');assert len(baseline)==297 and set(v[0]for v in baseline.values())<=set(by), 'Baseline actor missing; re-survey changed city before placement'
assert all(k in by for k in ('C1Stage2A_EastStreet','C1Stage2A_CurbStoneContinuous','C1Stage2A_FittedStone','C1Pilot_Street','C1WestT_Market','C1WestT_HauliersStub','C1RearCourt_WalkwayAndGuards'))
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land
road=by['C1Stage2A_EastStreet'];curb=by['C1Stage2A_CurbStoneContinuous'];onlyroad=[a for a in orig if a!=road];onlycurb=[a for a in orig if a!=curb];landignore=[a for a in orig if a not in land]
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True)
 hh=r[1]if isinstance(r,tuple)else r;return hh.to_tuple()if hh and hh.to_tuple()[0]else None
def info(h):
 return {'actor':h[9].get_actor_label(),'component':h[10].get_name()if h[10]else None,'xyz':local(h[5]),'normal':str(h[6])} if h and h[9]else None
def ground(x,y):
 h=trace(x,y,landignore);hc=trace(x,y,landignore,complex=True)
 assert h and hc and h[9]in land and hc[9]in land,('Landscape missing',x,y)
 a=local(h[5])[2];b=local(hc[5])[2];assert abs(a-b)<.035,('Landscape simple/complex mismatch',x,y,a,b);return a
def pos(q,a,b):
 angle=math.radians(q['yaw_world_deg']-YAW);x,y=q['root_local_xyz'][:2];return x+a*math.cos(angle)-b*math.sin(angle),y+a*math.sin(angle)+b*math.cos(angle)
def grid(q,W,L,pitch=1.0,dy=0):
 nx,ny=math.ceil(W/pitch),math.ceil(L/pitch)
 return [pos(q,-W/2+W*i/nx,dy-L/2+L*j/ny)for i in range(nx+1)for j in range(ny+1)]
def capsule(A,B,ignore): 
 r=u.SystemLibrary.capsule_trace_single(w,at(*A),at(*B),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,ignore,u.DrawDebugTrace.NONE,True);hh=r[1]if isinstance(r,tuple)else r
 return info(hh.to_tuple())if hh and hh.to_tuple()[0]else None
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
def worldbox(poly):
 v=[at(x+dx,y+dy)for x,y in poly for dx in(-.35,.35)for dy in(-.35,.35)]
 return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
physical=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in physical+['W04_Candidate_Train_Network'])
rail={}
for n in physical:
 o,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;rail[n]=[o.x-e.x,o.y-e.y,o.x+e.x,o.y+e.y]
report={'status':'READONLY_CURRENT_EAST_PREFLIGHT','plan_sha256':sha(P),'current_actor_count':len(orig),'baseline_labels_retained':True,'current_umap_sha256':sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap'),'lots':{},'no_save':True,'no_placement':True,'road_actor':road.get_actor_label(),'rail_actual_bounds':rail}
def test(q):
 id=q['id'];W,L=q['footprint_m'];r={'status':'INCOMPLETE','ground':[],'road_and_threshold':[],'actual_asset_check':[],'issues':[]};report['lots'][id]=r
 # Actual read-only imported-part validation; source pivots not reauthored here.
 importreport=load(ART/q['catalog_folder']/'UE_import_validation.json');assert importreport['status'].startswith('IMPORT PASS')
 for p in q['source_parts']:
  pp=importreport['parts'][p['name']];mesh=u.load_asset(pp['asset']);assert mesh
  box=mesh.get_bounding_box();got=[box.min.x,box.min.y,box.min.z,box.max.x,box.max.y,box.max.z]
  assert max(abs(a-b)for a,b in zip(got,pp['bounds_cm']))<=.25 and pp['relative_pivot_cm']==[100*p['pivot_source_m'][0],-100*p['pivot_source_m'][1],100*p['pivot_source_m'][2]]
  r['actual_asset_check'].append({'part':p['name'],'asset':mesh.get_path_name(),'bounds_cm':got,'pivot_cm':pp['relative_pivot_cm']})
 # Terrain sample every <=1m, plus full roof/trim perimeter and 3.5m rear light/court reserve. Include all actual occupied hits.
 soil=[];blocked=[]
 for kind,coords in [('shell',grid(q,W,L)),('rear',grid(q,W,3.5,dy=L/2+1.75)),('full_roof_boundary',q['whole_source_roof_polygon'])]:
  for x,y in coords:
   z=ground(x,y);a=trace(x,y,[]);b=trace(x,y,[],complex=True);rec={'zone':kind,'xy':[x,y],'ground_z':z,'current_top_simple':info(a),'current_top_complex':info(b)};r['ground'].append(rec)
   if kind=='shell':soil.append(z)
   if not a or not b or ((a[9]not in land or b[9]not in land)and max(abs(local(a[5])[2]-z),abs(local(b[5])[2]-z))>.05):blocked.append(rec)
 root=max(soil)+.055;relief=max(soil)-min(soil);r['actual_root_local_xyz']=q['root_local_xyz'][:2]+[root];r['ground_relief_m']=relief;r['root_delta_m']=root-q['root_local_xyz'][2]
 if blocked:r['issues'].append({'actual_occupancy':blocked[:10],'count':len(blocked)})
 if relief>1.53 or abs(r['root_delta_m'])>.10:r['issues'].append({'actual_terrain_fit':'REPLAN','relief':relief,'root_delta':r['root_delta_m']})
 # Portal direction is front -Y rotated; execute exact actual current road edge probes in 3 lanes per aperture.
 angle=math.radians(q['yaw_world_deg']-YAW);normal=(math.sin(angle),-math.cos(angle));lateral=(math.cos(angle),math.sin(angle))
 frontage=[];allpolys=[q['whole_source_roof_polygon'],q['rear_court_polygon']]
 for port in q['doors']:
  px,py,pz=port['door_local'];threshold=pz+r['root_delta_m'];width,height=port['door_clear_m'];cargo=port['kind']in ('work_bay','open shop/service bay');half=max(.18,width/2-.12);lanes=[]
  for offset in(-half,0.,half):
   A=(px+lateral[0]*offset,py+lateral[1]*offset);scan=[];edge=None
   def sample(d):
    x,y=A[0]+normal[0]*d,A[1]+normal[1]*d;hs=trace(x,y,onlyroad);hc=trace(x,y,onlyroad,complex=True)
    valid=hs and hc and hs[9]==road and hc[9]==road and abs(local(hs[5])[2]-local(hc[5])[2])<.035
    return valid,x,y,hs,hc
   previous=0.
   for i in range(1,151):
    dist=i*.10;ok,x,y,hs,hc=sample(dist)
    if i%5==0 or ok:scan.append({'distance_m':dist,'simple':info(hs),'complex':info(hc)})
    if ok:
     a=previous;b=dist
     for _ in range(5):
      m=(a+b)/2
      if sample(m)[0]:b=m
      else:a=m
     _,x,y,hs,hc=sample(b);z=local(hs[5])[2];full=trace(x,y,[]);fullc=trace(x,y,[],complex=True);cover=trace(x,y,onlycurb)
     edge={'distance_m':b,'xyz':[x,y,z],'road_simple':info(hs),'road_complex':info(hc),'visible_top':info(full),'visible_top_complex':info(fullc),'curb_at_edge':info(cover)}
     break
    previous=dist
   rec={'offset_m':offset,'edge':edge,'sparse_scan':scan}
   if edge:
    run=edge['distance_m'];rise=threshold-edge['xyz'][2];rec.update(run_m=run,rise_m=rise,linear_grade_pct=100*rise/max(.001,run))
    if not edge['visible_top'] or edge['visible_top']['actor']!=road.get_actor_label()or not edge['visible_top_complex']or edge['visible_top_complex']['actor']!=road.get_actor_label():r['issues'].append({'portal':port['kind'],'ambiguous_actual_road_edge':edge})
    # Current access pocket soil and existing structures; final support not built. Detect obstruction and actual clearance.
    rg=[]
    for i in range(max(2,math.ceil(run/.25))+1):
     d=run*i/max(2,math.ceil(run/.25));x,y=A[0]+normal[0]*d,A[1]+normal[1]*d;g=ground(x,y);hh=trace(x,y,[])
     rg.append({'distance_m':d,'ground_z':g,'current_top':info(hh)})
     if d<run-.20 and hh and hh[9]not in land and hh[9]!=road and abs(local(hh[5])[2]-g)>.05:r['issues'].append({'portal_access_occupied':info(hh)})
    rec['access_ground_samples']=rg
    rec['airspace_capsule_hit']=capsule((A[0],A[1],threshold+1.12),(edge['xyz'][0],edge['xyz'][1],edge['xyz'][2]+1.12),land)
    if rec['airspace_capsule_hit']:r['issues'].append({'portal':port['kind'],'current_airspace_obstruction':rec['airspace_capsule_hit']})
   else:r['issues'].append({'portal':port['kind'],'missing_exact_road_edge_lane':offset})
   lanes.append(rec)
  widthgrade=max((abs(x['linear_grade_pct'])for x in lanes if x['edge']),default=1e9);maxrise=max((x['rise_m']for x in lanes if x['edge']),default=1e9);minrun=min((x['run_m']for x in lanes if x['edge']),default=0.)
  n=math.ceil(max(0,maxrise)/.17)if maxrise<1e6 else 999;need=1.2+n*.26
  mode='CARGO_RAMP'if cargo and widthgrade<=12.5 else 'PEDESTRIAN_STRAIGHT_STEPS_OR_LEVEL_RAMP'if not cargo and need<=minrun-.10 else 'REPLAN_PARALLEL_OR_TERRACE'
  if mode=='REPLAN_PARALLEL_OR_TERRACE':r['issues'].append({'portal':port['kind'],'approach_replan':{'actual_max_grade':widthgrade,'actual_max_rise':maxrise,'run':minrun,'straight_stair_min_run':need,'cargo':cargo}})
  r['road_and_threshold'].append({'portal':port['kind'],'door_threshold_local':[px,py,threshold],'clear_width_m':width,'clear_height_m':height,'lanes':lanes,'actual_nominal_access_mode':mode,'future_support_and_built_capsule_proof_required':True})
  if all(l['edge']for l in lanes):allpolys.append([[px+lateral[0]*(-width/2),py+lateral[1]*(-width/2)],lanes[0]['edge']['xyz'][:2],lanes[-1]['edge']['xyz'][:2],[px+lateral[0]*(width/2),py+lateral[1]*(width/2)]])
 rr=min((gap(worldbox(poly),bounds),n)for poly in allpolys for n,bounds in rail.items());r['actual_rail_AABB_gap_m']=rr
 if rr[0]<15:r['issues'].append({'rail_gap_below_15m':rr})
 r['status']='ACTUAL_READONLY_PREFLIGHT_PASS_NOT_PLACEMENT_APPROVAL'if not r['issues']else'ACTUAL_READONLY_PREFLIGHT_REPLAN_REQUIRED'
for q in lots:
 try:test(q)
 except Exception:report['lots'].setdefault(q['id'],{})['status']='ACTUAL_READONLY_PREFLIGHT_FAILED';report['lots'][q['id']]['error']=traceback.format_exc()
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in actors()}==orig_names
report['status']='READONLY_COMPLETE_NOT_PLACEMENT' 
(D/'next_east_massing_actual_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('NEXT EAST READONLY COMPLETE '+str([(id,v['status'])for id,v in report['lots'].items()]))
