"""Check three actual generated bridges: exact end poses, instance counts, repeated rebuild and collision."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_RigidBridgeTest" in w.get_path_name() and not level.is_in_play_in_editor()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);actors=sub.get_all_level_actors()
assert len(actors)==11,len(actors)
find=lambda label:next(a for a in actors if a.get_actor_label()==label)
for name,n,span,width in (("Stone",3,600.,400.),("Timber",4,600.,300.),("Industrial",3,500.,400.)):
    bridge=find("Forgebox_BridgeTest_"+name);a=find("Forgebox_BridgeTest_"+name+"_A");b=find("Forgebox_BridgeTest_"+name+"_B")
    def check():
        assert G(bridge,"span_count")==n and G(bridge,"pier_count")==n-1 and G(bridge,"abutment_count")==2 and abs(G(bridge,"actual_span_cm")-span)<.02
        h=bridge.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
        coll=[c for c in h if c.get_collision_profile_name()=="BlockAll"]; visual=[c for c in h if c.get_collision_profile_name()=="NoCollision"]
        assert len(coll)==1 and len(visual)==5,(name,len(coll),len(visual))
        assert coll[0].get_instance_count()==n+2*n+n+1
        expected=sorted([n,n-1,2,2*n,n if name=="Stone" else 4*n])
        counts=sorted(c.get_instance_count() for c in visual);assert counts==expected,(name,counts,expected)
        assert unreal.MathLibrary.vector_distance(bridge.sample_deck(0.),a.get_actor_location())<.05
        assert unreal.MathLibrary.vector_distance(bridge.sample_deck(1.),b.get_actor_location())<.05
        deck=next(c for c in visual if G(c,"static_mesh")==G(bridge,"deck_mesh") and c.get_instance_count()==n)
        bounds=G(bridge,"deck_mesh").get_bounding_box();cy=(bounds.min.y+bounds.max.y)*.5
        for i in range(n):
            t=deck.get_instance_transform(i,True)
            for x,alpha in ((bounds.min.x,i/n),(bounds.max.x,(i+1)/n)):
                top=t.transform_location(V(x,cy,bounds.max.z))
                assert unreal.MathLibrary.vector_distance(top,bridge.sample_deck(alpha))<.08,(name,i,alpha,top)
        return counts,coll[0].get_instance_count()
    result=check()
    for _ in range(2):bridge.rebuild_bridge();assert check()==result
    ignore=[x for x in actors if x!=bridge];side=bridge.get_actor_right_vector()
    def trace(p,q):
        r=unreal.SystemLibrary.line_trace_single(w,p,q,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
        x=r[1] if isinstance(r,tuple) else r
        assert x and x.to_tuple()[0],("no collision",name,p,q)
        return x.to_tuple()[5]
    error=0.
    alphas=sorted(set([i/20. for i in range(1,20)]+[i/n for i in range(1,n)]))
    for t in alphas:
        for dy in (-width*.35,0,width*.35):
            p=bridge.sample_deck(t)+side*dy;hit=trace(p+V(0,0,180),p-V(0,0,150));error=max(error,abs(hit.z-p.z))
    assert error<.15,(name,error)
    p=bridge.sample_deck(.5)+V(0,0,50);hit=trace(p,p+side*(width*.5+80))
    side_distance=unreal.MathLibrary.vector_distance(p,hit);assert abs(side_distance-width*.5)<1,(name,side_distance)
    station=bridge.sample_deck(1/n);base=min(a.get_actor_location().z,b.get_actor_location().z)-400.
    station=V(station.x,station.y,base+100.);forward=bridge.get_actor_forward_vector()
    pier_hit=trace(station-forward*200.,station+forward*200.)
    along=unreal.MathLibrary.dot_vector_vector(pier_hit-station,forward)
    assert abs(along+min(110.,span*.20)*.5)<.2,(name,along)
    print("HOE RIGID BRIDGE EDITOR PASS",name,result,len(alphas)*3,error,"guard_cm",side_distance,"pier_x_cm",along)
assert level.save_current_level()
print("HOE RIGID BRIDGE EDITOR ALL PASS",len(sub.get_all_level_actors()))
