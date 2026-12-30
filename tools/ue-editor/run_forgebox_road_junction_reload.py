"""Read-only actual saved junction reload, exact patch/trim data via editor validator and physical collision."""
import unreal as u,math
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RoadJunctionQATest" in w.get_path_name() and not level.is_in_play_in_editor()
api=u.HOEForgeboxRoadJunctionAuthoring;acts=sub.get_all_level_actors()
nodes=[a for a in acts if isinstance(a,u.HOERoadJunctionActor)];assert len(nodes)==4
for node in nodes:
    r=api.validate_road_junction(node);assert r,r
    center=node.get_actor_location();ignore=[a for a in acts if a!=node]
    hit=u.SystemLibrary.line_trace_single(w,center+V(0,0,100),center-V(0,0,100),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=hit[1] if isinstance(hit,tuple) else hit;assert h and h.to_tuple()[0] and h.to_tuple()[9]==node and abs(h.to_tuple()[5].z-center.z)<.1
    print("HOE ROAD JUNCTION RELOAD PASS",node.get_actor_label(),G(node,"arm_count"),G(node,"output_count"),r)
print("HOE ROAD JUNCTION RELOAD ACTUAL SESSION PASS")
