"""Root-controlled candidate-only rear courtyard transaction. Only scoped V4 guard mesh path change, two new meshes and three actors."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib,copy
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ['HOE_C1_REAR_INFILL_WRAPPER_MODE'];assert mode in ('preflight','assemble','readback')
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'assemble_chernokorye_rear_infill_v5c.py';P=R/'preflight_chernokorye_rear_court_infill_v5.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert sha(A)=='C140DFB20196B9BF44C2FE7A60F8B5E139D3716352C3F188806F933BE84E5886' and sha(P)=='69876334EC70881EB8BAB951EBA21C976C4BF08EE3D62387DD0DD310376C3229'
root=R.parent.parent;mapfile=root/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';oldfile=root/'HOE/Content/HOE/World/West/Chernokorye/RebuildPilot/RearCourt/SM_W04_ManualRearCourtV4_MainOnly.uasset';oldhash='3BA4882BD58431D46AFC79CC275647B8C6E96FC40D975C1B9D5A817A9DE82AA0';assert sha(oldfile)==oldhash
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

oldcore=D/'west_massing_saved_snapshot.json';oldextra=D/'west_massing_saved_extra.json';assert sha(oldcore)=='64470CAF2C49ADA2A84EE90DB281ECC6CDF2C33E3E4D76561ECCF49F2F03E513' and sha(oldextra)=='941F2EBDE067164B8F8D7A1B7928144A3AC971C609C96148C1CF5AFFCBFA0521';baseline=exact(oldcore);baseline_extra=exact(oldextra);assert len(baseline)==len(baseline_extra)==297
assetbase='/Game/HOE/World/West/Chernokorye/RebuildPilot/RearCourt/';oldpath=assetbase+'SM_W04_ManualRearCourtV4_MainOnly';newpath=oldpath+'_InfillGuard18';asset_packages={newpath,assetbase+'SM_W04_RearInfillV5_FittedCourtyard'};labels={'C1RearInfill_FittedCourtyard','C1RearInfill_Tree','C1RearInfill_Bench'}
expected=copy.deepcopy(baseline);guardkey=next(k for k,v in expected.items() if v[0]=='C1RearCourt_WalkwayAndGuards');rows=expected[guardkey][3];changed=0
for row in rows:
 if len(row)>4 and isinstance(row[3],str) and row[3].split('.')[0]==oldpath:row[3]=newpath+'.'+newpath.rsplit('/',1)[1];changed+=1
assert changed==1;assert dirty()==([],[])
if mode!='readback':assert sha(mapfile)=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326' and all(not u.EditorAssetLibrary.does_asset_exist(p) for p in asset_packages)
else:
 sr=exact(D/'rear_infill_v5_saved.json');assert sr['status']=='REAR_INFILL_V5_EXPLICIT_SAVE_PASS' and sha(mapfile)==sr['map_sha256'] and sha(D/'rear_infill_v5_saved_snapshot.json')==sr['saved_snapshot_sha256'] and sha(D/'rear_infill_v5_saved_extra.json')==sr['saved_extra_sha256']
 saved_core=exact(D/'rear_infill_v5_saved_snapshot.json');saved_extra=exact(D/'rear_infill_v5_saved_extra.json')
pre=D/'rear_court_infill_v5_actual_preflight.json'
if mode!='preflight':assert sha(pre)==os.environ['HOE_C1_REAR_INFILL_PREFLIGHT_SHA256'].upper() and exact(pre)['status']=='ACTUAL_PREFLIGHT_PASS_GUARD_CLOSED_NO_PLACEMENT'
else:assert not pre.exists()
u.EditorPythonScripting.set_keep_python_script_alive(True);state={'handle':None,'start':time.monotonic(),'phase':0,'finish':None,'busy':False,'terminated':False}
def disarm():
 if state['handle']is not None:h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def no_change(b,e):assert actors()==b and extras()==e and dirty()==([],[]) and sha(oldfile)==oldhash
def verify_old_and_new(a,e):
 assert len(a)==len(e)==300 and set(baseline).issubset(a);new=set(a)-set(baseline);assert len(new)==3 and {a[k][0]for k in new}==labels
 diff=[baseline[k][0]for k in baseline if a.get(k)!=expected[k]];exdiff=[baseline[k][0]for k in baseline_extra if e.get(k)!=baseline_extra[k]];assert not diff and not exdiff,(diff,exdiff);assert sha(oldfile)==oldhash
 return new
def proof_ok(p):return p['guard_revision']['removed_exact_guard_triangles']==36 and p['guard_revision']['remaining_exact_triangles']==4020 and len(p['physical_surface_probes'])==165 and p['positive_capsules_clear']>=50 and p['negative_capsules_blocked_as_expected']==6 and p['walking_capsule_failure_count']==0 and len(p['seams'])==2 and p['retained_main_surface_probes']==225 and p['F5_guard_closed_actual'] and len(p['prop_checks'])==2

def tick(dt):
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   b=actors();e=extras()
   if mode=='readback':
    assert b==saved_core and e==saved_extra;verify_old_and_new(b,e);os.environ['HOE_C1_REAR_INFILL_ACTION']='readback';runpy.run_path(str(A),run_name='__main__');no_change(b,e);p=exact(D/'rear_infill_v5c_saved_readback.json');assert p['status']=='REAR_INFILL_V5_SAVED_READBACK_PASS' and proof_ok(p);print('REAR INFILL V5 INDEPENDENT SAVED RELOAD PASS',len(b));stop();return
   assert b==baseline and e==baseline_extra
   if mode=='preflight':
    runpy.run_path(str(P),run_name='__main__');no_change(b,e);assert exact(pre)['status']=='ACTUAL_PREFLIGHT_PASS_GUARD_CLOSED_NO_PLACEMENT';print('REAR INFILL V5 STRICT PREFLIGHT PASS',len(b));stop();return
   assert os.environ.get('HOE_C1_REAR_INFILL_OWNER_APPROVED')=='1';assert not any((D/n).exists()for n in ('rear_infill_v5c_assembled_unsaved.json','rear_infill_v5_saved_snapshot.json','rear_infill_v5_saved_extra.json','rear_infill_v5_saved.json'));os.environ['HOE_C1_REAR_INFILL_ACTION']='assemble';os.environ['HOE_C1_REAR_INFILL_DEFER_VERIFY']='1';ns=runpy.run_path(str(A),run_name='__main__');state['finish']=ns['finish_physical_checks'];assert callable(state['finish']);state['phase']=1;state['start']=time.monotonic();return
  disarm();state['finish']();p=exact(D/'rear_infill_v5c_assembled_unsaved.json');assert p['status']=='REAR_INFILL_V5_PHYSICAL_PASS_UNSAVED' and proof_ok(p);a=actors();e=extras();new=verify_old_and_new(a,e);dm,dc=dirty();assert set(dm)=={MAP} and set(dc)==asset_packages,(dm,dc)
  for pkg in sorted(asset_packages):asset=u.load_asset(pkg);assert asset and u.EditorAssetLibrary.save_loaded_asset(asset,False),pkg
  assert sha(oldfile)==oldhash and level.save_current_level();assert a==actors() and e==extras() and dirty()==([],[])
  sp=D/'rear_infill_v5_saved_snapshot.json';ep=D/'rear_infill_v5_saved_extra.json';save_json(sp,a);save_json(ep,e);save_json(D/'rear_infill_v5_saved.json',dict(status='REAR_INFILL_V5_EXPLICIT_SAVE_PASS',map_sha256=sha(mapfile),old_asset_sha256=oldhash,saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),total_actor_count=len(a),new_labels=sorted(labels),only_changed_existing_actor=baseline[guardkey][0],saved_assets=sorted(asset_packages),proof=p));print('REAR INFILL V5 EXPLICIT SAVE PASS',len(a));stop()
 except Exception:
  (D/('rear_infill_v5c_wrapper_'+mode+'_error.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)






