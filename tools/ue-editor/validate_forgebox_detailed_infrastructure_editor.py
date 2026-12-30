"""Real actor instances, pipe seams and collision, rope collision and cosmetic motion."""
import unreal as u,math
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_DetailedInfrastructureTest" in w.get_path_name()
actors=sub.get_all_level_actors();assert len(actors)==9,len(actors)
find=lambda l:next(a for a in actors if a.get_actor_label()==l)
def trace(actor,p,q,required=True):
    r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[a for a in actors if a!=actor],u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    hit=h.to_tuple()[5] if h and h.to_tuple()[0] else None
    if required:assert hit is not None,(actor.get_actor_label(),p,q)
    return hit
bridge=find("Forgebox_Detailed_Rope")
def rope_check():
    assert G(bridge,"detailed_visual_kit") and G(bridge,"plank_count")==46 and G(bridge,"rope_segments")==48
    h=bridge.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
    vis=[c for c in h if c.get_collision_profile_name()=="NoCollision"];coll=[c for c in h if c.get_collision_profile_name()=="BlockAll"]
    assert sorted(c.get_instance_count() for c in vis)==[4,17,34,46,102],[(G(c,"static_mesh").get_name(),c.get_instance_count()) for c in vis]
    assert sorted(c.get_instance_count() for c in coll)==[4,34,46]
    cables=bridge.get_components_by_class(u.SplineMeshComponent);assert len(cables)==48
    assert len(bridge.get_components_by_class(u.BoxComponent))==16
    for c in cables:assert G(c,"static_mesh").get_name()=="SM_RopeBridge_Rope" and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    err=0.
    for i in range(1,20):
        p=bridge.sample_deck(i/20.)
        for dy in (-60,0,60):
            q=p+bridge.get_actor_right_vector()*dy;hit=trace(bridge,q+V(0,0,180),q-V(0,0,150));err=max(err,abs(hit.z-q.z))
    assert err<.2,err
    return err
e=rope_check()
for _ in range(2):bridge.rebuild_bridge();assert abs(rope_check()-e)<.001
cables=bridge.get_components_by_class(u.SplineMeshComponent)
p0=[c.get_start_position() for c in cables];bridge.evaluate_rope_sway(1.7)
delta=max(u.MathLibrary.vector_distance(p,c.get_start_position()) for p,c in zip(p0,cables));assert .1<delta<6,delta
bridge.evaluate_rope_sway(0.);print("HOE DETAIL ROPE EDITOR PASS",G(bridge,"plank_count"),G(bridge,"rope_segments"),e,"sway_cm",delta)
for name in ("Straight","Curve"):
    a=find("Forgebox_Detailed_Pipe"+name);s=G(a,"path_spline");length=s.get_spline_length()
    n=math.ceil((length-.05)/300.)
    def check():
        body=a.get_components_by_class(u.SplineMeshComponent);flange=a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
        assert len(body)==n and len(flange)==1 and flange[0].get_instance_count()==n+1 and G(a,"generated_pieces")==2*n+1,(name,n,len(body),len(flange),G(a,"generated_pieces"))
        assert all(G(c,"static_mesh").get_name()=="SM_SteamPipe_PipeBody" for c in body) and G(flange[0],"static_mesh").get_name()=="SM_SteamPipe_Flange"
        body=sorted(body,key=lambda c:c.get_start_position().x)
        for i,c in enumerate(body):
            start=s.get_location_at_distance_along_spline(length*i/n,u.SplineCoordinateSpace.LOCAL);end=s.get_location_at_distance_along_spline(length*(i+1)/n,u.SplineCoordinateSpace.LOCAL)
            assert u.MathLibrary.vector_distance(c.get_start_position(),start)<.1 and u.MathLibrary.vector_distance(c.get_end_position(),end)<.1,(name,i,c.get_start_position(),c.get_end_position(),start,end)
        for i in range(n+1):
            t=flange[0].get_instance_transform(i,True);p=s.get_location_at_distance_along_spline(length*i/n,u.SplineCoordinateSpace.WORLD)
            assert u.MathLibrary.vector_distance(t.translation,p)<.1
        if name=="Straight":
            for d in (150.,450.,750.,1050.):
                p=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);hit=trace(a,p+V(0,0,100),p-V(0,0,100));assert abs(hit.z-p.z-30.)<3,(name,d,hit,p)
        return len(body),flange[0].get_instance_count()
    result=check()
    for _ in range(2):a.rebuild_spline();assert check()==result
    print("HOE DETAIL PIPE EDITOR PASS",name,result,length)
assert level.save_current_level()
print("HOE DETAIL INFRA EDITOR ALL PASS",len(sub.get_all_level_actors()))