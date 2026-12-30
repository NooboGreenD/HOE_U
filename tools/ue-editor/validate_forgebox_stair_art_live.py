"""Actual SIE capsule floor at landings and clearance above individual steps, not walking simulation."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert w and "Forgebox_StairArtTest" in w.get_path_name()
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEStairActor")
stairs=unreal.GameplayStatics.get_all_actors_of_class(w,cls);assert len(stairs)==2
allactors=unreal.GameplayStatics.get_all_actors_of_class(w,unreal.Actor)
for stair in stairs:
    ignore=[x for x in allactors if x!=stair]
    def capsule(a,b):
        r=unreal.SystemLibrary.capsule_trace_single(w,a,b,35.,90.,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
        h=r[1] if isinstance(r,tuple) else r
        return h if h and h.to_tuple()[0] else None
    run=G(stair,"end_local").x;n=G(stair,"step_count")
    samples=[]
    for d in ([50.,550.,1050.] if n==20 else [50.,550.]):
        p=stair.sample_surface(d);h=capsule(p+V(0,0,220),p+V(0,0,45));assert h,(stair.get_actor_label(),d)
        z=h.to_tuple()[4].z-p.z;assert 89.<z<91.;samples.append(z)
    mids=[50.];x=100.
    for i in range(n):
        mids.append(x+20.);x+=40.
        if (i+1)%10==0:mids.append(x+50.);x+=100.
    assert abs(x-run)<.02,(x,run)
    for a,b in zip(mids,mids[1:]):
        p=stair.sample_surface(a)+V(0,0,130);q=stair.sample_surface(b)+V(0,0,130)
        assert capsule(p,q) is None,(stair.get_actor_label(),a,b)
    print("HOE STAIR ART LIVE PASS",stair.get_actor_label(),n,len(samples),"landing floor",len(mids)-1,"clear sweeps",min(samples),max(samples))
print("HOE STAIR ART LIVE ALL PASS",len(stairs))