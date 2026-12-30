"""New separate wall/quay fixtures with multiple heights and a curved, level promenade."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_DetailedInfrastructureTest" in w.get_path_name() and not level.is_in_play_in_editor()
path="/Game/HOE/Maps/Forgebox_RetainingQuayTest";assert not u.EditorAssetLibrary.does_asset_exist(path)
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path("Forgebox_RetainingQuayTest");return a
def floor(label,p,scale):
    a=spawn(u.StaticMeshActor,label,p);a.set_actor_scale3d(scale);c=a.get_components_by_class(u.StaticMeshComponent)[0]
    c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
def ok(r):return r[0] if isinstance(r,tuple) else (r is True or r=="")
def snap(a):
    s=G(a,"path_spline");vec=lambda v:(v.x,v.y,v.z)
    return (G(a,"family"),str(G(a,"route_id")),s.get_spline_length(),tuple(vec(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(s.get_number_of_spline_points())))
with u.ScopedEditorTransaction("Forgebox retaining wall/quay fixtures"):
    settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));settings.set_editor_property("default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
    floor("Forgebox_Quay_Foundation",V(600,0,-50),V(70,80,1))
    light=spawn(u.DirectionalLight,"Forgebox_Quay_Light",V(0,0,1200),u.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(u.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
    cases=(("Wall",u.HOEWorldSplineFamily.RETAINING_WALL,200.,[V(0,-1200,0),V(1200,-1200,0)],u.SplinePointType.LINEAR),
           ("Quay",u.HOEWorldSplineFamily.QUAY,300.,[V(0,900,0),V(600,900,0),V(1200,1200,0)],u.SplinePointType.CURVE))
    for name,family,height,points,mode in cases:
        a=spawn(cls,"Forgebox_Quay_"+name,points[0]);S(a,"family",family);S(a,"route_id","Forgebox_Quay_"+name)
        s=G(a,"path_spline");s.clear_spline_points(False)
        for i,p in enumerate(points):s.add_spline_point(p,u.SplineCoordinateSpace.WORLD,False);s.set_spline_point_type(i,mode,False)
        s.update_spline();before=snap(a)
        r=u.HOEForgeboxInfrastructureAuthoring.apply_detailed_retaining_quay(a,height);assert ok(r),r;assert before==snap(a)
        p0=G(a,"generated_pieces");assert not ok(u.HOEForgeboxInfrastructureAuthoring.apply_detailed_retaining_quay(a,500.)) and p0==G(a,"generated_pieces") and before==snap(a)
        print("HOE QUAY CREATED",name,p0,height,"source unchanged",before)
sub.set_selected_level_actors([])
aim=V(650,900,200);cam=V(-1100,2500,1400)
u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE QUAY FIXTURE READY",len(sub.get_all_level_actors()))