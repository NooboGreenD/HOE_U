"""Install a single explicitly labelled prototype in the test map; not final transport."""
import unreal
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not authorized test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
def find(label):return next((a for a in actors if a.get_actor_label()==label),None)
track=find("Forgebox_05_NarrowGauge_Measure")
reference=find("Forgebox_04_Locomotive_Measure07")
assert track and reference
netclass=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERailRouteNetwork")
vehicleclass=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype")
assert netclass and vehicleclass,"Install successful v0.4 first"
net=find("Forgebox_13_RailTestNetwork")
vehicle=find("Forgebox_14_RailVehicle_Prototype")
with unreal.ScopedEditorTransaction("HOE Forgebox: single measurement rail vehicle"):
    if not net:
        net=sub.spawn_actor_from_class(netclass,track.get_actor_location(),unreal.Rotator())
        net.set_actor_label("Forgebox_13_RailTestNetwork");net.set_folder_path("HOE_Forgebox_Testbed/RailMovement")
    result=net.bake_selected_splines([track],200.)
    print("HOE MOVER GRAPH BAKE",result)
    assert (result[0] if isinstance(result,tuple) else (result is True or result=="")),result
    assert len(net.get_editor_property("graph").get_editor_property("segments"))==1
    route=track.get_editor_property("route_id")
    cursor=unreal.HOERailCursor()
    cursor.set_editor_property("segment_id",route);cursor.set_editor_property("distance_cm",400.);cursor.set_editor_property("forward",True)
    t=net.sample_cursor(cursor)
    if not vehicle:
        vehicle=sub.spawn_actor_from_class(vehicleclass,t.translation,t.rotation.rotator())
        vehicle.set_actor_label("Forgebox_14_RailVehicle_Prototype");vehicle.set_folder_path("HOE_Forgebox_Testbed/RailMovement")
    vehicle.set_editor_property("route_network",net)
    vehicle.set_editor_property("initial_cursor",cursor)
    vehicle.set_editor_property("initial_test_throttle",0.8)
    vehicle.set_editor_property("visual_yaw_offset",180.)
    visual=vehicle.get_editor_property("visual")
    mesh=reference.get_components_by_class(unreal.StaticMeshComponent)[0].get_editor_property("static_mesh")
    visual.set_static_mesh(mesh)
    visual.set_relative_rotation(unreal.Rotator(yaw=180.),False,False)
    visual.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    vehicle.set_actor_location(t.translation,False,False);vehicle.set_actor_rotation(t.rotation.rotator(),False)
    reference.set_actor_hidden_in_game(True)
    sub.set_selected_level_actors([vehicle])
    assert unreal.EditorLevelLibrary.save_current_level()
    print("HOE RAIL MOVER FIXTURE SAVED",vehicle.get_actor_label(),route)


