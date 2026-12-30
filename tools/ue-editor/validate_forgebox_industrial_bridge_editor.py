"""Validate unit-scale exact industrial bridge, optional pipe, deck/guard seams and immutable source spline."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_IndustrialBridgeTest" in w.get_path_name()
actors=sub.get_all_level_actors();assert len(actors)==8,len(actors)
find=lambda l:next(a for a in actors if a.get_actor_label()==l)
axis=find("Forgebox_Industrial_ReferenceAxis");s=G(axis,"path_spline");assert not G(axis,"generate_geometry") and G(axis,"generated_pieces")==0 and abs(s.get_spline_length()-1000.)<.02 and s.get_number_of_spline_points()==3
for name in ("Spline","Pipes"):
    bridge=find("Forgebox_Industrial_"+name)
    def check():
        assert G(bridge,"span_count")==2 and G(bridge,"visual_part_count")==13+2*(name=="Pipes") and G(bridge,"collision_box_count")==15,G(bridge,"generation_status")
        h=bridge.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
        coll=[c for c in h if c.get_collision_profile_name()=="BlockAll"];vis=[c for c in h if c.get_collision_profile_name()=="NoCollision"]
        assert len(coll)==1 and len(vis)==7+(name=="Pipes")
        for c in vis:
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,False);v=t.scale3d;assert max(abs(x-1.) for x in (v.x,v.y,v.z))<.0001
        deck=next(c for c in vis if "SM_IndustrialBridge_Deck"==G(c,"static_mesh").get_name());bounds=G(deck,"static_mesh").get_bounding_box()
        for i in range(2):
            t=deck.get_instance_transform(i,True)
            for x,alpha in ((bounds.min.x,i/2),(bounds.max.x,(i+1)/2)):
                top=t.transform_location(V(x,0,bounds.max.z));assert u.MathLibrary.vector_distance(top,bridge.sample_deck(alpha))<.2
        pipe=[c for c in vis if "SM_IndustrialBridge_PipeSpan"==G(c,"static_mesh").get_name()]
        assert (len(pipe)==1 and pipe[0].get_instance_count()==2) if name=="Pipes" else not pipe
        return sorted(c.get_instance_count() for c in vis),coll[0].get_instance_count()
    result=check()
    for _ in range(2):bridge.rebuild_bridge();assert check()==result
    ignore=[v for v in actors if v!=bridge];side=bridge.get_actor_right_vector()
    def trace(p,q):
        r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
        x=r[1] if isinstance(r,tuple) else r
        hit=x.to_tuple()[5] if x and x.to_tuple()[0] else None
        assert hit is not None,(name,p,q);return hit
    err=0.;ntr=0
    for t in (i/20. for i in range(1,20)):
        for dy in (-140,0,140):
            p=bridge.sample_deck(t)+side*dy;hit=trace(p+V(0,0,180),p-V(0,0,100));err=max(err,abs(hit.z-p.z));ntr+=1
    point=bridge.sample_deck(.5)+V(0,0,50);hit=trace(point,point+side*300);assert abs(u.MathLibrary.vector_distance(point,hit)-200)<.1
    assert err<.1,(name,err)
    print("HOE INDUSTRIAL BRIDGE EDITOR PASS",name,result,ntr,"floor_err_cm",err)
assert level.save_current_level()
print("HOE INDUSTRIAL BRIDGE EDITOR ALL PASS",len(sub.get_all_level_actors()))