"""Select the three saved Forgebox topology fixtures. The menu executes the bake."""
import unreal
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
labels=["Forgebox_09_Turnout_Stem","Forgebox_10_Turnout_Straight","Forgebox_11_Turnout_Branch"]
actors=[a for a in sub.get_all_level_actors() if a.get_actor_label() in labels]
if len(actors)!=3:raise RuntimeError("Missing or repeated terrain test fixtures")
sub.set_selected_level_actors(actors)
print("HOE TURNOUT SELECTED",len(actors))

