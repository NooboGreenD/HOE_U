"""Actual SIE capsule floor and clearance, including the independent staircase approach."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world();assert w and "Forgebox_TimberBridgeTest" in w.get_path_name()
cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEBridgeKitActor")
bridges=u.GameplayStatics.get_all_actors_of_class(w,cls);assert len(bridges)==2
allactors=u.GameplayStatics.get_all_actors_of_class(w,u.Actor)
for bridge in bridges:
    ignore=[a for a in allactors if a!=bridge]
    def capsule(a,b):
        r=u.SystemLibrary.capsule_trace_single(w,a,b,35.,90.,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
        h=r[1] if isinstance(r,tuple) else r
        return h if h and h.to_tuple()[0] else None
    samples=[]
    for i in range(1,20):
        p=bridge.sample_deck(i/20.);h=capsule(p+V(0,0,220),p+V(0,0,45));assert h,(bridge.get_actor_label(),i)
        z=h.to_tuple()[4].z-p.z;assert 89.<z<91.;samples.append(z)
    for i in range(1,19):
        a=bridge.sample_deck(i/20.)+V(0,0,120);b=bridge.sample_deck((i+1)/20.)+V(0,0,120);assert capsule(a,b) is None
    sweeps=18
    if bridge.get_actor_label().endswith("Steps"):
        points=[bridge.sample_deck(0.)+bridge.get_actor_forward_vector()*(-165+i*30)+V(0,0,-85+i*17+130) for i in range(6)]
        points.append(bridge.sample_deck(.0625)+V(0,0,130))
        for a,b in zip(points,points[1:]):assert capsule(a,b) is None,(a,b);sweeps+=1
    print("HOE TIMBER BRIDGE LIVE PASS",bridge.get_actor_label(),"19 floor",sweeps,"clear sweeps",min(samples),max(samples))
print("HOE TIMBER BRIDGE LIVE ALL PASS",len(bridges))