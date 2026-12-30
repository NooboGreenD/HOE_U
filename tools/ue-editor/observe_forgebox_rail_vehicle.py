"""Read-only observation of the simulation or PIE copy, never writes game state."""
import unreal
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
if not world:raise RuntimeError("No current PIE/SIE world")
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype")
vehicles=unreal.GameplayStatics.get_all_actors_of_class(world,cls)
assert len(vehicles)==1, len(vehicles)
v=vehicles[0];m=v.get_editor_property("motion")
print("HOE LIVE MOVER",v.get_name(),v.get_actor_location(),m)
