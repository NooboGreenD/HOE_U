"""Native turnout and three new terminal extensions on a new isolated map only."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_Net_ReplicationTest" in w.get_path_name() and not level.is_in_play_in_editor()
old=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_Net_Track")
layers=list(G(old,"spline_layers"))
path="/Game/HOE/Maps/Forgebox_RailConnectionTest"
assert not unreal.EditorAssetLibrary.does_asset_exist(path),"Existing fixture, do not overwrite"
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
cls=lambda n:unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
val=lambda r:r[0] if isinstance(r,tuple) else r
folder="Forgebox_RailConnectionTest"
def spawn(c,label,p,rot=unreal.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path(folder);return a
def spline(label,p,q,geometry=True):
    a=spawn(cls("HOEWorldSplineActor"),label,p);a.set_editor_property("route_id",label);a.set_editor_property("family",unreal.HOEWorldSplineFamily.NARROW_GAUGE)
    a.set_editor_property("rail_head_offset_cm",15.5);a.set_editor_property("spline_layers",layers if geometry else [])
    a.set_editor_property("generate_geometry",geometry)
    s=a.get_components_by_class(unreal.SplineComponent)[0];s.clear_spline_points(False)
    for i,pos in enumerate((p,q)):
        s.add_spline_point(pos,unreal.SplineCoordinateSpace.WORLD,False);s.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    s.update_spline();a.rebuild_spline()
    if geometry:assert G(a,"generated_pieces")>0
    return a
with unreal.ScopedEditorTransaction("Forgebox: isolated endpoint connection fixtures"):
    settings=next(iter(unreal.GameplayStatics.get_all_actors_of_class(w,unreal.WorldSettings)))
    settings.set_editor_property("default_game_mode",unreal.load_class(None,"/Script/Engine.GameModeBase"))
    floor=spawn(unreal.StaticMeshActor,"Forgebox_Connect_Floor",V(1000,0,-200));floor.set_actor_scale3d(V(210,120,1))
    c=floor.get_components_by_class(unreal.StaticMeshComponent)[0];c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
    light=spawn(unreal.DirectionalLight,"Forgebox_Connect_Light",V(0,0,1000),unreal.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(unreal.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    anchor=spawn(unreal.TargetPoint,"Forgebox_Connect_Anchor",V())
    net=val(unreal.HOEForgeboxRailAuthoring.create_turnout_assembly(anchor));assert net;net.set_actor_label("Forgebox_Connect_Network")
    vis=next(a for a in sub.get_all_level_actors() if a.get_class().get_name()=="HOERailTurnoutVisual");vis.set_actor_label("Forgebox_Connect_Turnout")
    graph=G(net,"graph");j=G(graph,"junctions")[0]
    by={str(G(s,"id")):s for s in G(graph,"segments")}
    stem=by[str(G(j,"stem"))];straight=by[str(G(vis,"straight_branch"))];branch=by[str(G(vis,"diverging_branch"))]
    def endpoint(s,bStart):
        samples=G(s,"samples");idx=0 if bStart else -1;near=1 if bStart else -2
        p=G(samples[idx],"position")-V(0,0,15.5);q=G(samples[near],"position")-V(0,0,15.5)
        v=p-q;length=(v.x*v.x+v.y*v.y+v.z*v.z)**.5;assert length>0;return p,v*(1./length)
    p,d=endpoint(straight,False);extension=spline("Forgebox_Connect_StraightExt",p+d*2500,p)
    p,d=endpoint(stem,True);spline("Forgebox_Connect_StemExt",p,p+d*3000)
    p,d=endpoint(branch,False);spline("Forgebox_Connect_BranchExt",p,p+d*2500)
sub.set_selected_level_actors([net,extension])
aim=V(6700,0,0);cam=V(5700,-2000,1100);unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
assert level.save_current_level()
print("HOE APPEND FIXTURE READY",len(sub.get_all_level_actors()),list(by))
