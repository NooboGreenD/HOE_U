"""Verify native partition-ready 250m section actor layout and save only the separate WP sandbox."""
import unreal,math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "/Game/HOE/Maps/Forgebox_WP_StreamingTest" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
parts=sorted((a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_WPRoute_Section_")),key=lambda a:a.get_editor_property("section_index"))
master=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_WPRoute_Master")
assert len(parts)==12 and not master.get_editor_property("generate_geometry") and master.get_editor_property("generated_pieces")==0
assert not master.get_editor_property("is_spatially_loaded")
for i,a in enumerate(parts):
    assert a.get_editor_property("section_index")==i and a.get_editor_property("is_spatially_loaded")
    assert a.get_editor_property("route_id")==master.get_editor_property("route_id")
    p=a.get_components_by_class(unreal.SplineComponent)[0]
    assert abs(p.get_spline_length()-25000)<.2,(i,p.get_spline_length())
    assert a.get_editor_property("generated_pieces")==math.ceil(p.get_spline_length()/2500.),(i,p.get_spline_length(),a.get_editor_property("generated_pieces"))
    assert abs(a.get_actor_location().x-i*25000)<.2
    if i:
        prev=parts[i-1].get_components_by_class(unreal.SplineComponent)[0]
        end=prev.get_location_at_distance_along_spline(prev.get_spline_length(),unreal.SplineCoordinateSpace.WORLD)
        start=p.get_location_at_distance_along_spline(0.,unreal.SplineCoordinateSpace.WORLD)
        assert unreal.MathLibrary.vector_distance(end,start)<.05
sub.clear_actor_selection_set()
unreal.EditorLevelLibrary.set_level_viewport_camera_info(unreal.Vector(500,800,400),unreal.Rotator(pitch=-10,yaw=0))
# Save the new test map and external actors; do not save unrelated dirty assets.
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,False)
try:
    result=unreal.WorldPartitionBlueprintLibrary.get_actor_descs_for_actors(parts+[master])
    print("HOE WP ACTOR DESCRIPTORS",repr(result)[:3000])
except Exception as e: print("HOE WP DESCRIPTORS NOT EXPOSED",str(e))
print("HOE WP EDITOR PASS",len(parts),sum(a.get_editor_property("generated_pieces") for a in parts))
print("HOE WP PIECE ROUNDING DRIFT",sum(a.get_editor_property("generated_pieces") for a in parts)-120)
