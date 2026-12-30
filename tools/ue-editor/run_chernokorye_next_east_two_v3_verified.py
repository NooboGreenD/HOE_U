"""Root-controlled East two exact prefit assembly and independent saved reload."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ['HOE_C1_EAST_TWO_WRAPPER_MODE'];assert mode in ('assemble','readback')
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'assemble_chernokorye_next_east_two_v3.py';B=R/'readback_chernokorye_next_east_two_v3.py';P=D/'next_east_two_fit_v3_actual_preflight.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert sha(A)=='24210EA24E71933F30AFD7794BF58F5CC820297350A061E37448F07D4733E5EF' and sha(B)=='551FB635E79C1CD48FF8FA630927F56C4EA7D99F13680F9B0DC558C6C8FBBD88' and sha(P)=='6C7B555540EE75D45A216BB2A21D31C618EC727A0281004C22174BFA0A97A764'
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

oldcore=D/'rear_infill_v5_saved_snapshot.json';oldextra=D/'rear_infill_v5_saved_extra.json';assert sha(oldcore)=='46AE25E914A6C8CEE35D8058D5FE70F700739F220FEFEB58E038EE8A55C9B1CC' and sha(oldextra)=='8B98110710457085FCC4F648276C28D82A99059C724BF1A3D64E6B105925590A';baseline=exact(oldcore);baseline_extra=exact(oldextra);assert len(baseline)==len(baseline_extra)==300
pre=exact(P);oldmap='B823184186B362D4F764C462AFF1DFAAFBE2045ED93C433FF7D7C0B30E67F4C6';assert pre['current_map_sha256']==oldmap;ids=['NEXT_01_D5','NEXT_02_E6'];assert all(pre['lots'][id]['status']=='ACTUAL_EXACT_SUPPORT_PREFLIGHT_PASS_NOT_PLACED' and not pre['lots'][id]['issues'] for id in ids)
assetbase='/Game/HOE/World/West/Chernokorye/RebuildPilot/NextEastTwo/';asset_packages={assetbase+'SM_W04_NextEast_'+id+'_Fit' for id in ids};labels={'C1NextEast_'+id+'_'+n.split('_')[-1] for id in ids for n in pre['lots'][id]['assets']}|{'C1NextEast_'+id+'_Foundation' for id in ids};assert len(labels)==15 and len(asset_packages)==2
surface_count=sum(len(c['ground_checks']) for id in ids for c in pre['lots'][id]['cells']);caps_count=2*sum(len(pre['lots'][id]['approaches'])for id in ids);assert surface_count>600 and caps_count==6
assert dirty()==([],[]);sp=D/'next_east_two_v3_saved_snapshot.json';ep=D/'next_east_two_v3_saved_extra.json';srp=D/'next_east_two_v3_saved.json';sourceproof=D/'next_east_two_v3_assembled_unsaved.json'
if mode=='assemble':assert sha(mapfile)==oldmap and all(not u.EditorAssetLibrary.does_asset_exist(p) for p in asset_packages) and not any(p.exists()for p in (sp,ep,srp,sourceproof))
else:
 sr=exact(srp);assert sr['status']=='EAST_TWO_V3_EXPLICIT_SAVE_PASS' and sha(mapfile)==sr['map_sha256'] and sha(sp)==sr['saved_snapshot_sha256'] and sha(ep)==sr['saved_extra_sha256'];saved_core=exact(sp);saved_extra=exact(ep)
u.EditorPythonScripting.set_keep_python_script_alive(True);state={'handle':None,'start':time.monotonic(),'phase':0,'finish':None,'busy':False,'terminated':False}
def disarm():
 if state['handle']is not None:h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def no_change(b,e):assert actors()==b and extras()==e and dirty()==([],[])
def verify_old_and_new(a,e):
 assert len(a)==len(e)==315 and set(baseline).issubset(a);new=set(a)-set(baseline);assert len(new)==15 and {a[k][0]for k in new}==labels
 diff=[baseline[k][0]for k in baseline if a.get(k)!=baseline[k]];exdiff=[baseline[k][0]for k in baseline_extra if e.get(k)!=baseline_extra[k]];assert not diff and not exdiff,(diff,exdiff)
 return new
def proof_ok(p):return p['status']=='ACTUAL_EAST_TWO_PHYSICAL_PASS_UNSAVED' and p['ids']==ids and len(p['part_proof'])==13 and all(q['unit_scale']for q in p['part_proof']) and set(p['new_actor_labels'])==labels and set(p['asset_paths'])==asset_packages and len(p['physical_surfaces'])==surface_count and len(p['walking_capsules'])==caps_count and all(q['clear']for q in p['walking_capsules'])
def tick(dt):
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   b=actors();e=extras();os.environ['HOE_C1_EAST_TWO_PREFLIGHT_SHA']=sha(P)
   if mode=='readback':
    assert b==saved_core and e==saved_extra;verify_old_and_new(b,e);os.environ['HOE_C1_NEXT_MASS_READONLY']='1';os.environ['HOE_C1_EAST_TWO_SAVED_SHA']=sha(srp);os.environ['HOE_C1_EAST_TWO_SAVED_REPORT']=str(srp);runpy.run_path(str(B),run_name='__main__');no_change(b,e);p=exact(D/'next_east_two_v3_saved_readback.json');assert p['status']=='EAST_TWO_V3_INDEPENDENT_SAVED_READBACK_PASS';print('EAST TWO V3 INDEPENDENT SAVED RELOAD PASS',len(b),p['status']);stop();return
   assert b==baseline and e==baseline_extra and os.environ.get('HOE_C1_EAST_TWO_OWNER_APPROVED')=='1';os.environ['HOE_C1_EAST_TWO_DEFER_VERIFY']='1';os.environ['HOE_C1_EAST_TWO_LOTS']=','.join(ids);ns=runpy.run_path(str(A),run_name='__main__');state['finish']=ns['finish_physical_checks'];assert callable(state['finish']);state['phase']=1;state['start']=time.monotonic();return
  disarm();state['finish']();p=exact(sourceproof);assert proof_ok(p);a=actors();e=extras();new=verify_old_and_new(a,e);dm,dc=dirty();assert set(dm)=={MAP} and set(dc)==asset_packages,(dm,dc)
  for pkg in sorted(asset_packages):asset=u.load_asset(pkg);assert asset and u.EditorAssetLibrary.save_loaded_asset(asset,False),pkg
  assert level.save_current_level();assert a==actors() and e==extras() and dirty()==([],[])
  save_json(sp,a);save_json(ep,e);save_json(srp,dict(status='EAST_TWO_V3_EXPLICIT_SAVE_PASS',map_sha256=sha(mapfile),saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),total_actor_count=len(a),new_labels=sorted(labels),saved_assets=sorted(asset_packages),proof=p));print('EAST TWO V3 EXPLICIT SAVE PASS',len(a),surface_count,caps_count);stop()
 except Exception:
  (D/('next_east_two_v3_wrapper_'+mode+'_error.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)

