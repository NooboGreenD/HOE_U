"""Actual SIE walkable rope deck capsule tests and visual-only sway; pipe floor collision independent."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world();assert w and "Forgebox_DetailedInfrastructureTest" in w.get_path_name()
cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERopeBridgeActor")
bridges=u.GameplayStatics.get_all_actors_of_class(w,cls);assert len(bridges)==1
a=bridges[0];allactors=u.GameplayStatics.get_all_actors_of_class(w,u.Actor);ignore=[x for x in allactors if x!=a]
def cap(p,q):
    r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h if h and h.to_tuple()[0] else None
for i in range(1,20):
    p=a.sample_deck(i/20.);h=cap(p+V(0,0,220),p+V(0,0,45));assert h
    assert 85.<h.to_tuple()[4].z-p.z<110
for i in range(1,19):
    p=a.sample_deck(i/20.)+V(0,0,130);q=a.sample_deck((i+1)/20.)+V(0,0,130);assert cap(p,q) is None
print("HOE DETAIL INFRA LIVE PASS 19 floor 18 clear sweeps")