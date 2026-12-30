"""Opt-in bounded peripheral woodland visual framing. Uses only current actual eligible mature oak survey sites. No assets generated, no terrain edit, no random forest, no auto save."""
import unreal as u,json,math,os,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLAN=R/'docs/w04/chernokorye-peripheral-woodland-framing-v3.json';assert sha(PLAN)=='5FD3725DB1D012C9B4671D8DB244D41227D408F9E194C86744A05AB9B6BD2FA8';plan=json.load(open(PLAN));assert len(plan['trees'])==40;assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ['HOE_C1_WOODLAND_ACTION'];assert ACTION in('preflight','assemble','readback');survey=Path(os.environ['HOE_C1_WOODLAND_SURVEY_PATH']);assert survey.parent==D and sha(survey)==os.environ['HOE_C1_WOODLAND_SURVEY_SHA256'].upper();sv=json.load(open(survey));assert sv['status']=='PERIPHERAL_WOODLAND_ACTUAL_SURVEY_COMPLETE_NO_PLACEMENT' and sv['plan_sha256']==sha(PLAN) and not sv['unresolved_components'];selected=[v for v in sv['tree_proofs']if v['eligible']];assert 30<=len(selected)<=40 and len(selected)==sv['eligible_count'] and 3<=len({v['group']for v in selected})<=4 and {v['group']for v in selected}<={v['name']for v in plan['zones']};labels=[v['label']for v in selected];assert len(labels)==len(set(labels));MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start=sha(MP);assert start==os.environ['HOE_C1_WOODLAND_BASELINE_MAP_SHA256'].upper();basepath=Path(os.environ['HOE_C1_WOODLAND_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_WOODLAND_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());extra_labels={v[0]for k,v in baseline.items()if k not in before315};assert len(extra_labels)==int(os.environ['HOE_C1_WOODLAND_BASELINE_EXTRA_COUNT'])and hashlib.sha256('|'.join(sorted(extra_labels)).encode('utf-8')).hexdigest().upper()==os.environ['HOE_C1_WOODLAND_BASELINE_EXTRA_SHA256'].upper()
if ACTION!='readback':assert sv['map_sha256']==start and sv['baseline_sha256']==sha(basepath)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};assert all((n in by)==(ACTION=='readback')for n in labels);land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;landname={a.get_actor_label()for a in land};ignore_land=[a for a in orig if a not in land];ignore_new=[a for a in orig if a.get_actor_label()in labels];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);x0,y0,z0,YAW=plan['frame_cm_yaw'];created=[]
def frame(o,yaw):
 c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw));ox,oy,oz=o
 def at(x,y,z=0):return V(ox+100*(x*c-y*s),oy+100*(x*s+y*c),oz+100*z)
 def local(v):X,Y=(v.x-ox)/100,(v.y-oy)/100;return [X*c+Y*s,Y*c-X*s,(v.z-oz)/100]
 return at,local
at,local=frame((x0,y0,z0),YAW);assert math.dist(local(at(2.1,-3.4,5.6)),[2.1,-3.4,5.6])<1e-8

def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,map_sha256=start,baseline_sha256=sha(basepath),plan_sha256=sha(PLAN),survey_sha256=sha(survey),new_actor_labels=labels,new_asset_packages=[],trees=[],actual_eligible_count=len(selected),visual_only=True,no_collision=True,no_terrain_change=True,no_auto_save=True,selected_exact_actual=True);CAT={}
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(world,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;return dict(actor=raw[9].get_actor_label(),xyz=local(raw[5]))if raw and raw[9]else None
for code,q in sv['asset_catalog'].items():
 if not any(t['species']==code for t in selected):continue
 assert q['passed'];asset=u.load_asset(q['asset']);assert asset;file=R/'HOE/Content'/(q['asset'].removeprefix('/Game/')+'.uasset');assert sha(file)==q['sha256']==plan['asset_catalog'][code]['sha256'];bb=asset.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];assert max(abs(a-b)for v,q0 in zip(bounds,q['bounds_cm'])for a,b in zip(v,q0))<.10 and asset.get_num_triangles(0)==q['actual_render_triangles'];CAT[code]=asset
