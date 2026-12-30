"""Read-only check whether the authorized map actually uses World Partition."""
import unreal
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
settings=next(iter(unreal.GameplayStatics.get_all_actors_of_class(w,unreal.WorldSettings)),None)
if not settings and hasattr(w,"get_world_settings"):settings=w.get_world_settings()
print("HOE WP WORLD",w.get_path_name(),"settings",settings)
if settings is not None:
    try:
        p=settings.get_editor_property("world_partition")
        print("HOE WP PARTITION",p)
        if p:
            for field in ("enable_streaming","runtime_hash","editor_hash"):
                try:print("HOE WP FIELD",field,p.get_editor_property(field))
                except Exception as e:print("HOE WP FIELD UNAVAILABLE",field,str(e))
    except Exception as e:print("HOE WP PROPERTY UNAVAILABLE",str(e))
for a in sub.get_all_level_actors():
    if a.get_actor_label().startswith(("Forgebox_CenteredSleepers_Section","Forgebox_Consist_Network")):
        try:print("HOE WP ACTOR",a.get_actor_label(),a.get_editor_property("is_spatially_loaded"),a.get_editor_property("runtime_grid"))
        except Exception as e:print("HOE WP ACTOR FLAGS UNAVAILABLE",a.get_actor_label(),str(e))
print("HOE WP CHECK DONE")
