"""Separate exact timber bridge fixtures with optional start stair."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_ExactBridgeTest" in w.get_path_name() and not level.is_in_play_in_editor()
dest="/Game/HOE/Art/Infrastructure/Forgebox/TimberBridge4m/"
flat=u.load_asset(dest+"DA_HOE_TimberBridge4m");steps=u.load_asset(dest+"DA_HOE_TimberBridge4m_StairStart");assert flat and steps
path="/Game/HOE/Maps/Forgebox_TimberBridgeTest";assert not u.EditorAssetLibrary.does_asset_exist(path)
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path("Forgebox_TimberBridgeTest");return a
def floor(label,p,scale):
    a=spawn(u.StaticMeshActor,label,p);a.set_actor_scale3d(scale);c=a.get_components_by_class(u.StaticMeshComponent)[0]
    c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
def val(r):return r[0] if isinstance(r,tuple) else r
api=u.HOEForgeboxBridgeAuthoring
with u.ScopedEditorTransaction("Forgebox timber exact bridge tests"):
    settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)))
    settings.set_editor_property("default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
    floor("Forgebox_Timber_Foundation",V(400,0,-50),V(50,50,1))
    # Actual end stairs on second fixture face -Y, deck Z240, lowest approach Z138.
    floor("Forgebox_Timber_Approach",V(1500,-1200+(-265),88),V(2.4,1.7,1))
    light=spawn(u.DirectionalLight,"Forgebox_Timber_Light",V(0,0,1200),u.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(u.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    for name,kit,a,b in (("Flat",flat,V(0,-1200,240),V(800,-1200,240)),("Steps",steps,V(1500,-1200,240),V(1500,-400,240))):
        ma=spawn(u.TargetPoint,"Forgebox_Timber_"+name+"_A",a);mb=spawn(u.TargetPoint,"Forgebox_Timber_"+name+"_B",b)
        before=len(sub.get_all_level_actors());r=api.create_exact_kit_bridge(ma,mb,kit);bridge=val(r);assert bridge,r
        bridge.set_actor_label("Forgebox_Timber_"+name);assert G(bridge,"span_count")==2 and len(sub.get_all_level_actors())==before+1
        assert not val(api.create_exact_kit_bridge(mb,ma,kit))
        print("HOE TIMBER BRIDGE CREATED",name,G(bridge,"generation_status"))
sub.set_selected_level_actors([])
aim=V(1500,-850,150);cam=V(2600,-2400,1050)
u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE TIMBER FIXTURE READY",len(sub.get_all_level_actors()))