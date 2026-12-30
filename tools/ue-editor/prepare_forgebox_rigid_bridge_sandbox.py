"""Create three distinct rigid bridge test fixtures; independent sandbox, explicit foundation datum."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_IntegratedRailTest" in w.get_path_name() and not level.is_in_play_in_editor()
path="/Game/HOE/Maps/Forgebox_RigidBridgeTest"
assert not unreal.EditorAssetLibrary.does_asset_exist(path),"Do not recreate existing fixture"
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
folder="Forgebox_RigidBridgeTest"
def spawn(c,label,p,rot=unreal.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path(folder);return a
styles=unreal.HOERigidBridgeStyle
specs=[("Stone",styles.STONE_ARCH,V(0,-2500,400),V(1800,-2500,400),600.,400.,400.,3),
       ("Timber",styles.TIMBER,V(0,0,400),V(2400,0,496),600.,300.,400.,4),
       ("Industrial",styles.INDUSTRIAL,V(0,2500,400),V(1500,2500,400),500.,400.,400.,3)]
api=unreal.HOEForgeboxBridgeAuthoring
def val(r):return r[0] if isinstance(r,tuple) else r
with unreal.ScopedEditorTransaction("Forgebox: separate rigid bridge test fixtures"):
    settings=next(iter(unreal.GameplayStatics.get_all_actors_of_class(w,unreal.WorldSettings)))
    settings.set_editor_property("default_game_mode",unreal.load_class(None,"/Script/Engine.GameModeBase"))
    ground=spawn(unreal.StaticMeshActor,"Forgebox_BridgeTest_Foundation",V(1200,0,-50));ground.set_actor_scale3d(V(70,80,1))
    c=ground.get_components_by_class(unreal.StaticMeshComponent)[0];c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
    light=spawn(unreal.DirectionalLight,"Forgebox_BridgeTest_Light",V(0,0,1200),unreal.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(unreal.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    for name,style,a,b,span,width,depth,n in specs:
        ma=spawn(unreal.TargetPoint,"Forgebox_BridgeTest_"+name+"_A",a);mb=spawn(unreal.TargetPoint,"Forgebox_BridgeTest_"+name+"_B",b)
        before=len(sub.get_all_level_actors())
        result=api.create_rigid_bridge(ma,mb,style,span,width,depth);bridge=val(result);assert bridge,result
        bridge.set_actor_label("Forgebox_BridgeTest_"+name);assert len(sub.get_all_level_actors())==before+1
        assert G(bridge,"span_count")==n
        for first,second,sp,wi,de in ((ma,mb,span,width,depth),(mb,ma,span,width,depth),(ma,ma,span,width,depth),(ma,mb,100.,width,depth)):
            bad=api.create_rigid_bridge(first,second,style,sp,wi,de);assert not val(bad),bad
            assert len(sub.get_all_level_actors())==before+1
        print("HOE RIGID BRIDGE CREATED",name,n,G(bridge,"generation_status"))
sub.set_selected_level_actors([])
aim=V(1200,0,150);cam=V(-2000,-4300,4400)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE RIGID BRIDGE FIXTURE READY",len(sub.get_all_level_actors()))
