"""Validate unit-scale instances, contact seams and blocking floor/guards/supports."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_ExactBridgeTest" in w.get_path_name()
actors=sub.get_all_level_actors();assert len(actors)==12,len(actors)
find=lambda l:next(a for a in actors if a.get_actor_label()==l)
roles=u.HOEBridgeKitAnchor
def anchors(role,n):
    if role==roles.SPAN_CENTER:return [(i+.5)*600 for i in range(n)]
    if role==roles.INTERIOR_BOUNDARY:return [i*600 for i in range(1,n)]
    if role==roles.ALL_BOUNDARIES:return [i*600 for i in range(n+1)]
    if role==roles.START:return [0]
    return [n*600]
for name,n in (("Three",3),("Two",2),("One",1)):
    bridge=find("Forgebox_Exact_"+name);a=find("Forgebox_Exact_"+name+"_A");b=find("Forgebox_Exact_"+name+"_B");kit=G(bridge,"kit")
    def check():
        assert G(bridge,"span_count")==n and G(bridge,"visual_part_count")==14*n+4 and G(bridge,"collision_box_count")==7*n-2
        h=bridge.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
        coll=[c for c in h if c.get_collision_profile_name()=="BlockAll"];vis=[c for c in h if c.get_collision_profile_name()=="NoCollision"]
        assert len(coll)==1 and coll[0].get_instance_count()==7*n-2
        expected={};actual={}
        def pkey(p):return round(p.x,2),round(p.y,2),round(p.z,2)
        for part in G(kit,"visual_parts"):
            mesh=G(part,"mesh").get_name();t=G(part,"local_transform")
            for x in anchors(G(part,"anchor"),n):expected.setdefault(mesh,[]).append(pkey(t.translation+V(x,0,0)))
        for c in vis:
            mesh=G(c,"static_mesh").get_name();actual[mesh]=[]
            assert c.get_instance_count()>0
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,False)
                assert pkey(t.scale3d)==(1.,1.,1.),(mesh,t.scale3d)
                actual[mesh].append(pkey(t.translation))
        assert {k:sorted(v) for k,v in actual.items()}=={k:sorted(v) for k,v in expected.items()},(name,actual,expected)
        assert u.MathLibrary.vector_distance(bridge.sample_deck(0.),a.get_actor_location())<.05
        assert u.MathLibrary.vector_distance(bridge.sample_deck(1.),b.get_actor_location())<.05
        deck=next(c for c in vis if "SM_StoneBridge_Deck"==G(c,"static_mesh").get_name());bounds=G(deck,"static_mesh").get_bounding_box()
        for i in range(n):
            t=deck.get_instance_transform(i,True)
            for x,alpha in ((bounds.min.x,i/n),(bounds.max.x,(i+1)/n)):
                top=t.transform_location(V(x,0,bounds.max.z))
                assert u.MathLibrary.vector_distance(top,bridge.sample_deck(alpha))<.2,(name,i,alpha,top)
        return len(vis),G(bridge,"visual_part_count"),coll[0].get_instance_count()
    result=check()
    for _ in range(2):bridge.rebuild_bridge();assert check()==result
    ignore=[v for v in actors if v!=bridge];side=bridge.get_actor_right_vector()
    def trace(p,q,required=True):
        r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
        x=r[1] if isinstance(r,tuple) else r
        hit=x.to_tuple()[5] if x and x.to_tuple()[0] else None
        if required:assert hit is not None,(name,p,q)
        return hit
    alphas=sorted(set([i/20. for i in range(1,20)]+[i/n for i in range(1,n)]))
    err=0.
    for t in alphas:
        for dy in (-210,0,210):
            p=bridge.sample_deck(t)+side*dy;hit=trace(p+V(0,0,180),p-V(0,0,150));err=max(err,abs(hit.z-p.z))
    assert err<.1
    point=bridge.sample_deck(.5)+V(0,0,50);hit=trace(point,point+side*400);assert abs(u.MathLibrary.vector_distance(point,hit)-300)<.1
    for i in range(n):
        p=bridge.sample_deck((i+.5)/n)-V(0,0,200);assert trace(p-side*400,p+side*400,False) is None,(name,i,"arch opening")
    print("HOE EXACT BRIDGE EDITOR PASS",name,result,len(alphas)*3,"floor_err_cm",err,"open arches",n)
assert level.save_current_level()
print("HOE EXACT BRIDGE EDITOR ALL PASS",len(sub.get_all_level_actors()))