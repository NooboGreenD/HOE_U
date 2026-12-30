"""Start a sparse Forgebox route in the dedicated empty WP test map only."""
import unreal
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "/Game/HOE/Maps/Forgebox_WP_StreamingTest" in w.get_path_name(),w
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
settings=next(iter(unreal.GameplayStatics.get_all_actors_of_class(w,unreal.WorldSettings)))
wp=settings.get_editor_property("world_partition")
assert wp,"This sandbox is not a World Partition world"
try:
    streaming=wp.get_editor_property("enable_streaming")
    print("HOE WP SANDBOX STREAMING",streaming)
    assert streaming,"Enable streaming only on this new sandbox before proceeding"
except Exception as e:
    if isinstance(e,AssertionError):raise
    print("HOE WP SANDBOX ENABLE FLAG NOT EXPOSED",str(e))
assert not any(x.get_actor_label().startswith("Forgebox_WPRoute") for x in sub.get_all_level_actors())
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
mesh=unreal.load_asset("/Engine/BasicShapes/Cube")
mat=unreal.load_asset("/Game/HOE/Editor/Tools/ForgeboxMeasurements/dark")
assert cls and mesh and mat
with unreal.ScopedEditorTransaction("HOE Forgebox: sparse streaming master"):
    a=sub.spawn_actor_from_class(cls,unreal.Vector(),unreal.Rotator())
    a.set_actor_label("Forgebox_WPRoute");a.set_folder_path("Forgebox_StreamTest")
    a.set_editor_property("route_id","Forgebox_WPRoute_3km")
    a.set_editor_property("family",unreal.HOEWorldSplineFamily.INDUSTRIAL_ROAD)
    a.set_editor_property("generate_geometry",True)
    p=a.get_components_by_class(unreal.SplineComponent)[0]
    p.clear_spline_points(False)
    for i,pt in enumerate((unreal.Vector(0,0,100),unreal.Vector(300000,0,100))):
        p.add_spline_point(pt,unreal.SplineCoordinateSpace.WORLD,False)
        p.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    p.update_spline()
    l=unreal.HOESplineLayer();l.set_editor_property("mesh",mesh);l.set_editor_property("material_override",mat)
    l.set_editor_property("spacing_cm",2500.);l.set_editor_property("scale",unreal.Vector(1.,4.,.1))
    l.set_editor_property("collision_profile","NoCollision")
    a.set_editor_property("spline_layers",[l]);a.rebuild_spline()
    assert a.get_editor_property("generated_pieces")==120
    sub.set_selected_level_actors([a])
unreal.EditorLevelLibrary.set_level_viewport_camera_info(unreal.Vector(500,800,400),unreal.Rotator(pitch=-10,yaw=0))
print("HOE WP MASTER READY",w.get_path_name(),p.get_spline_length(),a.get_editor_property("generated_pieces"))
