"""Frame the saved five-wagon prototype in the editor without editing map content."""
import unreal
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a=next(v for v in sub.get_all_level_actors() if v.get_actor_label()=="Forgebox_Consist_Lead")
last=next(v for v in sub.get_all_level_actors() if v.get_actor_label()=="Forgebox_Consist_Passenger")
aim=(a.get_actor_location()+last.get_actor_location())*.5+unreal.Vector(0,0,100)
cam=aim+unreal.Vector(-450,-1650,1000)
sub.clear_actor_selection_set()
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE CONSIST CAMERA FRAMED")
