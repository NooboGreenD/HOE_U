"""Resume only the named new sandbox after Python bake success return shape mismatch."""
import unreal
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world();assert w and "Forgebox_Net_ReplicationTest" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);api=unreal.HOEForgeboxRailAuthoring;V=unreal.Vector
val=lambda r:r[0] if isinstance(r,tuple) else r
ok=lambda r:r[0] if isinstance(r,tuple) else (r is True or r=="")
def find(label):return next((a for a in sub.get_all_level_actors() if a.get_actor_label()==label),None)
def spawn(c,name,loc):
    a=find(name)
    if not a:a=sub.spawn_actor_from_class(c,loc,unreal.Rotator());a.set_actor_label(name);a.set_folder_path("Forgebox_NetTest")
    return a
track=find("Forgebox_Net_Track");net=find("Forgebox_Net_ConsistNetwork");assert track and net
if not ok(net.validate_graph()):assert ok(net.bake_selected_splines([track],25.))
sid=net.get_editor_property("graph").get_editor_property("segments")[0].get_editor_property("id")
c=unreal.HOERailCursor();c.set_editor_property("segment_id",sid);c.set_editor_property("distance_cm",3500.);c.set_editor_property("forward",True)
with unreal.ScopedEditorTransaction("Forgebox: resume replication fixtures"):
    lead=find("Forgebox_Net_Lead")
    if not lead:lead=val(api.create_locomotive(net,c));assert lead;lead.set_actor_label("Forgebox_Net_Lead")
    for i,k in enumerate((unreal.HOEForgeboxWagonKind.ORE,unreal.HOEForgeboxWagonKind.WATER,unreal.HOEForgeboxWagonKind.TIMBER,unreal.HOEForgeboxWagonKind.FREIGHT,unreal.HOEForgeboxWagonKind.PASSENGER),1):
        if not find("Forgebox_Net_Wagon_"+str(i)):
            car=val(api.append_wagon(lead,k));assert car;car.set_actor_label("Forgebox_Net_Wagon_"+str(i))
    a=spawn(unreal.TargetPoint,"Forgebox_Net_TurnoutAnchor",V(0,5000,0));t=spawn(unreal.TargetPoint,"Forgebox_Net_TableAnchor",V(0,-5000,0))
    nt=find("Forgebox_Net_TurnoutGraph") or val(api.create_turnout_assembly(a));nb=find("Forgebox_Net_TableGraph") or val(api.create_turntable_assembly(t));assert nt and nb
    nt.set_actor_label("Forgebox_Net_TurnoutGraph");nb.set_actor_label("Forgebox_Net_TableGraph")
    vs=next(x for x in sub.get_all_level_actors() if x.get_class().get_name()=="HOERailTurnoutVisual");tb=next(x for x in sub.get_all_level_actors() if x.get_class().get_name()=="HOERailTurntablePrototype");vs.set_actor_label("Forgebox_Net_Turnout");tb.set_actor_label("Forgebox_Net_Table")
    assert len(lead.get_editor_property("consist_wagons"))==5 and ok(net.validate_graph()) and ok(nt.validate_graph()) and ok(tb.validate_binding())
sub.set_selected_level_actors([]);aim=V(2200,0,0);cam=V(1000,-2500,1600);unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim));assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("HOE REPLICATION SANDBOX READY",len(sub.get_all_level_actors()),w.get_path_name())