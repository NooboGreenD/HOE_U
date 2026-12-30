"""Root-controlled candidate-only West T wrapper. Strict old state + actual rail/preflight + deferred collision + two-asset save/readback."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ.get('HOE_C1_WEST_T_WRAPPER_MODE','preflight');assert mode in ('preflight','assemble','readback')
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'assemble_chernokorye_west_t_market.py';RAIL=R/'verify_chernokorye_west_t_rail_exclusion.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert sha(A)=='BB4E177CE044057BD70ECCC1AF3F7EE8B8E71C0378C80BC8498A0D7334A931B3';assert sha(RAIL)=='47D101F66E0FAD6C5EA8D605D54185735ADCBF6A17E04E71CDFABB27C6A114D1'
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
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
labels={'C1WestT_Market','C1WestT_HauliersStub','C1WestT_Surface','C1WestT_Curbs'};asset_dir='/Game/HOE/World/West/Chernokorye/RebuildPilot/WestT/';asset_packages={asset_dir+'SM_W04_WestT_Surface',asset_dir+'SM_W04_WestT_Curbs'}
assert dirty()==([],[])
if mode!='readback':
 base=Path(os.environ['HOE_C1_WEST_T_BASELINE']);assert base.is_absolute() and base.parent==D and base.is_file() and sha(base)==os.environ['HOE_C1_WEST_T_BASELINE_SHA256'].upper();baseline=exact(base);assert isinstance(baseline,dict) and len(baseline)>=252;assert not any(v[0].startswith('C1WestT_')for v in baseline.values())
 if mode=='assemble':assert os.environ.get('HOE_C1_WEST_T_OWNER_APPROVED')=='1' and not any((D/n).exists()for n in ('manual_west_t_saved_snapshot.json','manual_west_t_saved_extra.json','manual_west_t_saved.json')) and all(not u.EditorAssetLibrary.does_asset_exist(p)for p in asset_packages)
else:
 saved=D/'manual_west_t_saved.json';assert saved.is_file();sr=exact(saved);assert sr['status']=='WEST_T_EXPLICIT_SAVE_PASS';baseline=exact(D/'manual_west_t_saved_snapshot.json');assert sha(D/'manual_west_t_saved_snapshot.json')==sr['saved_snapshot_sha256'] and sha(D/'manual_west_t_saved_extra.json')==sr['saved_extra_sha256'];expected_extra=exact(D/'manual_west_t_saved_extra.json');assert all(u.EditorAssetLibrary.does_asset_exist(p)for p in asset_packages)
u.EditorPythonScripting.set_keep_python_script_alive(True)
state={'handle':None,'start':time.monotonic(),'phase':0,'before':None,'extra':None,'finish':None,'busy':False,'terminated':False}
def disarm():
 if state['handle'] is not None:
  h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def no_change(before,ex):assert actors()==before and extras()==ex and dirty()==([],[])
def tick(dt):
 # Busy is set before any editor operations; phase 1 unregisters before verify/save so reentrant Slate ticks cannot execute.
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   before=actors();ex=extras();state['before']=before;state['extra']=ex;assert before==baseline,('candidate actor/component snapshot changed',len(before),len(baseline))
   if mode=='readback':assert ex==expected_extra,('saved extra snapshot changed',len(ex),len(expected_extra))
   os.environ.pop('HOE_C1_WEST_T_RAIL_EXCLUSION_VERIFIED',None);runpy.run_path(str(RAIL),run_name='__main__');no_change(before,ex)
   rail=exact(D/'west_t_live_rail_exclusion.json');assert rail['status']=='LIVE_WEST_T_RAIL_EXCLUSION_PASS' and rail['route_hashes_exact'] and rail['stub_only'] and rail['minimum_world_AABB_gap_m'][0]>=15.
   if mode=='readback':
    assert {v[0]for v in before.values()if v[0].startswith('C1WestT_')}==labels;os.environ['HOE_C1_WEST_T_ACTION']='readback';runpy.run_path(str(A),run_name='__main__');no_change(before,ex);p=exact(D/'manual_west_t_saved_readback.json');assert p['old_profile_exact'] and p['old_shoulder_cm']==120. and p['new_shoulder_cm']==138. and p['original_failure_coordinate_retested'] and p['actual_lod0_triangles']==sr['proof']['authored_triangles'] and len(p['arm_seams'])==15 and len(p['paver_seams'])==12 and p['clear_route_capsules']>=10 and p['native_road_sources']==2 and not p['full_hauliers_created'];print('WEST T INDEPENDENT SAVED RELOAD PASS',len(before));stop();return
   os.environ['HOE_C1_WEST_T_ACTION']='preflight';runpy.run_path(str(A),run_name='__main__');no_change(before,ex)
   if mode=='preflight':print('WEST T STRICT PREFLIGHT PASS',len(before));stop();return
   os.environ['HOE_C1_WEST_T_ACTION']='assemble';os.environ['HOE_C1_WEST_T_RAIL_EXCLUSION_VERIFIED']='1';os.environ['HOE_C1_WEST_T_DEFER_VERIFY']='1';ns=runpy.run_path(str(A),run_name='__main__');fn=ns.get('finish_physical_checks');assert callable(fn);state['finish']=fn;state['phase']=1;state['start']=time.monotonic();return
  # No callback may run again during actual collision or Save Current Level.
  disarm();state['finish']();proof=exact(D/'manual_west_t_assembled_unsaved.json');assert proof['assembled_unsaved'] and proof['old_profile_exact'] and proof['old_shoulder_cm']==120. and proof['new_shoulder_cm']==138. and proof['original_failure_coordinate_retested'] and proof['actual_lod0_triangles']==proof['authored_triangles'] and len(proof['arm_seams'])==15 and len(proof['paver_seams'])==12 and proof['clear_route_capsules']>=10 and proof['native_road_sources']==2 and not proof['full_hauliers_created'] and not proof['native_junction_used']
  before=state['before'];ex=state['extra'];after=actors();ax=extras();new=set(after)-set(before)
  def differences(a,b,path='root',out=None):
   if out is None:out=[]
   if a==b:return out
   if len(out)>=40:return out
   if isinstance(a,dict) and isinstance(b,dict):
    for key in sorted(set(a)|set(b)):
     if key not in a or key not in b:out.append(dict(path=path+'.'+str(key),before=a.get(key,'<missing>'),after=b.get(key,'<missing>')))
     else:differences(a[key],b[key],path+'.'+str(key),out)
   elif isinstance(a,list) and isinstance(b,list):
    if len(a)!=len(b):out.append(dict(path=path+'.length',before=len(a),after=len(b)))
    for i,(x,y)in enumerate(zip(a,b)):differences(x,y,path+'['+str(i)+']',out)
   else:out.append(dict(path=path,before=a,after=b))
   return out
  changed_core={k:dict(label=v[0],diff=differences(v,after.get(k)))for k,v in before.items()if after.get(k)!=v};changed_extra={k:dict(label=before[k][0],diff=differences(v,ax.get(k)))for k,v in ex.items()if ax.get(k)!=v};diag=dict(status='POST_PHYSICAL_PRE_SAVE_SNAPSHOT_GATE',before_count=len(before),after_count=len(after),new_count=len(new),new_labels={k:after[k][0]for k in sorted(new)},expected_labels=sorted(labels),missing_old=sorted(set(before)-set(after)),changed_core=changed_core,changed_extra=changed_extra,core_exact=not changed_core,extra_exact=not changed_extra)
  (D/'west_t_pre_save_snapshot_diff.json').write_text(json.dumps(diag,indent=2),encoding='utf8');(D/'west_t_pre_save_core_before.json').write_text(json.dumps(before),encoding='utf8');(D/'west_t_pre_save_core_after.json').write_text(json.dumps(after),encoding='utf8');(D/'west_t_pre_save_extra_before.json').write_text(json.dumps(ex),encoding='utf8');(D/'west_t_pre_save_extra_after.json').write_text(json.dumps(ax),encoding='utf8');print('WEST T SNAPSHOT GATE',json.dumps(diag,ensure_ascii=True)[:4000])
  assert len(new)==4 and {after[k][0]for k in new}==labels and not changed_core and not changed_extra,('Old actor/component state changed or unexpected new actor',diag)
  dm,dc=dirty();assert set(dm)=={MAP},('unexpected dirty map packages',dm);assert set(dc)==asset_packages,('unexpected dirty assets OR missing two new meshes',dc)
  for name in sorted(asset_packages):a=u.load_asset(name);assert a and u.EditorAssetLibrary.save_loaded_asset(a,False),name
  assert level.save_current_level();assert after==actors() and ax==extras() and dirty()==([],[]),'postsave state changed'
  sp=D/'manual_west_t_saved_snapshot.json';ep=D/'manual_west_t_saved_extra.json';save_json(sp,after);save_json(ep,ax);save_json(D/'manual_west_t_saved.json',dict(status='WEST_T_EXPLICIT_SAVE_PASS',prior_actor_count=len(before),new_actor_count=4,total_actor_count=len(after),new_labels=sorted(labels),old_baseline_path=str(base),old_baseline_sha256=sha(base),saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),saved_assets=sorted(asset_packages),rail_proof_sha256=sha(D/'west_t_live_rail_exclusion.json'),proof=proof));print('WEST T EXPLICIT SAVE PASS',len(after));stop()
 except Exception:
  (D/('west_t_wrapper_'+mode+'_error.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)
