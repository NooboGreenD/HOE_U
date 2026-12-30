"""Check both new assemblies on the original network and create one locomotive for the integrated run."""
import unreal,json
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_IntegratedRailTest" in w.get_path_name() and not level.is_in_play_in_editor()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);actors=sub.get_all_level_actors()
net=next(a for a in actors if a.get_actor_label()=="Forgebox_Integrated_Network");vis=next(a for a in actors if a.get_actor_label()=="Forgebox_Integrated_Turnout");table=next(a for a in actors if a.get_class().get_name()=="HOERailTurntablePrototype")
assert len(actors)==29 and len([a for a in actors if a.get_class().get_name()=="HOERailRouteNetwork"])==1
assert G(vis,"route_network")==G(table,"route_network")==net
g=G(net,"graph");ss=G(g,"segments");js=G(g,"junctions");gs=G(g,"gates")
assert len(ss)==10 and len(js)==1 and len(gs)==4
def sample(p):
    v=G(p,"position");r=G(p,"rotation");return [G(p,"distance_cm"),v.x,v.y,v.z,r.pitch,r.yaw,r.roll]
j=js[0];sig={"segments":[[str(G(s,"id")),str(G(s,"start_node")),str(G(s,"end_node")),[sample(p) for p in G(s,"samples")]] for s in ss[:4]],
"junction":[str(G(j,"node")),str(G(j,"stem")),[str(x) for x in G(j,"branches")],str(G(j,"initial_branch")),G(j,"protection_distance_cm"),G(j,"requires_actuator")]}
assert sig==json.loads(Path(r"E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_15_IntegratedBaseline_20261229.json").read_text(encoding="utf-8"))
by={str(G(s,"id")):s for s in ss}
assert str(G(by[str(G(vis,"straight_branch"))],"end_node"))==str(G(by[str(G(table,"approach_segments")[2])],"end_node"))
assert set(str(n) for n in G(table,"port_nodes"))==set(str(G(g,"node")) for g in gs)
ok=lambda r:r[0] if isinstance(r,tuple) else (r is True or r=="")
assert ok(net.validate_graph()) and ok(table.validate_binding())
assert len(G(net,"gate_states"))==4 and all(G(s,"blocked") for s in G(net,"gate_states"))
table.set_actor_label("Forgebox_Integrated_Table")
c=unreal.HOERailCursor();c.set_editor_property("segment_id","Forgebox_Integrated_Base");c.set_editor_property("distance_cm",1500.);c.set_editor_property("forward",True)
r=unreal.HOEForgeboxRailAuthoring.create_locomotive(net,c);lead=r[0] if isinstance(r,tuple) else r;assert lead;lead.set_actor_label("Forgebox_Integrated_Lead")
sub.set_selected_level_actors([net]);aim=unreal.Vector(8700,0,0);cam=aim+unreal.Vector(-1100,-1300,950)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
assert level.save_current_level()
print("HOE INTEGRATED EDITOR PASS",len(ss),len(gs),len(sub.get_all_level_actors()),list(by))
