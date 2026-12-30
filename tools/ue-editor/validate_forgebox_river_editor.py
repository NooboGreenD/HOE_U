"""Validate actual generated river sections, material slots, collisions, safe rejection/rebuild and read-only survey."""
import unreal as u
import math
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_RiverSplineTest" in w.get_path_name() and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors()
def find(label):return next(a for a in actors if a.get_actor_label()==label)
def trace(a,pos):
    r=u.SystemLibrary.line_trace_single(w,pos+V(0,0,500),pos-V(0,0,500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,
        [q for q in actors if q!=a],u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    assert h and h.to_tuple()[0],(a.get_actor_label(),pos)
    return h.to_tuple()[5]
def check(a,expect_collision=True):
    assert G(a,"last_build_valid"),G(a,"generation_status")
    water=G(a,"water_mesh");channel=G(a,"channel_mesh")
    assert water.get_num_sections()==3 and channel.get_num_sections()==5
    assert water.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and channel.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
    expected_w=("Water","Shallow","Shallow")
    expected_c=("Bed","WetBank","WetBank","Bank","Bank")
    assert [water.get_material(i).get_name() for i in range(3)]==["M_Forgebox_River_"+n for n in expected_w]
    assert [channel.get_material(i).get_name() for i in range(5)]==["M_Forgebox_River_"+n for n in expected_c]
    if not expect_collision:return
    s=G(a,"path_spline");p=G(a,"profile");length=s.get_spline_length();err=0.;ntr=0
    for i in range(1,20):
        d=length*i/20.;q=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
        dz=G(p,"depth_cm")*s.get_scale_at_distance_along_spline(d).z
        z=q.z-dz;hit=trace(a,q);err=max(err,abs(hit.z-z));ntr+=1
    assert err<8.,(a.get_actor_label(),"center bed collision error",err)
    return err,ntr
for name in ("Stream","Torrent","Wide"):
    a=find("Forgebox_River_"+name)
    check(a)
    before=(G(a,"last_valid_sample_count"),G(a,"last_valid_length_cm"),G(a,"last_valid_min_width_cm"),G(a,"last_valid_max_width_cm"))
    assert before[3]>before[2]
    for _ in range(2):
        a.rebuild_river();assert check(a)[1]==19
        assert before==(G(a,"last_valid_sample_count"),G(a,"last_valid_length_cm"),G(a,"last_valid_min_width_cm"),G(a,"last_valid_max_width_cm"))
    s=G(a,"path_spline");q=s.get_location_at_distance_along_spline(s.get_spline_length()*.5,u.SplineCoordinateSpace.WORLD)
    initial_hit=trace(a,q)
    p=G(a,"profile");width=G(p,"water_width_cm");S(p,"water_width_cm",0.);S(a,"profile",p)
    a.rebuild_river();assert not G(a,"last_build_valid"),G(a,"generation_status")
    assert G(a,"water_mesh").get_num_sections()==3 and G(a,"channel_mesh").get_num_sections()==5
    assert abs(trace(a,q).z-initial_hit.z)<.1,"Rejected generation changed collision"
    S(p,"water_width_cm",width);S(a,"profile",p);a.rebuild_river()
    err,ntr=check(a)
    survey=a.survey_river_terrain(10000.)
    assert G(survey,"valid") and G(survey,"landscape_hits")==0,G(survey,"status")
    assert G(survey,"missing_samples")==3*G(a,"last_valid_sample_count")
    assert not G(a.survey_river_terrain(0.),"valid")
    if name=="Torrent":assert G(a,"last_valid_rapid_intervals")>0
    print("HOE RIVER EDITOR PASS",name,"sections 3/5, rebuild x2, rejected old geometry retained, collision",ntr,"max_z_error_cm",err,G(survey,"status"))
# Explicit scoped editor transaction: geometry/parameters must both restore, then leave accepted sample unchanged.
a=find("Forgebox_River_Stream");orig=G(G(a,"profile"),"water_width_cm");orig_min=G(a,"last_valid_min_width_cm")
with u.ScopedEditorTransaction("Forgebox river width proof"):
    a.modify();p=G(a,"profile");S(p,"water_width_cm",orig+40.);S(a,"profile",p);a.rebuild_river()
assert abs(G(a,"last_valid_min_width_cm")-orig_min-40.)<.1
u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO")
assert abs(G(G(a,"profile"),"water_width_cm")-orig)<.1 and abs(G(a,"last_valid_min_width_cm")-orig_min)<.1, "River Undo did not restore geometry/profile"
check(a)
u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO")
assert abs(G(G(a,"profile"),"water_width_cm")-orig-40.)<.1 and abs(G(a,"last_valid_min_width_cm")-orig_min-40.)<.1, "River Redo failed"
check(a)
u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO")
assert abs(G(G(a,"profile"),"water_width_cm")-orig)<.1 and abs(G(a,"last_valid_min_width_cm")-orig_min)<.1
check(a)
print("HOE RIVER EDITOR UNDO REDO PASS; original width restored")
assert len(sub.get_all_level_actors())==len(actors)
assert level.save_current_level()
print("HOE RIVER EDITOR ALL PASS",len(actors))
