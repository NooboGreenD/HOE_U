"""Root-controlled five temporary blockouts. Exact snapshot, bounded live rail guard, delayed physical and independent reload. No ordinary Play."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ.get('HOE_C1_WEST_MASS_WRAPPER_MODE','preflight');assert mode in ('preflight','assemble','readback')
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'assemble_chernokorye_west_massing.py';RAIL=R/'verify_chernokorye_west_massing_rail_exclusion.py';PLAN=R.parent.parent/'docs/w04/chernokorye-west-massing-v3.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert sha(A)=='204B79BB7992CAD6BD0B99F6CDE7F132B39EED983ADA620D31C284A01B22BE69';assert sha(RAIL)=='D7BE3FA22F6E1B74336B187605619F8CA6C6FD9D644E529A1BFE414801BF4628';assert sha(PLAN)=='AAE3C3166F18CF5D2EAC6E5C72C430883B0A3C133082D3996A5D53128CAC8530';plan=json.load(open(PLAN));assert len(plan['lots'])==5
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
labels={'C1WestMass_'+q['id']+'_'+p['name'].split('_')[-1]for q in plan['lots']for p in q['source_parts']}|{'C1WestMass_'+q['id']+'_Foundation'for q in plan['lots']};assert len(labels)==39;asset_dir='/Game/HOE/World/West/Chernokorye/RebuildPilot/WestMassing/';asset_packages={asset_dir+'SM_W04_WestMassing_'+q['id']+'_Fit'for q in plan['lots']};assert len(asset_packages)==5
assert dirty()==([],[])
if mode!='readback':
 base=Path(os.environ['HOE_C1_WEST_MASS_BASELINE']);assert base.is_absolute() and base.parent==D and base.is_file()and sha(base)==os.environ['HOE_C1_WEST_MASS_BASELINE_SHA256'].upper();baseline=exact(base);assert len(baseline)>=257 and not any(v[0].startswith('C1WestMass_')for v in baseline.values())
 if mode=='assemble':assert os.environ.get('HOE_C1_WEST_MASS_OWNER_APPROVED')=='1'and not any((D/n).exists()for n in ('west_massing_saved_snapshot.json','west_massing_saved_extra.json','west_massing_saved.json'))and all(not u.EditorAssetLibrary.does_asset_exist(p)for p in asset_packages)
else:
 sr=exact(D/'west_massing_saved.json');assert sr['status']=='WEST_MASSING_EXPLICIT_SAVE_PASS';baseline=exact(D/'west_massing_saved_snapshot.json');assert sha(D/'west_massing_saved_snapshot.json')==sr['saved_snapshot_sha256']and sha(D/'west_massing_saved_extra.json')==sr['saved_extra_sha256'];expected_extra=exact(D/'west_massing_saved_extra.json');assert all(u.EditorAssetLibrary.does_asset_exist(p)for p in asset_packages)
u.EditorPythonScripting.set_keep_python_script_alive(True);state={'handle':None,'start':time.monotonic(),'phase':0,'before':None,'extra':None,'finish':None,'busy':False,'terminated':False}
def disarm():
 if state['handle']is not None:h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def no_change(b,e):assert actors()==b and extras()==e and dirty()==([],[])
def proof_ok(p):return p['all_five_blockouts_certified']and p['all_parts_unit_scale']and p['J10_open_lane_actual']and p['lot_count']==5 and len(p['parts_verified'])==34 and p['physical_surface_probes']>600 and p['portal_and_lane_capsules']>50 and len(p['actual_lod0_triangles'])==5 and p['placeholder_only']
def tick(dt):
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   b=actors();e=extras();state['before']=b;state['extra']=e;assert b==baseline,('candidate actor/component snapshot changed',len(b),len(baseline));
   if mode=='readback':assert e==expected_extra
   os.environ.pop('HOE_C1_WEST_MASS_RAIL_VERIFIED',None);runpy.run_path(str(RAIL),run_name='__main__');no_change(b,e);rr=exact(D/'west_massing_live_rail_exclusion.json');assert rr['status']=='LIVE_WEST_MASSING_RAIL_EXCLUSION_PASS'and rr['route_hashes_exact']and rr['minimum_world_AABB_gap_m'][0]>=15.
   if mode=='readback':
    assert {v[0]for v in b.values()if v[0].startswith('C1WestMass_')}==labels;os.environ['HOE_C1_WEST_MASS_ACTION']='readback';runpy.run_path(str(A),run_name='__main__');no_change(b,e);proof=exact(D/'west_massing_readback.json');assert proof_ok(proof)and proof['actual_lod0_triangles']==sr['proof']['mesh_triangles'];print('WEST MASSING INDEPENDENT SAVED RELOAD PASS',len(b));stop();return
   os.environ['HOE_C1_WEST_MASS_ACTION']='preflight';runpy.run_path(str(A),run_name='__main__');no_change(b,e)
   if mode=='preflight':print('WEST MASSING STRICT PREFLIGHT PASS',len(b));stop();return
   os.environ['HOE_C1_WEST_MASS_ACTION']='assemble';os.environ['HOE_C1_WEST_MASS_RAIL_VERIFIED']='1';os.environ['HOE_C1_WEST_MASS_DEFER_VERIFY']='1';ns=runpy.run_path(str(A),run_name='__main__');fn=ns.get('finish_physical_checks');assert callable(fn);state['finish']=fn;state['phase']=1;state['start']=time.monotonic();return
  disarm();state['finish']();proof=exact(D/'west_massing_assembled_unsaved.json');assert proof['assembled_unsaved']and proof_ok(proof)and proof['actual_lod0_triangles']==proof['mesh_triangles'];b=state['before'];e=state['extra'];after=actors();ax=extras();new=set(after)-set(b);changed_core={k:b[k][0]for k in b if after.get(k)!=b[k]};changed_extra={k:b[k][0]for k in e if ax.get(k)!=e[k]};diag=dict(old_count=len(b),new_count=len(new),new_labels={k:after[k][0]for k in new},changed_core=changed_core,changed_extra=changed_extra);(D/'west_massing_pre_save_diff.json').write_text(json.dumps(diag,indent=2),encoding='utf8');assert len(new)==39 and {after[k][0]for k in new}==labels and not changed_core and not changed_extra,diag
  dm,dc=dirty();assert set(dm)=={MAP}and set(dc)==asset_packages,('unexpected dirty packages',dm,dc)
  for p in sorted(asset_packages):a=u.load_asset(p);assert a and u.EditorAssetLibrary.save_loaded_asset(a,False),p
  assert level.save_current_level();assert after==actors()and ax==extras()and dirty()==([],[])
  sp=D/'west_massing_saved_snapshot.json';ep=D/'west_massing_saved_extra.json';save_json(sp,after);save_json(ep,ax);save_json(D/'west_massing_saved.json',dict(status='WEST_MASSING_EXPLICIT_SAVE_PASS',prior_actor_count=len(b),new_actor_count=39,total_actor_count=len(after),new_labels=sorted(labels),old_baseline_path=str(base),old_baseline_sha256=sha(base),saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),saved_assets=sorted(asset_packages),rail_proof_sha256=sha(D/'west_massing_live_rail_exclusion.json'),proof=proof));print('WEST MASSING EXPLICIT SAVE PASS',len(after));stop()
 except Exception:
  (D/('west_massing_wrapper_'+mode+'_error.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)
