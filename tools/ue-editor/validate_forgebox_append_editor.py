"""Check native appended path, other open ends, rejection without mutation, and native locomotive authoring."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_RailConnectionTest" in w.get_path_name() and not level.is_in_play_in_editor()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def find(label):return next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
net=find("Forgebox_Connect_Network");vis=find("Forgebox_Connect_Turnout");straight=find("Forgebox_Connect_StraightExt");stem=find("Forgebox_Connect_StemExt");branch=find("Forgebox_Connect_BranchExt")
val=lambda r:r[0] if isinstance(r,tuple) else r
ok=lambda r:r[0] if isinstance(r,tuple) else (r is True or r=="")
def segs():return {str(G(s,"id")):s for s in G(G(net,"graph"),"segments")}
def sample(p):
    v=G(p,"position");r=G(p,"rotation");return (G(p,"distance_cm"),v.x,v.y,v.z,r.pitch,r.yaw,r.roll)
def original():
    return [(str(G(s,"id")),str(G(s,"start_node")),str(G(s,"end_node")),tuple(sample(p) for p in G(s,"samples"))) for s in G(G(net,"graph"),"segments")[:3]]
def junction_snapshot():
    j=G(G(net,"graph"),"junctions")[0];return (str(G(j,"node")),str(G(j,"stem")),tuple(str(b) for b in G(j,"branches")),str(G(j,"initial_branch")),G(j,"protection_distance_cm"),G(j,"requires_actuator"))
def state_snapshot():
    return tuple((str(G(s,"node")),str(G(s,"selected_branch")),G(s,"occupied_consists"),G(s,"switch_moving"),str(G(s,"pending_branch")),G(s,"transition_start_seconds"),G(s,"transition_duration_seconds")) for s in G(net,"switch_states"))
before=original();orig_j=junction_snapshot();orig_state=state_snapshot()
assert len(segs())==4 and "Forgebox_Connect_StraightExt" in segs(),"Native panel append must precede validation"
assert G(segs()["Forgebox_Connect_StraightExt"],"end_node")==G(segs()[str(G(vis,"straight_branch"))],"end_node")
with unreal.ScopedEditorTransaction("Forgebox: attach stem and branch approaches"):
    for source in (stem,branch):
        r=net.append_open_spline(source,100.);assert ok(r),r
assert len(segs())==6 and original()==before and junction_snapshot()==orig_j
assert state_snapshot()==orig_state and ok(net.validate_graph())
assert not ok(net.append_open_spline(straight,100.)) and len(segs())==6
# Attempt disconnected, tangent-mismatched paths using test-only disposable actors.
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
def invalid(label,p,q):
    a=sub.spawn_actor_from_class(cls,p,unreal.Rotator());a.set_actor_label(label);a.set_editor_property("route_id",label);a.set_editor_property("family",unreal.HOEWorldSplineFamily.NARROW_GAUGE);a.set_editor_property("generate_geometry",False)
    s=a.get_components_by_class(unreal.SplineComponent)[0];s.clear_spline_points(False)
    for i,pos in enumerate((p,q)):
        s.add_spline_point(pos,unreal.SplineCoordinateSpace.WORLD,False);s.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    s.update_spline();a.rebuild_spline()
    r=net.append_open_spline(a,100.);assert not ok(r),r;assert sub.destroy_actor(a)
    print("HOE APPEND REJECT",label,repr(r))
invalid("Forgebox_Connect_reject_far",V(5000,3500,0),V(6000,3500,0))
invalid("Forgebox_Connect_reject_angle",V(8700,0,0),V(8700,1000,0))
assert len(segs())==6 and original()==before and junction_snapshot()==orig_j
c=unreal.HOERailCursor();c.set_editor_property("segment_id","Forgebox_Connect_StemExt");c.set_editor_property("distance_cm",1800.);c.set_editor_property("forward",False)
api=unreal.HOEForgeboxRailAuthoring;lead=val(api.create_locomotive(net,c));assert lead;lead.set_actor_label("Forgebox_Connect_Lead")
wagon=val(api.append_wagon(lead,unreal.HOEForgeboxWagonKind.ORE));assert wagon;wagon.set_actor_label("Forgebox_Connect_Ore")
assert G(lead,"route_network")==net and G(vis,"route_network")==net and ok(net.validate_graph())
sub.set_selected_level_actors([net]);aim=V(0,0,0);cam=V(-3000,-3500,2600);unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
assert level.save_current_level()
print("HOE APPEND EDITOR PASS",len(segs()),len(sub.get_all_level_actors()),[str(G(s,"id")) for s in G(G(net,"graph"),"segments")])
