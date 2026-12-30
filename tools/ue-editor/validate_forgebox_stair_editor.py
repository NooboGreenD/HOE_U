"""Verify actual tread geometry and blocking collision, independent of decorative materials."""
import unreal
V=unreal.Vector;G=lambda a,p:a.get_editor_property(p)
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_StairTest" in w.get_path_name() and not level.is_in_play_in_editor()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);actors=sub.get_all_level_actors()
assert len(actors)==8,len(actors)
find=lambda label:next(a for a in actors if a.get_actor_label()==label)
for name,n,f,width,run in (("Double",20,2,250.,1100.),("Single",10,1,180.,600.)):
    stair=find("Forgebox_StairTest_"+name);a=find("Forgebox_StairTest_"+name+"_A");b=find("Forgebox_StairTest_"+name+"_B")
    tiles=[(0.,100.,0.)]
    x=100.
    for i in range(n):
        tiles.append((x,40.,17.*(i+1)));x+=40.
        if (i+1)%10==0:tiles.append((x,100.,17.*(i+1)));x+=100.
    assert x==run
    def check():
        assert G(stair,"step_count")==n and G(stair,"flight_count")==f and G(stair,"landing_count")==f+1
        assert G(stair,"actual_riser_cm")==17. and G(stair,"actual_tread_cm")==40.
        h=stair.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
        coll=[c for c in h if c.get_collision_profile_name()=="BlockAll"];visual=[c for c in h if c.get_collision_profile_name()=="NoCollision"]
        assert len(coll)==1 and len(visual)==5,(name,len(coll),len(visual))
        assert coll[0].get_instance_count()==3*len(tiles)
        expected=sorted([len(tiles),len(tiles),2*len(tiles),G(stair,"post_count"),G(stair,"rail_count")])
        counts=sorted(c.get_instance_count() for c in visual);assert counts==expected,(name,counts,expected)
        assert unreal.MathLibrary.vector_distance(stair.sample_surface(0.),a.get_actor_location())<.05
        assert unreal.MathLibrary.vector_distance(stair.sample_surface(run),b.get_actor_location())<.05
        treads=[c for c in visual if c.get_instance_count()==len(tiles)]
        bounds=G(stair,"tread_mesh").get_bounding_box()
        for i,(start,length,z) in enumerate(tiles):
            mid=start+length*.5;p=stair.sample_surface(mid)
            assert abs(p.z-a.get_actor_location().z-z)<.02
            # both tread and body have this count: choose uppermost top
            tops=[c.get_instance_transform(i,True).transform_location(V(0,0,bounds.max.z)) for c in treads]
            assert min(unreal.MathLibrary.vector_distance(top,p) for top in tops)<.05,(name,i,tops,p)
        return counts,coll[0].get_instance_count()
    result=check()
    for _ in range(2):stair.rebuild_stair();assert check()==result
    ignore=[v for v in actors if v!=stair];side=stair.get_actor_right_vector()
    def trace(p,q):
        r=unreal.SystemLibrary.line_trace_single(w,p,q,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
        x=r[1] if isinstance(r,tuple) else r
        assert x and x.to_tuple()[0],("no collision",name,p,q)
        return x.to_tuple()[5]
    error=0.
    for start,length,z in tiles:
        for dy in (-width*.35,0,width*.35):
            p=stair.sample_surface(start+length*.5)+side*dy;hit=trace(p+V(0,0,180),p-V(0,0,150));error=max(error,abs(hit.z-p.z))
    assert error<.15,(name,error)
    p=stair.sample_surface(50.)+V(0,0,50);hit=trace(p,p+side*(width*.5+80))
    side_distance=unreal.MathLibrary.vector_distance(p,hit);assert abs(side_distance-width*.5)<1,(name,side_distance)
    print("HOE STAIR EDITOR PASS",name,result,len(tiles)*3,error,"guard_cm",side_distance)
assert level.save_current_level()
print("HOE STAIR EDITOR ALL PASS",len(sub.get_all_level_actors()))