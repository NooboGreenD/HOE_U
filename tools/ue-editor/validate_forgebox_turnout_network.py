"""Verify the live baked graph, switching and blocked occupied turnout."""
import unreal
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
nets=[a for a in sub.get_all_level_actors() if a.get_class().get_name()=="HOERailRouteNetwork"]
for a in nets:
    g=a.get_editor_property("graph")
    segs=g.get_editor_property("segments")
    js=g.get_editor_property("junctions")
    ids=[str(s.get_editor_property("id")) for s in segs]
    if len(segs)==3 and len(js)==1 and "Forgebox_Turnout_Stem" in ids:break
else:raise RuntimeError("Expected baked three-track topology missing")
print("HOE RAIL LIVE VALIDATION",a.validate_graph(),ids)
j=js[0];node=j.get_editor_property("node");stem=j.get_editor_property("stem")
branches=j.get_editor_property("branches");initial=j.get_editor_property("initial_branch")
print("HOE RAIL LIVE JUNCTION",node,stem,branches,initial)
assert str(stem)=="Forgebox_Turnout_Stem"
assert len(branches)==2
for b in branches:
    assert a.set_switch(node,b)
    c=unreal.HOERailCursor()
    c.set_editor_property("segment_id",stem)
    c.set_editor_property("distance_cm",2900.)
    c.set_editor_property("forward",True)
    result=a.advance_cursor(c,350.)
    print("HOE RAIL LIVE ADVANCE",b,result)
    assert a.set_junction_occupied(node,"TestConsist",True)
    assert not a.set_switch(node,initial)
    assert a.set_junction_occupied(node,"TestConsist",False)
assert a.set_switch(node,initial)
a.set_actor_label("Forgebox_12_Turnout_Network")
a.set_folder_path("HOE_Forgebox_Testbed/TurnoutTopology")
unreal.EditorLevelLibrary.save_current_level()
print("HOE RAIL LIVE GRAPH PASS",a.get_actor_label())

