"""Actual SIE capsule floor and unobstructed centerline on three modular bridge prototypes."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert w and "Forgebox_RigidBridgeTest" in w.get_path_name()
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERigidBridgeActor")
bridges=unreal.GameplayStatics.get_all_actors_of_class(w,cls);assert len(bridges)==3
allactors=unreal.GameplayStatics.get_all_actors_of_class(w,unreal.Actor)
for bridge in bridges:
    ignore=[x for x in allactors if x!=bridge]
    def capsule(a,b):
        r=unreal.SystemLibrary.capsule_trace_single(w,a,b,35.,90.,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
        h=r[1] if isinstance(r,tuple) else r
        return h if h and h.to_tuple()[0] else None
    samples=[]
    for i in range(1,20):
        p=bridge.sample_deck(i/20.);h=capsule(p+V(0,0,220),p+V(0,0,45));assert h,(bridge.get_actor_label(),i)
        z=h.to_tuple()[4].z-p.z;assert 85.<z<110.;samples.append(z)
    for i in range(1,19):
        a=bridge.sample_deck(i/20.)+V(0,0,120);b=bridge.sample_deck((i+1)/20.)+V(0,0,120)
        assert capsule(a,b) is None,(bridge.get_actor_label(),i)
    print("HOE RIGID BRIDGE LIVE PASS",bridge.get_actor_label(),G(bridge,"span_count"),"19 floor 18 clear sweeps",min(samples),max(samples))
print("HOE RIGID BRIDGE LIVE ALL PASS",len(bridges))
