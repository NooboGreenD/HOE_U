import unreal
from pathlib import Path
src=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\apply_forgebox_loco_measure_preview.py").read_text(encoding="utf-8-sig")
src=src.replace('for slot in mesh.get_editor_property("static_materials"):','pal={"track":("989b9b",.95,.23),"casting":("35363a",.78,.41),"oil":("202426",.52,.24)}\nfor slot in mesh.get_editor_property("static_materials"):')
exec(src)
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
loco=next(a for a in actors if a.get_actor_label()=="Forgebox_04_Locomotive_Measure07")
name="Forgebox_08_Capsule_Seated_Candidate_44x120"
a=next((x for x in actors if x.get_actor_label()==name),None)
if not a:
    wp=unreal.MathLibrary.transform_location(loco.get_actor_transform(),unreal.Vector(128,-18,91+60))
    a=sub.spawn_actor_from_class(unreal.TriggerCapsule,wp,unreal.Rotator())
    a.set_actor_label(name);a.set_folder_path("HOE_Forgebox_Testbed")
    cap=a.get_components_by_class(unreal.CapsuleComponent)[0]
    cap.set_capsule_size(22,60,False);cap.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_hidden_in_game(True)
    print("HOE SEATED CANDIDATE RULER",cap.get_unscaled_capsule_radius(),cap.get_unscaled_capsule_half_height())
sub.set_selected_level_actors([loco])
unreal.EditorLevelLibrary.save_current_level()
print("HOE MEASURE ALL SAVED")

