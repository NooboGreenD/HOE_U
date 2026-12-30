"""Actual SIE collision and walking capsule clearance of authored rope bridge; cosmetic flex is separate."""
import unreal,math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert w
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERopeBridgeActor")
bridge=next(x for x in unreal.GameplayStatics.get_all_actors_of_class(w,cls) if x.get_actor_label().startswith("HOE_RopeBridge_"))
n=bridge.get_editor_property("plank_count");m=bridge.get_editor_property("rope_segments")
r=bridge.get_components_by_class(unreal.SplineMeshComponent)
h=bridge.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
assert n>0 and len(r)==m and len(h)==5
actors=unreal.GameplayStatics.get_all_actors_of_class(w,unreal.Actor)
ignore=[a for a in actors if a!=bridge]
def capsule(a,b):
    v=unreal.SystemLibrary.capsule_trace_single(w,a,b,35.,90.,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
    p=v[1] if isinstance(v,tuple) else v
    return p if p and p.to_tuple()[0] else None
def floor_samples():
    samples=[]
    for i in range(1,20):
        p=bridge.sample_deck(i/20.)
        v=capsule(p+unreal.Vector(0,0,220),p+unreal.Vector(0,0,45))
        assert v,("capsule floor missing",i,p)
        z=v.to_tuple()[4].z-p.z
        assert 85.<z<110.,(i,z)
        samples.append(z)
    return samples
def ropes():
    return [(x.get_start_position(),x.get_end_position()) for x in r]
first=floor_samples()
bridge.evaluate_rope_sway(0.);p0=ropes()
bridge.evaluate_rope_sway(1.3);p1=ropes()
delta=[unreal.MathLibrary.vector_distance(a,b) for x,y in zip(p0,p1) for a,b in zip(x,y)]
assert .5<max(delta)<3.1 and sum(d<.0001 for d in delta)>=8
second=floor_samples()
assert max(abs(a-b) for a,b in zip(first,second))<.001
for i in range(1,19):
    a=bridge.sample_deck(i/20.)+unreal.Vector(0,0,120)
    b=bridge.sample_deck((i+1)/20.)+unreal.Vector(0,0,120)
    assert not capsule(a,b),("centerline capsule obstructed",i)
print("HOE ROPE LIVE PASS",n,m,"capsule 70x180cm",min(first),max(first),"rope_max_cm",max(delta))
