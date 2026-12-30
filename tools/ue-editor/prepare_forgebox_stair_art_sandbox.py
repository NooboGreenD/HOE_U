"""Create two isolated stair fixtures (one and two flights)."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_IndustrialBridgeTest" in w.get_path_name() and not level.is_in_play_in_editor()
path="/Game/HOE/Maps/Forgebox_StairArtTest"
assert not unreal.EditorAssetLibrary.does_asset_exist(path),"Do not recreate existing fixture"
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
folder="Forgebox_StairArtTest"
def spawn(c,label,p,rot=unreal.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path(folder);return a
api=unreal.HOEForgeboxBridgeAuthoring
def val(r):return r[0] if isinstance(r,tuple) else r
with unreal.ScopedEditorTransaction("Forgebox: separate stair fixtures"):
    settings=next(iter(unreal.GameplayStatics.get_all_actors_of_class(w,unreal.WorldSettings)))
    settings.set_editor_property("default_game_mode",unreal.load_class(None,"/Script/Engine.GameModeBase"))
    ground=spawn(unreal.StaticMeshActor,"Forgebox_StairArtTest_Foundation",V(550,0,-70));ground.set_actor_scale3d(V(35,40,1))
    c=ground.get_components_by_class(unreal.StaticMeshComponent)[0];c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
    light=spawn(unreal.DirectionalLight,"Forgebox_StairArtTest_Light",V(0,0,1200),unreal.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(unreal.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    for name,a,b,width,steps,flights in (("Double",V(0,-550,0),V(1100,-550,340),250.,20,2),("Single",V(0,550,0),V(0,1150,170),180.,10,1)):
        ma=spawn(unreal.TargetPoint,"Forgebox_StairArtTest_"+name+"_A",a);mb=spawn(unreal.TargetPoint,"Forgebox_StairArtTest_"+name+"_B",b)
        before=len(sub.get_all_level_actors())
        result=api.create_detailed_stair(mb,ma,17.,100.,12,width);stair=val(result);assert stair,result
        stair.set_actor_label("Forgebox_StairArtTest_"+name);assert len(sub.get_all_level_actors())==before+1
        assert G(stair,"step_count")==steps and G(stair,"flight_count")==flights
        for first,second,ri,la in ((ma,mb,17.,100.),(mb,ma,17.,100.),(ma,ma,17.,100.),(ma,mb,11.,100.),(ma,mb,17.,60.)):
            bad=api.create_detailed_stair(first,second,ri,la,12,width);assert not val(bad),bad
            assert len(sub.get_all_level_actors())==before+1
        print("HOE STAIR ART CREATED",name,G(stair,"generation_status"))
sub.set_selected_level_actors([])
aim=V(450,100,150);cam=V(-950,-2000,1650)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE STAIR ART FIXTURE READY",len(sub.get_all_level_actors()))