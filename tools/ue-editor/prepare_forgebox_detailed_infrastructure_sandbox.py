"""New isolated test map for detailed hanging bridge and straight/curved pipe."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_StairArtTest" in w.get_path_name() and not level.is_in_play_in_editor()
path="/Game/HOE/Maps/Forgebox_DetailedInfrastructureTest";assert not u.EditorAssetLibrary.does_asset_exist(path)
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path("Forgebox_DetailedInfrastructureTest");return a
def floor(label,p,scale):
    a=spawn(u.StaticMeshActor,label,p);a.set_actor_scale3d(scale);c=a.get_components_by_class(u.StaticMeshComponent)[0]
    c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
def val(r):return r[0] if isinstance(r,tuple) else r
def ok(r):return r[0] if isinstance(r,tuple) else (r is True or r=="")
def snap(a):
    s=G(a,"path_spline");vec=lambda v:(v.x,v.y,v.z)
    return (G(a,"family"),str(G(a,"route_id")),s.get_spline_length(),tuple(vec(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(s.get_number_of_spline_points())))
with u.ScopedEditorTransaction("Forgebox detailed infrastructure fixtures"):
    settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));settings.set_editor_property("default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
    floor("Forgebox_Detailed_Foundation",V(900,1700,-50),V(70,80,1))
    # banks with deck-top approaches; stone anchors are separate art pieces
    floor("Forgebox_Rope_BankStart",V(-200,0,200),V(4,4,4));floor("Forgebox_Rope_BankEnd",V(2000,0,250),V(4,4,5))
    light=spawn(u.DirectionalLight,"Forgebox_Detailed_Light",V(0,0,1200),u.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(u.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    a=spawn(u.TargetPoint,"Forgebox_Detailed_RopeA",V(0,0,400));b=spawn(u.TargetPoint,"Forgebox_Detailed_RopeB",V(1800,0,500))
    n=len(sub.get_all_level_actors());r=u.HOEForgeboxBridgeAuthoring.create_detailed_rope_bridge(a,b,120.,180.);bridge=val(r);assert bridge,r
    bridge.set_actor_label("Forgebox_Detailed_Rope");assert len(sub.get_all_level_actors())==n+1
    assert not val(u.HOEForgeboxBridgeAuthoring.create_detailed_rope_bridge(b,a,120.,180.))
    print("HOE DETAIL ROPE CREATED",G(bridge,"generation_status"))
    cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
    for name,points,mode in (("Straight",[V(0,2000,180),V(1200,2000,180)],u.SplinePointType.LINEAR),("Curve",[V(0,3500,180),V(600,3500,180),V(1200,3800,230)],u.SplinePointType.CURVE)):
        a=spawn(cls,"Forgebox_Detailed_Pipe"+name,points[0]);S(a,"family",u.HOEWorldSplineFamily.STEAM_PIPE);S(a,"route_id","Forgebox_Detailed_Pipe"+name)
        s=G(a,"path_spline");s.clear_spline_points(False)
        for i,p in enumerate(points):s.add_spline_point(p,u.SplineCoordinateSpace.WORLD,False);s.set_spline_point_type(i,mode,False)
        s.update_spline();before=snap(a)
        r=u.HOEForgeboxInfrastructureAuthoring.apply_detailed_steam_pipe(a);assert ok(r),r;assert before==snap(a)
        print("HOE DETAIL PIPE CREATED",name,G(a,"generated_pieces"),"source",before)
sub.set_selected_level_actors([])
aim=V(900,0,300);cam=V(-900,1700,1350)
u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE DETAIL INFRA FIXTURE READY",len(sub.get_all_level_actors()))