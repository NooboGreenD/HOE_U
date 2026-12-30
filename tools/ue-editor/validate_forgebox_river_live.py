"""Actual SIE world: section components and riverbed collision survive world duplication. No player/profile use."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_game_world()
assert w and "Forgebox_RiverSplineTest" in w.get_path_name(),w
cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERiverSplineActor")
actors=u.GameplayStatics.get_all_actors_of_class(w,u.Actor)
rivers=u.GameplayStatics.get_all_actors_of_class(w,cls);assert len(rivers)==3,len(rivers)
for a in rivers:
    assert G(a,"last_build_valid"),G(a,"generation_status")
    water=G(a,"water_mesh");channel=G(a,"channel_mesh")
    assert water.get_num_sections()==3 and channel.get_num_sections()==5
    assert water.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    s=G(a,"path_spline");profile=G(a,"profile");length=s.get_spline_length();err=0.
    for i in range(1,16):
        d=length*i/16.;p=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
        expected=p.z-G(profile,"depth_cm")*s.get_scale_at_distance_along_spline(d).z
        r=u.SystemLibrary.line_trace_single(w,p+V(0,0,500),p-V(0,0,500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,
            [q for q in actors if q!=a],u.DrawDebugTrace.NONE,True)
        h=r[1] if isinstance(r,tuple) else r
        assert h and h.to_tuple()[0],a.get_name()
        err=max(err,abs(h.to_tuple()[5].z-expected))
    assert err<8.,(a.get_name(),err)
    print("HOE RIVER SIE PASS",a.get_name(),"3/5 sections, 15 traces, bed_error_cm",err)
print("HOE RIVER SIE ALL PASS",len(rivers))
