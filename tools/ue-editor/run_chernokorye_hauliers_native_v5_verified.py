"""Root-controlled native Hauliers V5, exact 445 baseline, only five new actors/four new packages."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ['HOE_C1_HAULIERS_ROOT_MODE'];assert mode in ('preflight','assemble','readback')
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'assemble_chernokorye_hauliers_native_v5.py';P=R/'preflight_chernokorye_hauliers_native_v5.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert sha(A)=='6A52EE704D52F9B5D6E9CBBF1B90DBE849C100F3FD74ABEA32E9965BF11FF4A2' and sha(P)=='373630AC849F293BF084523034A0F5589D105BA3EF654D7DB6B452726A9E0557'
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

oldcore=D/'lower_integrated_mass_ALL16_saved_snapshot.json';oldextra=D/'lower_integrated_mass_ALL16_saved_extra.json'
assert sha(oldcore)=='A354476CFA3B657B032FEBE4719570722D98BBBE1F789F436C0B25CD549921F5' and sha(oldextra)=='9D09E9B4EC647DC6DDE8931B6C21C73F2FA921658DF8E1A0E6501BE2F4CF4DA9'
oldbase=exact(oldcore);oldex=exact(oldextra);assert len(oldbase)==len(oldex)==445
prior_hash='B9BCC701473A0A1A13C0A27810FAF9C038D6E25B621DAD52C379B2DB2E0C99A8';rb=D/'next_massing_controlled_rebaseline_integrated445.json';assert sha(rb)=='CCFD2D7432BE550F33820BA852E6BBBD4ED73604B22038C2946069AA8E521CCC';r=exact(rb);assert r['current_map_sha256']==prior_hash and r['current_snapshot_sha256']==sha(oldcore) and r['current_extra_sha256']==sha(oldextra)
labels={'C1HauliersStage1_'+n for n in ('NativeSource','RoadBed','Pavers','Curbs','TemporaryBarrier')}
asset_packages={'/Game/HOE/World/West/Chernokorye/RebuildPilot/HauliersStage1/SM_W04_HauliersStage1_'+k for k in ('RoadBed','Pavers','Curbs','TemporaryBarrier')}
pf=D/'hauliers_native_v5_actual_preflight.json';sp=D/'hauliers_native_v5_saved_snapshot.json';ep=D/'hauliers_native_v5_saved_extra.json';srp=D/'hauliers_native_v5_saved.json';sourceproof=D/'hauliers_native_v5_assembled_unsaved.json';out=D/'hauliers_native_v5_saved_readback.json'
assert dirty()==([],[])
if mode!='readback':assert sha(mapfile)==prior_hash and all(not u.EditorAssetLibrary.does_asset_exist(p)for p in asset_packages)
else:
 sr=exact(srp);assert sr['status']=='HAULIERS_NATIVE_V5_EXPLICIT_SAVE_PASS' and sha(mapfile)==sr['map_sha256'] and sha(sp)==sr['saved_snapshot_sha256'] and sha(ep)==sr['saved_extra_sha256'];saved_core=exact(sp);saved_extra=exact(ep)
os.environ.update(HOE_C1_NEXT_MASS_READONLY='1',HOE_C1_NEXT_REBASELINE_REPORT=str(rb),HOE_C1_NEXT_REBASELINE_SHA=sha(rb),HOE_C1_NEXT_PLAN_SHA='6CD20074A575F0877D864EB97C63C81B05395EBC95A733DBDB241B3648171AAB',HOE_C1_SHIFTED_HAULIERS_SHA='C1B6EE178D9948F452A820520732326BD37B2757E9A35416E78C4C36D71492E2',HOE_C1_HAULIERS_V5_SHA='3E388F3D9EBAD7C9B8D432885007D7D735CA789489D1A7328018CAA9067F68A1')
u.EditorPythonScripting.set_keep_python_script_alive(True);state={'handle':None,'start':time.monotonic(),'phase':0,'finish':None,'busy':False,'terminated':False}
def disarm():
 if state['handle']is not None:h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def verify_old_and_new(a,e):
 assert len(a)==len(e)==450 and set(oldbase)<=set(a) and set(oldex)<=set(e)
 assert all(a[k]==v for k,v in oldbase.items()) and all(e[k]==v for k,v in oldex.items()),'Old actor/core changed'
 assert {a[k][0]for k in set(a)-set(oldbase)}==labels
def proof_ok(p):
 return p['preflight_sha256']==sha(pf) and set(p['new_labels'])==labels and set(p['asset_paths'])==asset_packages and len(p['physical_surfaces'])==2484 and len(p['terminal_seams'])==11 and len(p['walking_capsules'])>=60 and all(q['clear']for q in p['walking_capsules']) and p['temporary_barrier_blocks'] and p['native_geometry']['worst_grade_pct']<=12.0001 and all(p['native_geometry'][str(v)]['stations']==70 for v in(True,False))
def tick(dt):
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   a=actors();e=extras()
   if mode=='readback':
    assert a==saved_core and e==saved_extra;verify_old_and_new(a,e)
   else:assert a==oldbase and e==oldex
   if mode=='preflight':
    assert not pf.exists();runpy.run_path(str(P),run_name='__main__');assert actors()==a and extras()==e and dirty()==([],[]) and sha(mapfile)==prior_hash;f=exact(pf);print('HAULIERS V5 PREFLIGHT '+f['screen'],sha(pf));stop();return
   assert sha(pf)==os.environ['HOE_C1_HAULIERS_NATIVE_PREFLIGHT_SHA'].upper() and exact(pf)['screen']=='ACTUAL_NATIVE_V5_SUPPORT_PREFLIGHT_PASS_NOT_BUILT'
   os.environ['HOE_C1_HAULIERS_NATIVE_ACTION']=mode
   if mode=='assemble':
    assert os.environ.get('HOE_C1_HAULIERS_NATIVE_OWNER_APPROVED')=='1'and not any(p.exists()for p in(sp,ep,srp,sourceproof));os.environ['HOE_C1_HAULIERS_NATIVE_DEFER_VERIFY']='1'
   else:os.environ['HOE_C1_HAULIERS_NATIVE_SAVED_SHA']=sha(srp)
   ns=runpy.run_path(str(A),run_name='__main__');state['finish']=ns['finish_physical_checks'];assert callable(state['finish']);state['phase']=1;state['start']=time.monotonic();return
  disarm();state['finish']()
  if mode=='readback':
   p=exact(out);assert p['status']=='NATIVE_HAULIERS_V5_SAVED_READBACK_PASS' and proof_ok(p) and actors()==saved_core and extras()==saved_extra and dirty()==([],[]) and sha(mapfile)==sr['map_sha256'];print('HAULIERS V5 INDEPENDENT SAVED RELOAD PASS',len(saved_core));stop();return
  p=exact(sourceproof);assert p['status']=='NATIVE_HAULIERS_V5_PHYSICAL_PASS_UNSAVED' and proof_ok(p);a=actors();e=extras();verify_old_and_new(a,e);dm,dc=dirty();assert set(dm)=={MAP} and set(dc)==asset_packages,(dm,dc)
  for pkg in sorted(asset_packages):asset=u.load_asset(pkg);assert asset and u.EditorAssetLibrary.save_loaded_asset(asset,False),pkg
  assert level.save_current_level() and a==actors() and e==extras() and dirty()==([],[])
  save_json(sp,a);save_json(ep,e);save_json(srp,dict(status='HAULIERS_NATIVE_V5_EXPLICIT_SAVE_PASS',map_sha256=sha(mapfile),prior_map_sha256=prior_hash,saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),total_actor_count=len(a),new_labels=sorted(labels),saved_assets=sorted(asset_packages),proof=p));print('HAULIERS V5 EXPLICIT SAVE PASS',len(a),len(labels));stop()
 except Exception:
  (D/('hauliers_native_v5_wrapper_'+mode+'_error.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)