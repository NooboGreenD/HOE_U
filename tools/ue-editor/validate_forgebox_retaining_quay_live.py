"""Actual SIE capsule checks on the traversable quay promenade (unguarded water edge is deliberate)."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world();assert w and "Forgebox_RetainingQuayTest" in w.get_path_name()
cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
a=next(v for v in u.GameplayStatics.get_all_actors_of_class(w,cls) if v.get_actor_label()=="Forgebox_Quay_Quay")
allactors=u.GameplayStatics.get_all_actors_of_class(w,u.Actor);ignore=[v for v in allactors if v!=a]
s=G(a,"path_spline");length=s.get_spline_length()
def route(t):
    d=t*length;p=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
    return p-s.get_right_vector_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)*150+V(0,0,340)
def cap(p,q):
    r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h if h and h.to_tuple()[0] else None
for i in range(1,20):
    p=route(i/20.);h=cap(p+V(0,0,220),p+V(0,0,45));assert h
    assert 85.<h.to_tuple()[4].z-p.z<110
for i in range(1,19):
    p=route(i/20.)+V(0,0,120);q=route((i+1)/20.)+V(0,0,120);assert cap(p,q) is None
print("HOE QUAY LIVE PASS 19 floor 18 clear sweeps")