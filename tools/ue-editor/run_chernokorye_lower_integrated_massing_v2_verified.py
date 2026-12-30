"""Root-controlled 16 whole house massing transaction, optional exactly two separately verified wall actors. No playable interior certification."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ['HOE_C1_INTEGRATED_ROOT_MODE'];assert mode in ('preflight','assemble','readback')
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'assemble_chernokorye_lower_integrated_massing_v2.py';P=D/'lower_integrated_actual_prefit.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert sha(A)=='5037CF4EA6B553156B70E1DF74267A31F628E4A689F42E845B902FAF4750BB06' and sha(P)=='00BC250E32B45117ECF94584578DB91685FC6C9A0C622B450FAC95EEF332B840'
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
 return [props,sorted(rows,key=lambda x:x[0])]
def actors():return {a.get_name():snap(a) for a in sub.get_all_level_actors()}
def extras():return {a.get_name():extra(a) for a in sub.get_all_level_actors()}
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
def exact(p):return json.loads(p.read_text(encoding='utf8'))
def save_json(p,value):assert not p.exists(),('refuse overwrite verified record',str(p));p.write_text(json.dumps(value,indent=2),encoding='utf8')

oldcore=D/'next_east_two_v3_saved_snapshot.json';oldextra=D/'next_east_two_v3_saved_extra.json';assert sha(oldcore)=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515' and sha(oldextra)=='57117D45BDF1CD24F5E613296D6C9A0470E283833BEAEEA93D9B37A05CD2AD3F';oldbase=exact(oldcore);oldex=exact(oldextra);assert len(oldbase)==len(oldex)==315
fit=exact(P);lots=[q for q in fit['lots']if q['status']=='SUPPORTED_COARSE_MASSING_PREFIT_CONDITIONAL'];assert len(lots)==16
assetbase='/Game/HOE/World/West/Chernokorye/RebuildPilot/IntegratedMassing/';asset_packages={assetbase+'SM_W04_IntegratedMass_'+q['id']+'_Basement' for q in lots};labels={'C1IntegratedMass_'+q['id']+'_'+v['name'].split('_')[-1] for q in lots for v in q['source_manifest_parts']}|{'C1IntegratedMass_'+q['id']+'_Foundation'for q in lots};assert len(labels)==128 and len(asset_packages)==16
wall_expected=set(filter(None,os.environ.get('HOE_C1_INTEGRATED_WALL_PAIR_LABELS','').split('|')));assert len(wall_expected)in(0,2);prior_count=315+len(wall_expected);total=prior_count+128;assert dirty()==([],[])
prior_hash=os.environ['HOE_C1_INTEGRATED_ROOT_PRIOR_MAP_SHA256'].upper();assert (prior_count==315 and prior_hash=='74047D075C23C6C8BBBBBD7B015EF7F54F843B4E66FF85B958597124F4B15884')or(prior_count==317 and prior_hash==os.environ['HOE_C1_INTEGRATED_VERIFIED_WALL_MAP_SHA256'].upper())
prior_core=D/'lower_integrated_mass_ALL16_prior_core.json';prior_extra=D/'lower_integrated_mass_ALL16_prior_extra.json';prior_meta=D/'lower_integrated_mass_ALL16_prior_meta.json';sp=D/'lower_integrated_mass_ALL16_saved_snapshot.json';ep=D/'lower_integrated_mass_ALL16_saved_extra.json';srp=D/'lower_integrated_mass_ALL16_saved.json';sourceproof=D/'lower_integrated_mass_ALL16_v2_assembled_unsaved.json'
if mode!='readback':assert sha(mapfile)==prior_hash and all(not u.EditorAssetLibrary.does_asset_exist(p) for p in asset_packages)
else:
 sr=exact(srp);assert sr['status']=='INTEGRATED_MASS_ALL16_EXPLICIT_SAVE_PASS' and sha(mapfile)==sr['map_sha256'] and sha(sp)==sr['saved_snapshot_sha256'] and sha(ep)==sr['saved_extra_sha256'];saved_core=exact(sp);saved_extra=exact(ep)
u.EditorPythonScripting.set_keep_python_script_alive(True);state={'handle':None,'start':time.monotonic(),'phase':0,'finish':None,'busy':False,'terminated':False,'baseline':None,'extra':None}
def disarm():
 if state['handle']is not None:h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def no_change(b,e):assert actors()==b and extras()==e and dirty()==([],[])
def freeze_prior(b,e):
 assert len(b)==len(e)==prior_count and all(b.get(k)==v for k,v in oldbase.items()) and all(e.get(k)==v for k,v in oldex.items()) and {b[k][0]for k in set(b)-set(oldbase)}==wall_expected
 if prior_meta.exists():m=exact(prior_meta);assert m['map_sha256']==prior_hash and sha(prior_core)==m['core_sha256'] and sha(prior_extra)==m['extra_sha256'] and b==exact(prior_core) and e==exact(prior_extra)
 else:
  save_json(prior_core,b);save_json(prior_extra,e);save_json(prior_meta,dict(map_sha256=prior_hash,core_sha256=sha(prior_core),extra_sha256=sha(prior_extra),actor_count=prior_count,wall_labels=sorted(wall_expected)))
 return b,e
def verify_old_and_new(a,e):
 b=exact(prior_core);x=exact(prior_extra);m=exact(prior_meta);assert sha(prior_core)==m['core_sha256'] and sha(prior_extra)==m['extra_sha256'] and len(b)==prior_count and m['map_sha256']==prior_hash
 assert len(a)==len(e)==total and set(b).issubset(a);new=set(a)-set(b);assert len(new)==128 and {a[k][0]for k in new}==labels
 diff=[b[k][0]for k in b if a.get(k)!=b[k]];exdiff=[b[k][0]for k in x if e.get(k)!=x[k]];assert not diff and not exdiff,(diff,exdiff)
 return new
def proof_ok(p):return p['batch']=='ALL16' and len(p['lot_ids'])==16 and p['asset_part_count']==112 and len(p['part_proof'])==112 and p['all_parts_unit_scale'] and all(q['unit_scale']for q in p['part_proof']) and set(p['new_actor_labels'])==labels and set(p['new_asset_packages'])==asset_packages and len(p['physical_slab_probes'])==400 and len(p['physical_wall_probes'])>=790 and p['placeholder_only'] and not p['playable_entries_certified']
def source_env(p,m):
 os.environ['HOE_C1_INTEGRATED_MASS_ACTION']=m;os.environ['HOE_C1_INTEGRATED_BATCH']='ALL16';os.environ['HOE_C1_INTEGRATED_BASELINE_PATH']=str(p);os.environ['HOE_C1_INTEGRATED_BASELINE_SHA256']=sha(p);os.environ['HOE_C1_INTEGRATED_EXPECTED_MAP_SHA256']=sha(mapfile)
def tick(dt):
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   b=actors();e=extras()
   if mode=='readback':
    assert b==saved_core and e==saved_extra;verify_old_and_new(b,e);source_env(sp,'readback');os.environ['HOE_C1_INTEGRATED_MASS_ASSEMBLED_REPORT']=str(sourceproof);runpy.run_path(str(A),run_name='__main__');no_change(b,e);p=exact(D/'lower_integrated_mass_ALL16_v2_saved_readback.json');assert p['status']=='INTEGRATED_MASS_SAVED_READBACK_PASS' and proof_ok(p);print('INTEGRATED MASS ALL16 INDEPENDENT SAVED RELOAD PASS',len(b));stop();return
   state['baseline'],state['extra']=freeze_prior(b,e);source_env(prior_core,mode)
   if mode=='preflight':
    runpy.run_path(str(A),run_name='__main__');no_change(b,e);pf=max(D.glob('lower_integrated_mass_ALL16_v2_preflight_*.json'),key=lambda p:p.stat().st_mtime);p=exact(pf);assert p['status']=='INTEGRATED_MASS_PREFLIGHT_PASS_NO_PLACEMENT' and p['map_sha256']==prior_hash and p['baseline_sha256']==sha(prior_core) and set(p['new_actor_labels'])==labels and set(p['new_asset_packages'])==asset_packages;print('INTEGRATED MASS ALL16 STRICT PREFLIGHT PASS',len(b),str(pf),sha(pf));stop();return
   assert os.environ.get('HOE_C1_INTEGRATED_MASS_OWNER_APPROVED')=='1' and not any(p.exists()for p in (sp,ep,srp,sourceproof));pf=Path(os.environ['HOE_C1_INTEGRATED_MASS_PREFLIGHT_PATH']);assert sha(pf)==os.environ['HOE_C1_INTEGRATED_MASS_PREFLIGHT_SHA256'].upper();os.environ['HOE_C1_INTEGRATED_MASS_DEFER_VERIFY']='1';ns=runpy.run_path(str(A),run_name='__main__');state['finish']=ns['finish_physical_checks'];assert callable(state['finish']);state['phase']=1;state['start']=time.monotonic();return
  disarm();state['finish']();p=exact(sourceproof);assert p['status']=='INTEGRATED_MASS_PHYSICAL_PASS_UNSAVED' and proof_ok(p);a=actors();e=extras();new=verify_old_and_new(a,e);dm,dc=dirty();assert set(dm)=={MAP} and set(dc)==asset_packages,(dm,dc)
  for pkg in sorted(asset_packages):asset=u.load_asset(pkg);assert asset and u.EditorAssetLibrary.save_loaded_asset(asset,False),pkg
  assert level.save_current_level();assert a==actors() and e==extras() and dirty()==([],[])
  save_json(sp,a);save_json(ep,e);save_json(srp,dict(status='INTEGRATED_MASS_ALL16_EXPLICIT_SAVE_PASS',map_sha256=sha(mapfile),prior_map_sha256=prior_hash,saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),total_actor_count=len(a),new_labels=sorted(labels),saved_assets=sorted(asset_packages),proof=p));print('INTEGRATED MASS ALL16 EXPLICIT SAVE PASS',len(a),len(labels));stop()
 except Exception:
  (D/('lower_integrated_mass_ALL16_v2_wrapper_'+mode+'_error.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)

