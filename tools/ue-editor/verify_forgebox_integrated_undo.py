"""After native Undo of table attach, verify original graph only and reselect the same anchor."""
import unreal
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert "Forgebox_IntegratedRailTest" in w.get_path_name()
actors=sub.get_all_level_actors()
net=next(a for a in actors if a.get_actor_label()=="Forgebox_Integrated_Network");anchor=next(a for a in actors if a.get_actor_label()=="Forgebox_Integrated_TableAnchor")
assert len(actors)==18 and len(net.get_editor_property("graph").get_editor_property("segments"))==4 and len([a for a in actors if a.get_class().get_name()=="HOERailRouteNetwork"])==1
assert not any(a.get_class().get_name()=="HOERailTurntablePrototype" for a in actors)
sub.set_selected_level_actors([net,anchor])
print("HOE INTEGRATED UNDO PASS",len(actors))
