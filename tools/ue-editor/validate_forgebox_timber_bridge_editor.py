"""Validate unit-scale timber instances, exact deck/tread samples, support and guard collision."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_TimberBridgeTest" in w.get_path_name()
actors=sub.get_all_level_actors();assert len(actors)==9,len(actors)
find=lambda l:next(a for a in actors if a.get_actor_label()==l)
for name in ("Flat","Steps"):
    bridge=find("Forgebox_Timber_"+name);a=find("Forgebox_Timber_"+name+"_A");b=find("Forgebox_Timber_"+name+"_B")
    def check():
        assert G(bridge,"span_count")==2 and G(bridge,"visual_part_count")==12+(name=="Steps") and G(bridge,"collision_box_count")==13+18*(name=="Steps"),G(bridge,"generation_status")
        h=bridge.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
        coll=[c for c in h if c.get_collision_profile_name()=="BlockAll"];vis=[c for c in h if c.get_collision_profile_name()=="NoCollision"]
        assert len(coll)==1 and len(vis)==6+(name=="Steps")
        for c in vis:
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,False);v=t.scale3d;assert max(abs(x-1.) for x in (v.x,v.y,v.z))<.0001
        assert u.MathLibrary.vector_distance(bridge.sample_deck(0.),a.get_actor_location())<.05
        assert u.MathLibrary.vector_distance(bridge.sample_deck(1.),b.get_actor_location())<.05
        span=next(c for c in vis if "SM_TimberBridge_Span"==G(c,"static_mesh").get_name());bounds=G(span,"static_mesh").get_bounding_box()
        for i in range(2):
            t=span.get_instance_transform(i,True)
            for x,alpha in ((bounds.min.x,i/2),(bounds.max.x,(i+1)/2)):
                top=t.transform_location(V(x,0,bounds.max.z));assert u.MathLibrary.vector_distance(top,bridge.sample_deck(alpha))<.2
        return sorted(c.get_instance_count() for c in vis),coll[0].get_instance_count()
    result=check()
    for _ in range(2):bridge.rebuild_bridge();assert check()==result
    ignore=[v for v in actors if v!=bridge];side=bridge.get_actor_right_vector();forward=bridge.get_actor_forward_vector()
    def trace(p,q):
        r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
        x=r[1] if isinstance(r,tuple) else r
        hit=x.to_tuple()[5] if x and x.to_tuple()[0] else None
        assert hit is not None,(name,p,q);return hit
    err=0.;ntr=0
    for t in (i/20. for i in range(1,20)):
        for dy in (-65,0,65):
            p=bridge.sample_deck(t)+side*dy;hit=trace(p+V(0,0,180),p-V(0,0,150));err=max(err,abs(hit.z-p.z));ntr+=1
    point=bridge.sample_deck(.5)+V(0,0,50);hit=trace(point,point+side*200);assert abs(u.MathLibrary.vector_distance(point,hit)-100)<.1
    if name=="Steps":
        for i in range(6):
            p=bridge.sample_deck(0.)+forward*(-165+i*30)+V(0,0,-85+i*17)
            for dy in (-65,0,65):
                q=p+side*dy;hit=trace(q+V(0,0,150),q-V(0,0,50));err=max(err,abs(hit.z-q.z));ntr+=1
    assert err<.1,(name,err)
    print("HOE TIMBER BRIDGE EDITOR PASS",name,result,ntr,"floor_err_cm",err)
assert level.save_current_level()
print("HOE TIMBER BRIDGE EDITOR ALL PASS",len(sub.get_all_level_actors()))