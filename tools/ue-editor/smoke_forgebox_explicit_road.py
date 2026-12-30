"""Transient native ExplicitAuthoredCrossSections smoke in /Engine/Maps/Entry, never project map save."""
import unreal as u,json,math,os,time,traceback
from pathlib import Path
assert os.environ.get('HOE_EXPLICIT_ROAD_SMOKE_AUTHORIZE')=='1'
D=Path(os.environ['HOE_EXPLICIT_ROAD_RUN_DIR']);out=D/'explicit_native_smoke.json';assert not out.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);actors=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
assert w.get_path_name()=='/Engine/Maps/Entry.Entry' and not level.is_in_play_in_editor(),w.get_path_name()
assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
O=V(2000.,2000.,10000.);orig={a.get_name():a.get_actor_label()for a in actors.get_all_level_actors()};report={'status':'INCOMPLETE','world':w.get_path_name(),'no_map_save':True,'checks':[]}
road=None;handle=None;state={'phase':0,'started':time.monotonic()}
def setup():
 global road,rows
 road=actors.spawn_actor_from_class(u.HOERoadProfileActor,O,u.Rotator());assert road
 S(road,'rebuild_on_construction',False);p=u.HOERoadProfile();S(p,'natural_surface',True);S(p,'carriageway_width_cm',480.);S(p,'left_shoulder_cm',138.);S(p,'right_shoulder_cm',138.);S(p,'natural_max_crossfall_pct',12.);S(p,'max_grade_pct',12.);S(p,'max_shoulder_fit_pct',35.);S(p,'sample_step_cm',75.);S(p,'left_fence',False);S(p,'right_fence',False);S(p,'road_lamps',False)
 S(road,'profile',p);sp=G(road,'path_spline');sp.clear_spline_points(False)
 offsets=[-378.,-309.,-240.,-160.,-80.,0.,80.,160.,240.,309.,378.];rows=[]
 for i in range(4):
  x=400.*i;z=20.+.025*x;k=.06-.01*i;sp.add_spline_point(O+V(x,0,z),u.SplineCoordinateSpace.WORLD,False);sp.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False);sp.set_tangents_at_spline_point(i,V(400.,0.,10.),V(400.,0.,10.),u.SplineCoordinateSpace.WORLD,False)
  r=u.HOERoadAuthoredCrossSection();S(r,'top_z_cm',[z+k*y for y in offsets]);rows.append(r)
 sp.update_spline();S(road,'authored_cross_sections',rows);S(road,'terrain_fit',u.HOERoadTerrainFit.EXPLICIT_AUTHORED_CROSS_SECTIONS);road.rebuild_road()
 assert G(road,'last_build_valid'),G(road,'generation_status')
 report['initial_generation_status']=G(road,'generation_status')
 report['initial_sample_count']=G(road,'last_valid_sample_count');report['worst_grade_pct']=G(road,'last_valid_max_grade_pct');assert 2.5<report['worst_grade_pct']<=12.
 # Default authored survey MUST retain this explicit source geometry, not silently revert to symmetric natural crown.
 for authored in(True,False):
  s=road.survey_road(authored);assert G(s,'valid'),G(s,'status');ss=G(s,'stations');assert len(ss)==report['initial_sample_count']
  for i,q in enumerate((ss[0],ss[-1])):
   x=1200.*i;z=20.+.025*x;k=.06-.03*i
   for name,y in(('crown_position',0.),('left_outer_position',-378.),('right_outer_position',378.)):
    v=G(q,name);target=O+V(x,y,z+k*y);assert (v-target).length()<.025,(authored,name,v,target)
 report['survey_modes_preserve_exact_endpoints']=True
def trace(x,y,cx):
 xy=O+V(x,y,0.);rr=u.SystemLibrary.line_trace_single(w,xy+V(0.,0.,200.),xy-V(0.,0.,100.),u.TraceTypeQuery.ECC_VISIBILITY,cx,[a for a in actors.get_all_level_actors()if a!=road],u.DrawDebugTrace.NONE,True)
 h=rr[1]if isinstance(rr,tuple)else rr;raw=h.to_tuple()if h and h.to_tuple()[0]else None
 return raw
def run_rays(label):
 # Sample independently in all source strips. Interior offsets avoid intended mathematical edge ambiguity.
 for x in(25.,200.,400.,600.,800.,1000.,1175.):
  z=20.+.025*x;k=.06-.000025*x
  for y in(-376.,-260.,-200.,-100.,0.,100.,200.,260.,376.):
   rec={'phase':label,'xy':[x,y],'expected_z':z+k*y}
   for cx in(False,True):
    h=trace(x,y,cx);assert h and h[9]==road,(label,x,y,cx)
    got=h[5].z-O.z;assert abs(got-(z+k*y))<1.1,(label,x,y,cx,got,z+k*y);rec['complex'if cx else'simple']=got
   report['checks'].append(rec)
def finish(status,error=None):
 global handle
 report['status']=status
 if error:report['error']=error
 try:
  if road:actors.destroy_actor(road)
  assert {a.get_name():a.get_actor_label()for a in actors.get_all_level_actors()}==orig
  assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
  report['original_actors_unchanged']=True
 except Exception:report.update(status='FAIL',cleanup_error=traceback.format_exc())
 out.write_text(json.dumps(report,indent=2),encoding='utf-8');u.log('EXPLICIT NATIVE SMOKE '+report['status']+' checks '+str(len(report['checks'])))
 if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
 u.EditorPythonScripting.set_keep_python_script_alive(False)
def tick(dt):
 try:
  if time.monotonic()-state['started']<8.:return
  if state['phase']==0:
   run_rays('native_valid')
   # Rebuild with malformed final row: validated rejection must retain previous physical road.
   bad=u.HOERoadAuthoredCrossSection();S(bad,'top_z_cm',[0.]*10);S(road,'authored_cross_sections',rows[:-1]+[bad]);road.rebuild_road()
   assert not G(road,'last_build_valid') and G(road,'last_valid_sample_count')==report['initial_sample_count'];report['invalid_status']=G(road,'generation_status');assert 'retained' in report['invalid_status'].lower()
   state.update(phase=1,started=time.monotonic())
  elif state['phase']==1:
   run_rays('invalid_keeps_geometry');S(road,'authored_cross_sections',rows);road.rebuild_road();assert G(road,'last_build_valid')
   state.update(phase=2,started=time.monotonic())
  else:
   run_rays('restored_native');assert len(report['checks'])==189;finish('PASS')
 except Exception:finish('FAIL',traceback.format_exc())
u.EditorPythonScripting.set_keep_python_script_alive(True)
try:setup();handle=u.register_slate_post_tick_callback(tick)
except Exception:finish('FAIL',traceback.format_exc())