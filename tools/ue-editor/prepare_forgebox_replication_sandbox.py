"""Create a distinct minimal non-WP level for local listen-server/client replication.
No production map, startup map, GameMode asset, or project settings changes.
"""
import unreal
path="/Game/HOE/Maps/Forgebox_Net_ReplicationTest"
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
w=ue.get_editor_world();assert w and "Chernokorye_CityBuilding" in w.get_path_name();assert not level.is_in_play_in_editor()
assert not unreal.EditorAssetLibrary.does_asset_exist(path),"existing sandbox, do not overwrite"
assert level.new_level(path,False);w=ue.get_editor_world();assert w and path in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);cls=lambda n:unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
settings=next(iter(unreal.GameplayStatics.get_all_actors_of_class(w,unreal.WorldSettings)))
settings.set_editor_property("default_game_mode",unreal.load_class(None,"/Script/Engine.GameModeBase"))
folder="Forgebox_NetTest";api=unreal.HOEForgeboxRailAuthoring
val=lambda r:r[0] if isinstance(r,tuple) else r
ok=lambda r:r[0] if isinstance(r,tuple) else (r is True or r=="")
def spawn(c,name,loc,rot=unreal.Rotator()):
    a=sub.spawn_actor_from_class(c,loc,rot);assert a;a.set_actor_label(name);a.set_folder_path(folder);return a
def cursor(s,d,fwd=True):
    c=unreal.HOERailCursor();c.set_editor_property("segment_id",s);c.set_editor_property("distance_cm",d);c.set_editor_property("forward",fwd);return c
V=unreal.Vector
with unreal.ScopedEditorTransaction("Forgebox: local replication fixtures"):
    floor=spawn(unreal.StaticMeshActor,"Forgebox_Net_Floor",V(2500,0,-200));floor.set_actor_scale3d(V(150,160,1));fc=floor.get_components_by_class(unreal.StaticMeshComponent)[0];fc.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"));fc.set_collision_profile_name("BlockAll")
    light=spawn(unreal.DirectionalLight,"Forgebox_Net_Light",V(0,0,1000),unreal.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(unreal.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    spawn(unreal.PlayerStart,"Forgebox_Net_PlayerStart1",V(2800,-2000,110));spawn(unreal.PlayerStart,"Forgebox_Net_PlayerStart2",V(3300,-2000,110))
    track=spawn(cls("HOEWorldSplineActor"),"Forgebox_Net_Track",V(0,0,0));track.set_editor_property("family",unreal.HOEWorldSplineFamily.NARROW_GAUGE);track.set_editor_property("route_id","Forgebox_Net_Straight");track.set_editor_property("rail_head_offset_cm",15.5)
    art="/Game/HOE/Editor/Tools/ForgeboxMeasurements/TrackPreview/"
    def layer(name,spacing,repeated=False):
        l=unreal.HOESplineLayer();l.set_editor_property("mesh",unreal.load_asset(art+name));assert l.get_editor_property("mesh");l.set_editor_property("spacing_cm",spacing);l.set_editor_property("collision_profile","NoCollision")
        if repeated:l.set_editor_property("placement",unreal.HOESplinePlacement.REPEATED_MESH);l.set_editor_property("center_repeated_meshes",True);l.set_editor_property("include_end",False)
        return l
    track.set_editor_property("spline_layers",[layer("SM_Forgebox_TrackPreview_RailPair4m",400.),layer("SM_Forgebox_TrackPreview_SleeperFasteners",50.,True)])
    p=track.get_components_by_class(unreal.SplineComponent)[0];p.clear_spline_points(False)
    for i,x in enumerate((0.,6500.)):p.add_spline_point(V(x,0,0),unreal.SplineCoordinateSpace.WORLD,False);p.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    p.update_spline();track.rebuild_spline();assert track.get_editor_property("generated_pieces")==147
    net=spawn(cls("HOERailRouteNetwork"),"Forgebox_Net_ConsistNetwork",V());r=net.bake_selected_splines([track],25.);assert ok(r),r
    sid=net.get_editor_property("graph").get_editor_property("segments")[0].get_editor_property("id")
    lead=val(api.create_locomotive(net,cursor(sid,3500.)));assert lead;lead.set_actor_label("Forgebox_Net_Lead")
    for k in (unreal.HOEForgeboxWagonKind.ORE,unreal.HOEForgeboxWagonKind.WATER,unreal.HOEForgeboxWagonKind.TIMBER,unreal.HOEForgeboxWagonKind.FREIGHT,unreal.HOEForgeboxWagonKind.PASSENGER):
        car=val(api.append_wagon(lead,k));assert car;car.set_actor_label("Forgebox_Net_Wagon_"+str(len(lead.get_editor_property("consist_wagons"))))
    a=spawn(unreal.TargetPoint,"Forgebox_Net_TurnoutAnchor",V(0,5000,0));t=spawn(unreal.TargetPoint,"Forgebox_Net_TableAnchor",V(0,-5000,0));nt=val(api.create_turnout_assembly(a));nb=val(api.create_turntable_assembly(t));assert nt and nb
    nt.set_actor_label("Forgebox_Net_TurnoutGraph");nb.set_actor_label("Forgebox_Net_TableGraph")
    vs=next(x for x in sub.get_all_level_actors() if x.get_class().get_name()=="HOERailTurnoutVisual");tb=next(x for x in sub.get_all_level_actors() if x.get_class().get_name()=="HOERailTurntablePrototype");vs.set_actor_label("Forgebox_Net_Turnout");tb.set_actor_label("Forgebox_Net_Table")
    assert len(lead.get_editor_property("consist_wagons"))==5 and ok(net.validate_graph()) and ok(nt.validate_graph()) and ok(tb.validate_binding())
sub.set_selected_level_actors([]);aim=V(2200,0,0);cam=V(1000,-2500,1600);unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim));assert level.save_current_level()
print("HOE REPLICATION SANDBOX READY",len(sub.get_all_level_actors()),path)