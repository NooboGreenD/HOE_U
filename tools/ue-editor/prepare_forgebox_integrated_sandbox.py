"""Create an isolated base line and placement anchors for a new turnout + turntable."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RailConnectionTest" in w.get_path_name() and not level.is_in_play_in_editor()
old=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_Connect_StemExt");layers=list(G(old,"spline_layers"))
path="/Game/HOE/Maps/Forgebox_IntegratedRailTest"
assert not unreal.EditorAssetLibrary.does_asset_exist(path),"Do not overwrite existing sandbox"
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
cls=lambda n:unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n);ok=lambda r:r[0] if isinstance(r,tuple) else (r is True or r=="")
folder="Forgebox_IntegratedTest"
def spawn(c,label,p,rot=unreal.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path(folder);return a
def floor(label,x0,x1,y0,y1,top):
    a=spawn(unreal.StaticMeshActor,label,V((x0+x1)/2,(y0+y1)/2,top-50));a.set_actor_scale3d(V((x1-x0)/100,(y1-y0)/100,1))
    c=a.get_components_by_class(unreal.StaticMeshComponent)[0];c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
with unreal.ScopedEditorTransaction("Forgebox: separate integrated rail sandbox"):
    settings=next(iter(unreal.GameplayStatics.get_all_actors_of_class(w,unreal.WorldSettings)))
    settings.set_editor_property("default_game_mode",unreal.load_class(None,"/Script/Engine.GameModeBase"))
    floor("Forgebox_Integrated_FloorW",-10000,8300,-6000,6000,-5)
    floor("Forgebox_Integrated_FloorE",9100,14000,-6000,6000,-5)
    floor("Forgebox_Integrated_FloorN",8300,9100,400,6000,-5)
    floor("Forgebox_Integrated_FloorS",8300,9100,-6000,-400,-5)
    floor("Forgebox_Integrated_Pit",8300,9100,-400,400,-200)
    light=spawn(unreal.DirectionalLight,"Forgebox_Integrated_Light",V(0,0,1000),unreal.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(unreal.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    track=spawn(cls("HOEWorldSplineActor"),"Forgebox_Integrated_BaseTrack",V(-7000,0,0));track.set_editor_property("route_id","Forgebox_Integrated_Base")
    track.set_editor_property("family",unreal.HOEWorldSplineFamily.NARROW_GAUGE);track.set_editor_property("rail_head_offset_cm",15.5);track.set_editor_property("spline_layers",layers)
    p=track.get_components_by_class(unreal.SplineComponent)[0];p.clear_spline_points(False)
    for i,x in enumerate((-7000.,-4000.)):
        p.add_spline_point(V(x,0,0),unreal.SplineCoordinateSpace.WORLD,False);p.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    p.update_spline();track.rebuild_spline();assert G(track,"generated_pieces")==68
    net=spawn(cls("HOERailRouteNetwork"),"Forgebox_Integrated_Network",V(-7000,0,0));assert ok(net.bake_selected_splines([track],25.))
    t=spawn(unreal.TargetPoint,"Forgebox_Integrated_TurnoutAnchor",V())
    spawn(unreal.TargetPoint,"Forgebox_Integrated_TableAnchor",V(8700,0,0))
    spawn(unreal.TargetPoint,"Forgebox_Integrated_InvalidAnchor",V(0,4000,0))
sub.set_selected_level_actors([net,t]);aim=V(-3500,0,0);cam=V(-4700,-2700,2100)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim));assert level.save_current_level()
print("HOE INTEGRATED FIXTURE READY",len(sub.get_all_level_actors()))