report['asset_sha256']={k:sv['asset_catalog'][k]['sha256']for k in CAT}
def check_site(t):
 assert t['eligible'] and not t['reasons'] and t['actual_root_slope_max_pct']<=30 and t['actual_crown_exclusion_margin_m'][0]>=0 and t['explicit_reserve_margin_m'][0]>=0;root=[];burial=[]
 for r in t['actual_root_ring']:
  x,y=r['xy'];g=r['actual_terrain']['terrain_complex']['xyz'][2];h=trace(x,y,ignore_land);hc=trace(x,y,ignore_land,complex=True);top=trace(x,y,ignore_new);tc=trace(x,y,ignore_new,complex=True);assert h and hc and top and tc and all(v['actor']in landname for v in(h,hc,top,tc)) and max(abs(v['xyz'][2]-g)for v in(h,hc))<.005,('actual root support changed',t['label'],r,h,hc,top,tc);v=hc['xyz'][2]-r['root_local_z']-t['root_z'];burial.append(v);root.append(dict(xy=[x,y],terrain_z=g,burial_m=v))
 assert min(burial)>=.10-1e-7 and max(burial)<=.90+1e-7;foot=[]
 for p in sv['points']:
  if not any(q.startswith(t['label']+':')for q in p['tags']):continue
  x,y=p['xy'];g=p['terrain_complex']['xyz'][2];h=trace(x,y,ignore_land);hc=trace(x,y,ignore_land,complex=True);top=trace(x,y,ignore_new);tc=trace(x,y,ignore_new,complex=True);assert h and hc and top and tc and all(v['actor']in landname for v in(h,hc,top,tc)) and max(abs(v['xyz'][2]-g)for v in(h,hc))<.005,('actual planned crown/footprint changed',t['label'],x,y,h,hc,top,tc);foot.append(dict(xy=[x,y],terrain_z=g))
 assert len(foot)==t['survey_point_count'];return dict(label=t['label'],group=t['group'],species=t['species'],asset=sv['asset_catalog'][t['species']]['asset'],xy=t['xy'],root_z=t['root_z'],uniform_scale=t['uniform_scale'],yaw_world=YAW+t['local_yaw_deg'],root= root,footprint=foot,actual_crown_radius_m=t['actual_crown_radius_m'],height_m=t['height_m'],root_burial_minmax_m=[min(burial),max(burial)],actual_root_slope_max_pct=t['actual_root_slope_max_pct'],actual_crown_exclusion_margin_m=t['actual_crown_exclusion_margin_m'],explicit_reserve_margin_m=t['explicit_reserve_margin_m'])
report['trees']=[check_site(t)for t in selected];assert dirty()==([],[])and sha(MP)==start and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
STEM='peripheral_woodland_v2'
if ACTION=='preflight':
 report['status']='PERIPHERAL_WOODLAND_PREFLIGHT_PASS_NO_PLACEMENT';out=D/(STEM+'_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(labels),out)
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_WOODLAND_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_WOODLAND_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_WOODLAND_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_WOODLAND_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='PERIPHERAL_WOODLAND_PREFLIGHT_PASS_NO_PLACEMENT'and pr['map_sha256']==start and pr['baseline_sha256']==sha(basepath)and pr['survey_sha256']==sha(survey)and pr['trees']==json.loads(json.dumps(report['trees']));
 try:
  for t in report['trees']:
   a=sub.spawn_actor_from_class(u.StaticMeshActor,at(*t['xy'],t['root_z']),u.Rotator(yaw=t['yaw_world']));assert a;created.append(a);a.set_actor_label(t['label']);a.set_folder_path('C1 Rebuild/15 Peripheral Woodland/'+t['group']);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(CAT[t['species']]);comp.set_collision_profile_name('NoCollision');a.set_actor_scale3d(V(t['uniform_scale'],t['uniform_scale'],t['uniform_scale']));S(a,'tags',[u.Name('C1_PeripheralWoodland_VisualOnly_NoTerrainEdit')])
  assert len(created)==len(labels);print('PERIPHERAL WOODLAND CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL',len(created))
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()};phys=[];ig=[a for a in current.values()if a not in land];ignore_trees=[a for a in current.values()if a.get_actor_label()in labels]
  for t in report['trees']:
   actor=current[t['label']];comp=actor.get_component_by_class(u.StaticMeshComponent);v=actor.get_actor_scale3d();assert comp.static_mesh==CAT[t['species']]and comp.get_collision_profile_name()=='NoCollision'and math.dist(local(actor.get_actor_location()),t['xy']+[t['root_z']])<.005 and max(abs(x-t['uniform_scale'])for x in(v.x,v.y,v.z))<1e-6 and abs((actor.get_actor_rotation().yaw-t['yaw_world']+180)%360-180)<.01;assert sha(R/'HOE/Content'/(t['asset'].removeprefix('/Game/')+'.uasset'))==report['asset_sha256'][t['species']];roots=[]
   for r in t['root']:
    x,y=r['xy'];g=r['terrain_z'];h=trace(x,y,ig);hc=trace(x,y,ig,complex=True);top=trace(x,y,ignore_trees);assert all(v and v['actor']in landname for v in(h,hc,top))and max(abs(v['xyz'][2]-g)for v in(h,hc))<.005;roots.append(dict(xy=[x,y],terrain_actual_same=True,burial_m=r['burial_m']))
   phys.append(dict(label=t['label'],actual_transform_exact=True,actual_collision_disabled=True,actual_asset_hash_unchanged=True,root_vertices=roots,actual_root_support_unchanged=True))
  assert len(phys)==len(labels);report['physical']=phys;report['status']='PERIPHERAL_WOODLAND_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'PERIPHERAL_WOODLAND_SAVED_READBACK_PASS';out=D/(STEM+('_assembled_unsaved.json'if ACTION=='assemble'else'_saved_readback.json'));assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(phys))
 except Exception:
  (D/(STEM+'_physical_error_'+time.strftime('%Y%m%d_%H%M%S')+'.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and sha(MP)==start and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
