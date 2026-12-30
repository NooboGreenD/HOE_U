"""Configure already existing test vehicle with six separately imported rigid parts."""
import unreal,json
from pathlib import Path
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not w or "Chernokorye_CityBuilding" not in w.get_path_name():raise RuntimeError("Not authorized test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
v=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_14_RailVehicle_Prototype")
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/RigidPreview/SM_Forgebox_Loco07_Preview_"
manifest=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\rigid_preview_export\manifest.json").read_text(encoding="utf-8"))
mapping={"Body":("visual",None),"WheelFront":("wheel_front","front_axle_pivot"),"WheelRear":("wheel_rear","rear_axle_pivot"),"RodLeft":("rod_left","left_rod_pivot"),"RodRight":("rod_right","right_rod_pivot"),"Vein":("vein","vein_pivot")}
parts={}
for key,(comp,prop) in mapping.items():
    c=v.get_editor_property(comp)
    mesh=unreal.load_asset(base+key)
    assert c and mesh,key
    parts[key]=(c,mesh,prop)
with unreal.ScopedEditorTransaction("HOE Forgebox: articulated measurement preview"):
    v.modify()
    for key,(c,mesh,prop) in parts.items():
        c.set_static_mesh(mesh); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if prop:
            pivot=unreal.Vector(*manifest[key]["pivot_ue_cm"])
            v.set_editor_property(prop,pivot)
            c.set_relative_location(pivot,False,False)
            c.set_relative_rotation(unreal.Rotator(),False,False)
            print("HOE RIGID COMPONENT",key,c.get_relative_transform().translation)
        else:
            c.set_relative_location(unreal.Vector(),False,False)
            c.set_relative_rotation(unreal.Rotator(yaw=180),False,False)
    cfg=v.get_editor_property("drive_settings")
    cfg.set_editor_property("endpoint_clearance_cm",230.)
    v.set_editor_property("drive_settings",cfg)
    v.set_editor_property("wheel_radius_cm",47.9)
    v.set_editor_property("crank_radius_cm",17.4)
    v.set_editor_property("initial_test_throttle",0.6)
    sub.set_selected_level_actors([v])
    assert unreal.EditorLevelLibrary.save_current_level()
    print("HOE RIGID FIXTURE SAVED",v.get_actor_label(),len(parts))
# Frame nearby dynamic fixture without moving camera in gameplay.
pos=v.get_actor_location()
camera=pos+unreal.Vector(-650.,-900.,550.)
focus=pos+unreal.Vector(150.,0.,130.)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(camera,unreal.MathLibrary.find_look_at_rotation(camera,focus))
