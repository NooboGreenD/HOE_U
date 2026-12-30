"""Create separate exact art bridge sandbox using 1, 2 and 3 whole modules; no other map edits."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_StairTest" in w.get_path_name() and not level.is_in_play_in_editor()
kit=u.load_asset("/Game/HOE/Art/Infrastructure/Forgebox/StoneBridge6m/DA_HOE_StoneBridge6m")
assert kit and G(kit,"span_length_cm")==600
path="/Game/HOE/Maps/Forgebox_ExactBridgeTest";assert not u.EditorAssetLibrary.does_asset_exist(path)
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path("Forgebox_ExactBridgeTest");return a
def val(r):return r[0] if isinstance(r,tuple) else r
api=u.HOEForgeboxBridgeAuthoring
with u.ScopedEditorTransaction("Forgebox fixed modular bridge test"):
    settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)))
    settings.set_editor_property("default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
    ground=spawn(u.StaticMeshActor,"Forgebox_ExactBridgeTest_Ground",V(900,0,-50));ground.set_actor_scale3d(V(70,80,1))
    c=ground.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
    light=spawn(u.DirectionalLight,"Forgebox_ExactBridgeTest_Light",V(0,0,1200),u.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(u.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    for name,n,y in (("Three",3,-2300),("Two",2,0),("One",1,2300)):
        a=spawn(u.TargetPoint,"Forgebox_Exact_"+name+"_A",V(0,y,602));b=spawn(u.TargetPoint,"Forgebox_Exact_"+name+"_B",V(n*600,y,602))
        before=len(sub.get_all_level_actors());r=api.create_exact_kit_bridge(a,b,kit);bridge=val(r);assert bridge,r
        bridge.set_actor_label("Forgebox_Exact_"+name)
        assert G(bridge,"span_count")==n and len(sub.get_all_level_actors())==before+1
        for first,second in ((a,b),(b,a),(a,a)):
            assert not val(api.create_exact_kit_bridge(first,second,kit));assert len(sub.get_all_level_actors())==before+1
        print("HOE EXACT BRIDGE CREATED",name,G(bridge,"generation_status"))
    # One deliberately invalid anchor is kept as a disposable diagnostic marker on this test map.
    bad=spawn(u.TargetPoint,"Forgebox_Exact_Invalid",V(1750,-2300,602));a=next(x for x in sub.get_all_level_actors() if x.get_actor_label()=="Forgebox_Exact_Three_A")
    before=len(sub.get_all_level_actors());assert not val(api.create_exact_kit_bridge(a,bad,kit));assert len(sub.get_all_level_actors())==before
sub.set_selected_level_actors([])
aim=V(900,-2300,380);cam=V(-1400,-5300,2200)
u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE EXACT BRIDGE FIXTURE READY",len(sub.get_all_level_actors()))