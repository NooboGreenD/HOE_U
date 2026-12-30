"""Root-controlled independent Weavers district road transaction, exact old full snapshots and menu-free input paths."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ['HOE_C1_LINK_QUARTER_ROAD_ROOT_MODE'];assert mode in ('preflight','assemble','readback')
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'assemble_chernokorye_link_quarter_roads.py';P=R.parent.parent/'docs/w04/chernokorye-link-quarter-actual-road-profiles-v1.json';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();assert sha(A)=='BF0F69A239DF52FF5E3D61658C158889DD13181B1DEB344AE04709713FDC842B'and sha(P)==os.environ['HOE_C1_LINK_QUARTER_ROAD_PLAN_SHA'].upper()
root=R.parent.parent;mapfile=root/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
normalize=lambda v:re.sub(r'0x[0-9A-Fa-f]+','0xADDR',str(v));G=lambda a,p:a.get_editor_property(p)
# Preserve exact compatible root snapshot schema + stronger live component/actor state as a second independent comparison.
def snap(a):
 rows=[]
 for c in a.get_components_by_class(u.SceneComponent):
  row=[c.get_name(),c.get_class().get_path_name(),normalize(c.get_world_transform())]
  if isinstance(c,u.StaticMeshComponent):
   m=G(c,'static_mesh');row += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]]
   if isinstance(c,u.InstancedStaticMeshComponent):
    n=c.get_instance_count();row += [n,[normalize(c.get_instance_transform(i,False)) for i in range(n)]]
  if isinstance(c,u.LightComponent):
   props={}
   for k in ('intensity','light_color','temperature','use_temperature','cast_shadows','attenuation_radius','source_radius','source_length'):
    try:props[k]=normalize(G(c,k))
    except Exception:pass
   row += [props]
  rows.append(row)
 return [a.get_actor_label(),a.get_class().get_path_name(),normalize(a.get_actor_transform()),sorted(rows,key=lambda x:x[0])]
def extra(a):
 props={};rows=[]
 for k in ('tags','hidden','is_editor_only_actor','actor_enable_collision'):
  try:props[k]=normalize(G(a,k))
  except Exception:pass
 for k in ('get_actor_enable_collision','is_hidden'):
  try:props[k]=normalize(getattr(a,k)())
  except Exception:pass
 for c in a.get_components_by_class(u.SceneComponent):
  v={}
  for k in ('mobility','visible','hidden_in_game','cast_shadow','collision_profile_name','collision_enabled'):
   try:v[k]=normalize(G(c,k))
   except Exception:pass
  for k in ('is_visible','get_collision_enabled','get_collision_profile_name','get_num_sections'):
   try:v[k]=normalize(getattr(c,k)())
   except Exception:pass
  if isinstance(c,u.MeshComponent):v['materials']=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]
  if isinstance(c,u.SplineComponent):
   n=c.get_number_of_spline_points();v['spline_points']=[normalize(c.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)];v['spline_tangents']=[normalize(c.get_tangent_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)]
  rows.append([c.get_name(),c.get_class().get_path_name(),v])
 # Native road properties/reflected profile exact snapshot, not mutable copy assumptions.
 if isinstance(a,u.HOERoadProfileActor):
  for k in ('profile','terrain_fit','rebuild_on_construction','last_build_valid','road_collision'):
   try:props[k]=normalize(G(a,k))
   except Exception:pass
 if a.get_actor_label()=='C1HauliersStage1_NativeSource':
  props['explicit_authored_cross_sections']=[list(G(q,'top_z_cm'))for q in G(a,'authored_cross_sections')];props['uv_origin_cm']=G(a,'uv_origin_cm')
 return [props,sorted(rows,key=lambda x:x[0])]
def actors():return {a.get_name():snap(a) for a in sub.get_all_level_actors()}
def extras():return {a.get_name():extra(a) for a in sub.get_all_level_actors()}
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
def exact(p):return json.loads(p.read_text(encoding='utf8'))
def save_json(p,value):assert not p.exists(),('refuse overwrite verified record',str(p));p.write_text(json.dumps(value,indent=2),encoding='utf8')
rb=Path(os.environ['HOE_C1_LINK_QUARTER_ROAD_REBASELINE_REPORT']);assert rb.parent==D and sha(rb)==os.environ['HOE_C1_LINK_QUARTER_ROAD_REBASELINE_SHA'].upper();r=exact(rb);assert r['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT';oldcore=Path(r['current_snapshot_path']);oldextra=Path(r['current_extra_path']);assert sha(oldcore)==r['current_snapshot_sha256'] and sha(oldextra)==r['current_extra_sha256'];oldbase,oldex=exact(oldcore),exact(oldextra);prior_count=r['current_actor_count'];prior_hash=r['current_map_sha256'];assert len(oldbase)==len(oldex)==prior_count
wc=D/'peripheral_woodland_v3_saved_snapshot.json';we=D/'peripheral_woodland_v3_saved_extra.json';assert sha(wc)=='FD4AB2BF38BC9C4D78B4373A8A864908405035DD8B8718AB59FEB8D373AE5037' and sha(we)=='08228EED885F0B12DAC270319025958D92F676B121A2C31198BC60DB9FFD1DB2';w0,w1=exact(wc),exact(we);assert len(w0)==len(w1)==1447 and all(oldbase.get(k)==v for k,v in w0.items()) and all(oldex.get(k)==v for k,v in w1.items())
S=D/'link_quarter_actual_survey.json';assert sha(S)==os.environ['HOE_C1_LINK_QUARTER_ACTUAL_SURVEY_SHA'].upper();survey=exact(S);assert survey['status']=='READONLY_CURRENT_LINK_QUARTER_SURVEY_NO_PLACEMENT' and survey['map_sha256']==prior_hash and survey['actor_count']==prior_count and survey['snapshot_sha256']==sha(oldcore)and survey['rebaseline_sha256']==sha(rb)
fit=exact(P);assert fit['source_current_map_sha256']==prior_hash and fit['source_current_actor_count']==prior_count and fit['actual_survey_sha256']==sha(S)and fit['source_main_unmodified'];labels={'C1LinkQuarter_'+n for n in ('WestArcA','WestArcB','WestCourtLink','EastRow')};asset_packages={'/Game/HOE/World/West/Chernokorye/RebuildPilot/LinkQuarterRoads/SM_W04_LinkQuarter_'+n for n in ('WestArcA','WestArcB','WestCourtLink','EastRow')};key='link_quarter_roads_v1';sp=D/(key+'_saved_snapshot.json');ep=D/(key+'_saved_extra.json');srp=D/(key+'_saved.json');sourceproof=D/(key+'_assembled_unsaved.json');rbp=D/(key+'_saved_readback.json');vrp=D/(key+'_verified_reload.json')
assert dirty()==([],[])
if mode!='readback':assert sha(mapfile)==prior_hash and all(not u.EditorAssetLibrary.does_asset_exist(p)for p in asset_packages)
else:
 sr=exact(srp);assert sr['status']=='LINK_QUARTER_ROADS_EXPLICIT_SAVE_PASS'and sr['prior_map_sha256']==prior_hash and sr['prior_core_sha256']==sha(oldcore)and sr['prior_extra_sha256']==sha(oldextra)and sr['plan_sha256']==sha(P)and sha(mapfile)==sr['map_sha256']and sha(sp)==sr['saved_snapshot_sha256']and sha(ep)==sr['saved_extra_sha256'];saved_core=exact(sp);saved_extra=exact(ep)
u.EditorPythonScripting.set_keep_python_script_alive(True);state={'handle':None,'start':time.monotonic(),'phase':0,'finish':None,'busy':False,'terminated':False}
def disarm():
 if state['handle']is not None:h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def verify_old_and_new(a,e):
 assert len(a)==len(e)==prior_count+4 and set(oldbase)<=set(a)and set(oldex)<=set(e)and all(a[k]==v for k,v in oldbase.items())and all(e[k]==v for k,v in oldex.items())and {a[k][0]for k in set(a)-set(oldbase)}==labels
def proof_ok(p):
 return p['physical_cells']==fit['total_cells']and len(p['routes'])==4 and set(p['new_actor_labels'])==labels and set(p['new_asset_packages'])==asset_packages and len(p['physical_surface_probes'])==3*p['physical_cells']and len(p['old_source_seams'])==3 and len(p['physical_seam_probes'])>0 and p['walking_capsules']and all(q['clear']for q in p['walking_capsules'])and p['source_main_unmodified']and len(p.get('expected_terminal_guard_hits',[]))==int(any(g['edge'][0]=='cap'for g in p['routes'][3]['guard_intervals']))and not p['traffic_ready']and p['actual_rail_margin_m'][0]>=15.
def source_env(m):
 base=sp if m=='readback'else oldcore;os.environ.update(HOE_C1_LINK_QUARTER_ROAD_ACTION=m,HOE_C1_LINK_QUARTER_ROAD_BASELINE_PATH=str(base),HOE_C1_LINK_QUARTER_ROAD_BASELINE_SHA=sha(base),HOE_C1_LINK_QUARTER_ROAD_BASELINE_MAP_SHA=sha(mapfile))
def tick(dt):
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   a,e=actors(),extras();source_env(mode)
   if mode=='readback':
    assert a==saved_core and e==saved_extra;verify_old_and_new(a,e);os.environ['HOE_C1_LINK_QUARTER_ROAD_ASSEMBLED_REPORT']=str(sourceproof);runpy.run_path(str(A),run_name='__main__');p=exact(rbp);assert p['status']=='LINK_QUARTER_ROADS_SAVED_READBACK_PASS'and proof_ok(p)and actors()==a and extras()==e and dirty()==([],[])and sha(mapfile)==sr['map_sha256'];save_json(vrp,dict(status='LINK_QUARTER_ROADS_INDEPENDENT_RELOAD_PASS',map_sha256=sha(mapfile),core_sha256=sha(sp),extra_sha256=sha(ep),source_readback_sha256=sha(rbp),actor_count=len(a),new_labels=sorted(labels),removed_labels=[]));print('LINK QUARTER ROADS SAVED READBACK PASS',len(a),fit['total_cells']);stop();return
   assert a==oldbase and e==oldex
   if mode=='preflight':
    runpy.run_path(str(A),run_name='__main__');assert actors()==a and extras()==e and dirty()==([],[])and sha(mapfile)==prior_hash;pf=max(D.glob(key+'_actual_preflight_*.json'),key=lambda p:p.stat().st_mtime);f=exact(pf);assert f['status']=='LINK_QUARTER_ROADS_PREFLIGHT_PASS_NO_PLACEMENT'and f['map_sha256']==prior_hash and f['baseline_sha256']==sha(oldcore)and set(f['new_actor_labels'])==labels and set(f['new_asset_packages'])==asset_packages;print('LINK QUARTER ROADS STRICT PREFLIGHT PASS',len(labels),fit['total_cells'],str(pf),sha(pf));stop();return
   assert os.environ.get('HOE_C1_LINK_QUARTER_ROAD_OWNER_APPROVED')=='1'and not any(p.exists()for p in(sp,ep,srp,sourceproof,vrp));pf=Path(os.environ['HOE_C1_LINK_QUARTER_ROAD_PREFLIGHT_PATH']);assert sha(pf)==os.environ['HOE_C1_LINK_QUARTER_ROAD_PREFLIGHT_SHA'].upper();os.environ['HOE_C1_LINK_QUARTER_ROAD_DEFER_VERIFY']='1';ns=runpy.run_path(str(A),run_name='__main__');state['finish']=ns['finish_physical_checks'];assert callable(state['finish']);state['phase']=1;state['start']=time.monotonic();return
  disarm();state['finish']();p=exact(sourceproof);assert p['status']=='LINK_QUARTER_ROADS_PHYSICAL_PASS_UNSAVED'and proof_ok(p);a,e=actors(),extras();verify_old_and_new(a,e);dm,dc=dirty();assert set(dm)=={MAP}and set(dc)==asset_packages,(dm,dc)
  for pkg in sorted(asset_packages):asset=u.load_asset(pkg);assert asset and u.EditorAssetLibrary.save_loaded_asset(asset,False),pkg
  assert level.save_current_level()and a==actors()and e==extras()and dirty()==([],[]);save_json(sp,a);save_json(ep,e);save_json(srp,dict(status='LINK_QUARTER_ROADS_EXPLICIT_SAVE_PASS',map_sha256=sha(mapfile),prior_map_sha256=prior_hash,prior_core_sha256=sha(oldcore),prior_extra_sha256=sha(oldextra),plan_sha256=sha(P),saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),sourceproof_sha256=sha(sourceproof),prior_actor_count=prior_count,total_actor_count=len(a),new_labels=sorted(labels),removed_labels=[],saved_assets=sorted(asset_packages),proof=p));print('LINK QUARTER ROADS EXPLICIT SAVE PASS',len(a),len(labels),fit['total_cells']);stop()
 except Exception:
  (D/(key+'_wrapper_'+mode+'_error_'+time.strftime('%Y%m%d_%H%M%S')+'.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)