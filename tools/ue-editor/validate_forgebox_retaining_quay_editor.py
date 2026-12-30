"""Validate visual layer counts, spline boundaries, actual crest and quay walkway collision."""
import unreal as u,math
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RetainingQuayTest" in w.get_path_name()
actors=sub.get_all_level_actors();assert len(actors)==4,len(actors)
find=lambda l:next(a for a in actors if a.get_actor_label()==l)
def trace(actor,p,q):
    r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[a for a in actors if a!=actor],u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    assert h and h.to_tuple()[0],(actor.get_actor_label(),p,q)
    return h.to_tuple()[5]
for name,height in (("Wall",200.),("Quay",300.)):
    a=find("Forgebox_Quay_"+name);s=G(a,"path_spline");length=s.get_spline_length();n=math.ceil((length-.05)/400.)
    nprops=math.ceil((length-.05)/800.) if name=="Quay" else 0
    def check():
        body=a.get_components_by_class(u.SplineMeshComponent);props=a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
        expected=n*(4 if name=="Quay" else 3)+nprops;assert G(a,"generated_pieces")==expected,(name,expected,G(a,"generated_pieces"))
        assert len(body)==n*(4 if name=="Quay" else 3) and len(props)==(1 if name=="Quay" else 0)
        if props:assert props[0].get_instance_count()==nprops
        groups={}
        for c in body:groups.setdefault(G(c,"static_mesh").get_name(),[]).append(c)
        expectedkeys={"SM_RetainingQuay_Wall","SM_RetainingQuay_Plinth","SM_RetainingQuay_Coping"}|({"SM_RetainingQuay_Walk"} if name=="Quay" else set())
        assert set(groups)==expectedkeys and all(len(v)==n for v in groups.values())
        for key,components in groups.items():
            ordered=sorted(components,key=lambda c:c.get_start_position().x)
            for x,y in zip(ordered,ordered[1:]):assert u.MathLibrary.vector_distance(x.get_end_position(),y.get_start_position())<.2,(key,x.get_end_position(),y.get_start_position())
        return expected
    result=check()
    for _ in range(2):a.rebuild_spline();assert check()==result
    err=0.;ntr=0
    for i in range(1,20):
        d=length*i/20.;p=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);right=s.get_right_vector_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
        offsets=(-150.,-190.,-90.) if name=="Quay" else (0.,-30.,30.)
        for off in offsets:
            q=p+right*off+V(0,0,height+40);hit=trace(a,q+V(0,0,150),q-V(0,0,80));err=max(err,abs(hit.z-q.z));ntr+=1
    assert err<1.5,(name,err)
    print("HOE QUAY EDITOR PASS",name,result,ntr,"crest_err_cm",err,"length",length)
assert level.save_current_level()
print("HOE QUAY EDITOR ALL PASS",len(sub.get_all_level_actors()))