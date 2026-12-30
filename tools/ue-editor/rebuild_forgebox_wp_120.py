"""Rebuild only all twelve loaded sandbox sections after count regression fix."""
import unreal
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world();assert w and "Forgebox_WP_StreamingTest" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
parts=[a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_WPRoute_Section_")]
if len(parts)!=12:
    desc=unreal.WorldPartitionBlueprintLibrary.get_actor_descs()
    if isinstance(desc,tuple):desc=next(v for v in desc if not isinstance(v,bool))
    gids=[d.get_editor_property("guid") for d in desc if str(d.get_editor_property("label")).startswith("Forgebox_WPRoute_Section_")]
    assert len(gids)==12,len(gids)
    unreal.WorldPartitionBlueprintLibrary.load_actors(gids)
    parts=[a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_WPRoute_Section_")]
assert len(parts)==12,("Load all twelve regions in editor first",len(parts))
with unreal.ScopedEditorTransaction("HOE Forgebox: rebuild WP regression sandbox"):
    for a in parts:
        a.modify();a.rebuild_spline();assert a.get_editor_property("generated_pieces")==10,(a.get_actor_label(),a.get_editor_property("generated_pieces"))
assert sum(a.get_editor_property("generated_pieces") for a in parts)==120
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,False)
print("HOE WP EXACT COUNT FIX PASS",len(parts),120)