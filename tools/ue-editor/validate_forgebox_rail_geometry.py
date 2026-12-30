'''Validate explicit generation rejects invalid drafts and retains previous geometry, then run native tests.'''
import unreal as u,time
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert 'Forgebox_NarrowRailCouplingTest' in w.get_path_name()
cls=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor');source=next(x for x in sub.get_all_level_actors() if x.get_class().get_name()=='HOEWorldSplineActor' and G(x,'spline_layers'))
actor=sub.spawn_actor_from_class(cls,V(0,8000,0));S(actor,'family',u.HOEWorldSplineFamily.NARROW_GAUGE);S(actor,'spline_layers',G(source,'spline_layers'));S(actor,'enforce_rail_geometry',True)
spl=G(actor,'path_spline')
def path(pts):
    spl.clear_spline_points(False)
    for i,pt in enumerate(pts):
        spl.add_spline_point(V(*pt),u.SplineCoordinateSpace.LOCAL,False);spl.set_spline_point_type(i,u.SplinePointType.LINEAR,False)
    spl.update_spline();actor.rebuild_spline()
path([(0,0,0),(4000,0,0)]);piece=G(actor,'generated_pieces');assert piece>0 and actor.validate_narrow_gauge()[0]==''
path([(0,0,0),(1000,0,0),(1000,1000,0)]);err=actor.validate_narrow_gauge();status=G(actor,'generation_status');assert err is None and 'Previous valid geometry retained' in status and G(actor,'generated_pieces')==piece
print('HOE INVALID CURVE TRANSACTION PASS',piece,status)
path([(0,0,0),(2000,0,200)]);err=actor.validate_narrow_gauge();status=G(actor,'generation_status');assert err is None and 'grade' in status and 'Previous valid geometry retained' in status and G(actor,'generated_pieces')==piece
print('HOE INVALID GRADE TRANSACTION PASS',piece,status)
assert sub.destroy_actor(actor)
# No world save. Existing maps untouched. Run native automation through the editor console.
u.EditorPythonScripting.set_keep_python_script_alive(True);u.SystemLibrary.execute_console_command(w,'Automation RunTests HOE.Forgebox');t=time.monotonic()
def tick(dt):
    if time.monotonic()-t>40:
        u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)
