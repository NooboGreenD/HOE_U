"""Delayed read-only branch survey, exact full actor/core extra before and after."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1' and os.environ.get('HOE_C1_WEAVERS_READONLY')=='1'
R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';A=R/'survey_chernokorye_central_hillside_readonly.py';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();assert sha(A)=='A4E29D306881E449B13C16928A9A8B986305AF6E0E634323BECDE7E9014CF06F'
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
rb=Path(os.environ['HOE_C1_WEAVERS_REBASELINE_REPORT']);assert rb.parent==D and sha(rb)==os.environ['HOE_C1_WEAVERS_REBASELINE_SHA'].upper();r=exact(rb);assert r['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and sha(mapfile)==r['current_map_sha256'];bc=Path(r['current_snapshot_path']);be=Path(r['current_extra_path']);assert sha(bc)==r['current_snapshot_sha256'] and sha(be)==r['current_extra_sha256'];b,bx=exact(bc),exact(be);assert len(b)==len(bx)==r['current_actor_count']
u.EditorPythonScripting.set_keep_python_script_alive(True);state={'start':time.monotonic(),'handle':None,'done':False}
def tick(dt):
 if state['done'] or time.monotonic()-state['start']<8.:return
 state['done']=True;u.unregister_slate_post_tick_callback(state['handle'])
 try:
  assert actors()==b and extras()==bx and dirty()==([],[]);runpy.run_path(str(A),run_name='__main__');assert actors()==b and extras()==bx and dirty()==([],[]) and sha(mapfile)==r['current_map_sha256'];report=D/'central_hillside_actual_survey.json';z=exact(report);assert z['status']=='READONLY_CURRENT_CENTRAL_HILLSIDE_SURVEY_NO_PLACEMENT' and len(z['rows'])==2 and len(z['road_exact_reprobe'])==4 and set(z['asset_families'])=={'F7','B3','C4','E6'} and z['map_sha256']==sha(mapfile) and z['snapshot_sha256']==sha(bc) and z['no_save'] and z['no_placement'] and z['court_reserve']['not_placed'] and len(z['court_reserve']['court_ground'])==77;print('CENTRAL HILLSIDE STRICT READONLY PASS',sha(report),sum(len(q['points'])for q in z['rows']))
 except Exception:
  (D/'central_hillside_survey_wrapper_error.txt').write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc())
 finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
state['handle']=u.register_slate_post_tick_callback(tick)