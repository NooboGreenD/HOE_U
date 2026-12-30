"""Root-controlled actual intermediate shelves; exact explicit baseline and selected group delta."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ['HOE_C1_TERRACE_ROOT_MODE'];assert mode in ('preflight','assemble','readback')
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'assemble_chernokorye_intermediate_terraces.py';P=Path(os.environ['HOE_C1_TERRACE_PLAN_PATH'])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert sha(A)=='11DE1D5A5D5989F35CA6FA731E5D1EAB4B061B59F14E124C7329F98BD60F28D3' and P.parent==D and sha(P)==os.environ['HOE_C1_TERRACE_PLAN_SHA'].upper()=='47B1F970B2BD0434DEB870DD427071511C1B4069675B0D1BAF5AACE85EF95587'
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


oldcore=Path(os.environ['HOE_C1_TERRACE_PRIOR_CORE']);oldextra=Path(os.environ['HOE_C1_TERRACE_PRIOR_EXTRA']);assert oldcore.parent==oldextra.parent==D and sha(oldcore)==os.environ['HOE_C1_TERRACE_PRIOR_CORE_SHA'].upper() and sha(oldextra)==os.environ['HOE_C1_TERRACE_PRIOR_EXTRA_SHA'].upper()
oldbase=exact(oldcore);oldex=exact(oldextra);prior_count=int(os.environ['HOE_C1_TERRACE_PRIOR_ACTORS']);prior_hash=os.environ['HOE_C1_TERRACE_PRIOR_MAP_SHA'].upper();assert len(oldbase)==len(oldex)==prior_count
# Actual historical planner B055 anchor must survive unchanged in explicitly approved current rebaseline. No silent baseline override.
bc=D/'b055_open_forecourt_v4_saved_snapshot.json';be=D/'b055_open_forecourt_v4_saved_extra.json';assert sha(bc)=='3BF0341A50360EB945B0E89AE8FCE08DFB3DD3097812C9E9A26F99B09F37B1DC' and sha(be)=='1E6E8FDC904D27120B26001595AA3111FBF6B08AAF380F2552DBFF6116DB6C91'
b,bx=exact(bc),exact(be);assert len(b)==len(bx)==454
rb=Path(os.environ['HOE_C1_TERRACE_REBASELINE_REPORT']);assert rb.parent==D and sha(rb)==os.environ['HOE_C1_TERRACE_REBASELINE_SHA'].upper();rr=exact(rb);assert rr['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and rr['current_map_sha256']==prior_hash and rr['current_actor_count']==prior_count and rr['current_snapshot_sha256']==sha(oldcore) and rr['current_extra_sha256']==sha(oldextra)
# The only historical B055 actor allowed missing is the independently verified Garden temporary gate replacement.
missing={k for k in b if k not in oldbase};assert set(bx)-set(oldex)==missing and all(oldbase.get(k)==v for k,v in b.items()if k not in missing) and all(oldex.get(k)==v for k,v in bx.items()if k not in missing)
if missing:
 assert {b[k][0]for k in missing}=={'C1LowerStreetSkeleton_TemporaryGardenGate'} and rr.get('removed_actor_labels_since_original')==['C1LowerStreetSkeleton_TemporaryGardenGate'] and any(z['stage']=='GARDEN' and z['removed_labels']==['C1LowerStreetSkeleton_TemporaryGardenGate']for z in rr['verified_public_chain'])


fit=exact(P);chosen=set(os.environ['HOE_C1_TERRACE_GROUPS'].split('|'));groups=[g for g in fit['groups']if g['name']in chosen and g['lots']];assert chosen=={g['name']for g in groups};batch=os.environ['HOE_C1_TERRACE_BATCH'];assert (batch=='MAIN15' and chosen=={'LowerMarketUpper_Terrace','MiddleLeftTrade_Terrace','MiddleLeftFreight_Terrace','UpperLeftShelf_Terrace'})or(batch=='DETACHED12' and chosen=={'MiddleRightGarden_Terrace','UpperLeftCivic_Terrace'});pad_groups=[] if batch=='MAIN15' else groups;lots=[q for g in groups for q in g['lots']];assert lots
assetbase='/Game/HOE/World/West/Chernokorye/RebuildPilot/IntermediateTerraces/';asset_packages={assetbase+'SM_W04_IntermediateTerrace_'+q['id']+'_Basement'for q in lots}|{assetbase+'SM_W04_IntermediateTerrace_'+g['name']+'_PedestrianTerrace_TEMP'for g in pad_groups}
partlabels={'C1IntermediateTerrace_'+q['id']+'_'+v['name'].split('_')[-1]for q in lots for v in q['source_parts']};labels=partlabels|{'C1IntermediateTerrace_'+q['id']+'_Foundation'for q in lots}|{'C1IntermediateTerrace_'+g['name']+'_PedestrianTerrace_TEMP'for g in pad_groups};assert len(labels)==len(partlabels)+len(lots)+len(pad_groups)
BATCH=os.environ['HOE_C1_TERRACE_BATCH'];assert BATCH.isalnum();key='intermediate_terrace_'+BATCH
sp=D/(key+'_saved_snapshot.json');ep=D/(key+'_saved_extra.json');srp=D/(key+'_saved.json');sourceproof=D/(key+'_assembled_unsaved.json');rbp=D/(key+'_saved_readback.json')
assert dirty()==([],[])
if mode!='readback':assert sha(mapfile)==prior_hash and all(not u.EditorAssetLibrary.does_asset_exist(p)for p in asset_packages)
else:
 sr=exact(srp);assert sr['status']=='INTERMEDIATE_TERRACE_EXPLICIT_SAVE_PASS' and sr['prior_map_sha256']==prior_hash and sr['prior_core_sha256']==sha(oldcore) and sr['prior_extra_sha256']==sha(oldextra) and sr['plan_sha256']==sha(P) and sha(mapfile)==sr['map_sha256'] and sha(sp)==sr['saved_snapshot_sha256'] and sha(ep)==sr['saved_extra_sha256'];saved_core=exact(sp);saved_extra=exact(ep)
u.EditorPythonScripting.set_keep_python_script_alive(True);state={'handle':None,'start':time.monotonic(),'phase':0,'finish':None,'busy':False,'terminated':False}
def disarm():
 if state['handle']is not None:h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def verify_old_and_new(a,e):
 assert len(a)==len(e)==prior_count+len(labels) and set(oldbase)<=set(a) and set(oldex)<=set(e)
 assert all(a[k]==v for k,v in oldbase.items()) and all(e[k]==v for k,v in oldex.items()),'Old actor/core changed'
 assert {a[k][0]for k in set(a)-set(oldbase)}==labels
def proof_ok(p):
 return set(p['lot_ids'])=={q['id']for q in lots} and p['asset_part_count']==len(partlabels) and len(p['part_proof'])==len(partlabels) and {v['label']for v in p['part_proof']}==partlabels and p['all_parts_unit_scale'] and all(q['unit_scale']for q in p['part_proof']) and set(p['new_actor_labels'])==labels and set(p['new_asset_packages'])==asset_packages and len(p['physical_slab_probes'])==25*len(lots) and len(p['physical_wall_probes'])==sum(1 for c in p['support_cells'].values()for q in c if q['kind']=='Wall') and len(p['physical_terrace_probes'])==2*sum(len(g['cells'])for g in p['terrace_paths']) and p['placeholder_only'] and not p['playable_entries_certified'] and p['no_through_route_certified'] and p['deferred_main_route_pads']==(batch=='MAIN15') and len(p['terrace_path_reserves'])==len(groups)
def source_env(m):
 base=sp if m=='readback'else oldcore
 os.environ.update(HOE_C1_TERRACE_ACTION=m,HOE_C1_TERRACE_BASELINE_PATH=str(base),HOE_C1_TERRACE_BASELINE_SHA=sha(base),HOE_C1_TERRACE_EXPECTED_ACTORS=str(prior_count+len(labels)if m=='readback'else prior_count),HOE_C1_TERRACE_EXPECTED_MAP_SHA=sha(mapfile))
def tick(dt):
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   a=actors();e=extras();source_env(mode)
   if mode=='readback':
    assert a==saved_core and e==saved_extra;verify_old_and_new(a,e);os.environ['HOE_C1_TERRACE_ASSEMBLED_REPORT']=str(sourceproof);runpy.run_path(str(A),run_name='__main__');p=exact(rbp);assert p['status']=='INTERMEDIATE_TERRACE_SAVED_READBACK_PASS' and proof_ok(p) and actors()==a and extras()==e and dirty()==([],[]) and sha(mapfile)==sr['map_sha256'];print('INTERMEDIATE TERRACE SAVED READBACK PASS',len(a),len(lots));stop();return
   assert a==oldbase and e==oldex
   if mode=='preflight':
    runpy.run_path(str(A),run_name='__main__');assert actors()==a and extras()==e and dirty()==([],[]) and sha(mapfile)==prior_hash;pf=max(D.glob(key+'_preflight_*.json'),key=lambda p:p.stat().st_mtime);f=exact(pf);assert f['status']=='INTERMEDIATE_TERRACE_PREFLIGHT_PASS_NO_PLACEMENT' and f['map_sha256']==prior_hash and f['baseline_sha256']==sha(oldcore) and set(f['new_actor_labels'])==labels and set(f['new_asset_packages'])==asset_packages;print('INTERMEDIATE TERRACE STRICT PREFLIGHT PASS',len(lots),len(labels),str(pf),sha(pf));stop();return
   assert os.environ.get('HOE_C1_TERRACE_OWNER_APPROVED')=='1'and not any(p.exists()for p in(sp,ep,srp,sourceproof))
   pf=Path(os.environ['HOE_C1_TERRACE_PREFLIGHT_PATH']);assert sha(pf)==os.environ['HOE_C1_TERRACE_PREFLIGHT_SHA'].upper();os.environ['HOE_C1_TERRACE_DEFER_VERIFY']='1'
   ns=runpy.run_path(str(A),run_name='__main__');state['finish']=ns['finish_physical_checks'];assert callable(state['finish']);state['phase']=1;state['start']=time.monotonic();return
  disarm();state['finish']();p=exact(sourceproof);assert p['status']=='INTERMEDIATE_TERRACE_PHYSICAL_PASS_UNSAVED' and proof_ok(p);a=actors();e=extras();verify_old_and_new(a,e);dm,dc=dirty();assert set(dm)=={MAP} and set(dc)==asset_packages,(dm,dc)
  for pkg in sorted(asset_packages):asset=u.load_asset(pkg);assert asset and u.EditorAssetLibrary.save_loaded_asset(asset,False),pkg
  assert level.save_current_level() and a==actors() and e==extras() and dirty()==([],[])
  save_json(sp,a);save_json(ep,e);save_json(srp,dict(status='INTERMEDIATE_TERRACE_EXPLICIT_SAVE_PASS',map_sha256=sha(mapfile),prior_map_sha256=prior_hash,prior_core_sha256=sha(oldcore),prior_extra_sha256=sha(oldextra),plan_sha256=sha(P),saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),total_actor_count=len(a),new_labels=sorted(labels),saved_assets=sorted(asset_packages),proof=p));print('INTERMEDIATE TERRACE EXPLICIT SAVE PASS',len(a),len(labels),len(lots));stop()
 except Exception:
  (D/(key+'_wrapper_'+mode+'_error.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)
