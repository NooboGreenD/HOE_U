"""Exact bridge from a straight reference spline and separately from markers with optional pipe."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_TimberBridgeTest" in w.get_path_name() and not level.is_in_play_in_editor()
dest="/Game/HOE/Art/Infrastructure/Forgebox/IndustrialBridge5m/"
flat=u.load_asset(dest+"DA_HOE_IndustrialBridge5m");pipes=u.load_asset(dest+"DA_HOE_IndustrialBridge5m_Pipes");assert flat and pipes
path="/Game/HOE/Maps/Forgebox_IndustrialBridgeTest";assert not u.EditorAssetLibrary.does_asset_exist(path)
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path("Forgebox_IndustrialBridgeTest");return a
def floor(label,p,scale):
    a=spawn(u.StaticMeshActor,label,p);a.set_actor_scale3d(scale);c=a.get_components_by_class(u.StaticMeshComponent)[0]
    c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
def val(r):return r[0] if isinstance(r,tuple) else r
api=u.HOEForgeboxBridgeAuthoring
def setpath(a,points,enabled=False,closed=False):
    S(a,"generate_geometry",enabled);k=G(a,"path_spline");k.clear_spline_points(False)
    for i,p in enumerate(points):
        k.add_spline_point(p,u.SplineCoordinateSpace.WORLD,False);k.set_spline_point_type(i,u.SplinePointType.LINEAR,False)
    k.set_closed_loop(closed,False);k.update_spline();a.rebuild_spline();return k
def snapshot(a):
    s=G(a,"path_spline");vec=lambda v:(v.x,v.y,v.z)
    return (G(a,"generate_geometry"),G(a,"generated_pieces"),s.is_closed_loop(),s.get_spline_length(),tuple(vec(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(s.get_number_of_spline_points())))
with u.ScopedEditorTransaction("Forgebox industrial exact bridge and spline tests"):
    settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));settings.set_editor_property("default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
    floor("Forgebox_Industrial_Foundation",V(600,0,-50),V(55,55,1))
    light=spawn(u.DirectionalLight,"Forgebox_Industrial_Light",V(0,0,1200),u.Rotator(pitch=-45,yaw=-30));light.get_components_by_class(u.DirectionalLightComponent)[0].set_editor_property("intensity",4.)
    cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
    axis=spawn(cls,"Forgebox_Industrial_ReferenceAxis",V(0,-1200,350))
    setpath(axis,[V(0,-1200,350),V(500,-1200,350),V(1000,-1200,350)])
    before=snapshot(axis);n=len(sub.get_all_level_actors());r=api.create_exact_kit_bridge_from_spline(axis,flat);bridge=val(r);assert bridge,r
    bridge.set_actor_label("Forgebox_Industrial_Spline")
    assert snapshot(axis)==before and len(sub.get_all_level_actors())==n+1 and G(bridge,"span_count")==2
    assert not val(api.create_exact_kit_bridge_from_spline(axis,flat))
    assert snapshot(axis)==before and len(sub.get_all_level_actors())==n+1
    print("HOE INDUSTRIAL SPLINE CREATED",G(bridge,"generation_status"),"source unchanged",before)
    a=spawn(u.TargetPoint,"Forgebox_Industrial_PipeStart",V(1800,-600,350));b=spawn(u.TargetPoint,"Forgebox_Industrial_PipeEnd",V(1800,400,350))
    n=len(sub.get_all_level_actors());bridge=val(api.create_exact_kit_bridge(a,b,pipes));assert bridge;bridge.set_actor_label("Forgebox_Industrial_Pipes")
    assert G(bridge,"span_count")==2 and len(sub.get_all_level_actors())==n+1
    bad=spawn(cls,"Forgebox_Industrial_InvalidAxis",V(-1700,-200,350))
    p0=V(-1700,-200,350)
    cases=[("bend",[p0,p0+V(500,80,0),p0+V(1000,0,0)],False,False),
           ("grade",[p0,p0+V(500,0,25),p0+V(1000,0,0)],False,False),
           ("length",[p0,p0+V(950,0,0)],False,False),
           ("geometry enabled",[p0,p0+V(1000,0,0)],True,False),
           ("closed",[p0,p0+V(500,0,0),p0+V(1000,0,0)],False,True)]
    for name,points,en,closed in cases:
        setpath(bad,points,en,closed);before=snapshot(bad);n=len(sub.get_all_level_actors())
        result=api.create_exact_kit_bridge_from_spline(bad,flat);assert not val(result),(name,result)
        assert before==snapshot(bad) and len(sub.get_all_level_actors())==n
        print("HOE INDUSTRIAL SPLINE REFUSED",name,"source unchanged",before)
    setpath(bad,cases[0][1]) # Keep one harmless diagnostic curve far outside the bridge test camera.
sub.set_selected_level_actors([])
aim=V(1800,-100,160);cam=V(420,-1600,1250)
u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE INDUSTRIAL FIXTURE READY",len(sub.get_all_level_actors()))