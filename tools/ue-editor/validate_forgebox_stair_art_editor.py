"""Read back independently instanced artistic treads, landings, risers, caps and normalized rails."""
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_StairArtTest" in w.get_path_name() and not level.is_in_play_in_editor()
sub=u.get_editor_subsystem(u.EditorActorSubsystem);actors=sub.get_all_level_actors()
assert len(actors)==8,len(actors)
find=lambda label:next(a for a in actors if a.get_actor_label()==label)
for name,n,f,width,run in (("Double",20,2,250.,1100.),("Single",10,1,180.,600.)):
    stair=find("Forgebox_StairArtTest_"+name);a=find("Forgebox_StairArtTest_"+name+"_A");b=find("Forgebox_StairArtTest_"+name+"_B")
    tiles=[(0.,100.,0.,True)];x=100.
    for i in range(n):
        tiles.append((x,40.,17.*(i+1),False));x+=40.
        if (i+1)%10==0:tiles.append((x,100.,17.*(i+1),True));x+=100.
    assert x==run
    def check():
        assert G(stair,"detailed_visual_kit") and G(stair,"step_count")==n and G(stair,"flight_count")==f and G(stair,"landing_count")==f+1
        assert G(stair,"actual_riser_cm")==17. and G(stair,"actual_tread_cm")==40.
        h=stair.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
        coll=[c for c in h if c.get_collision_profile_name()=="BlockAll"];vis=[c for c in h if c.get_collision_profile_name()=="NoCollision"]
        assert len(coll)==1 and len(vis)==9,(name,len(coll),len(vis))
        assert coll[0].get_instance_count()==3*len(tiles)
        parts={G(c,"static_mesh").get_name().replace("SM_StoneStairs_",""):c for c in vis}
        counts={k:v.get_instance_count() for k,v in parts.items()}
        expected={"Step":n,"Landing":f+1,"Riser":n,"Foundation":len(tiles),"StepCurb":2*n,"LandingCurb":2*(f+1),"Post":G(stair,"post_count")-4,"Terminal":4,"StraightRail":G(stair,"rail_count")}
        assert counts==expected,(name,counts,expected)
        assert G(parts["Foundation"],"static_mesh").get_material(0).get_name()=="M_StoneStairs_Wall"
        assert u.MathLibrary.vector_distance(stair.sample_surface(0.),a.get_actor_location())<.05
        assert u.MathLibrary.vector_distance(stair.sample_surface(run),b.get_actor_location())<.05
        def top(key,index):
            c=parts[key];mesh=G(c,"static_mesh");bounds=mesh.get_bounding_box();t=c.get_instance_transform(index,True)
            return t.transform_location(V((bounds.min.x+bounds.max.x)*.5,(bounds.min.y+bounds.max.y)*.5,bounds.max.z))
        steps=0;landings=0
        for i,(start,length,z,islanding) in enumerate(tiles):
            mid=start+length*.5;p=stair.sample_surface(mid)
            assert abs(p.z-a.get_actor_location().z-z)<.02
            if islanding:
                t=top("Landing",landings);landings+=1;r=0.
            else:
                t=top("Step",steps);r=9.
                assert u.MathLibrary.vector_distance(top("Riser",steps),p-V(0,0,8))<.1
                steps+=1
            assert u.MathLibrary.vector_distance(t,p)<.1,(name,i,t,p)
            assert u.MathLibrary.vector_distance(top("Foundation",i),p-V(0,0,8+r))<.1
        return counts,coll[0].get_instance_count()
    result=check()
    for _ in range(2):stair.rebuild_stair();assert check()==result
    ignore=[v for v in actors if v!=stair];side=stair.get_actor_right_vector()
    def trace(p,q):
        r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
        x=r[1] if isinstance(r,tuple) else r
        assert x and x.to_tuple()[0],("no collision",name,p,q)
        return x.to_tuple()[5]
    err=0.
    for start,length,z,islanding in tiles:
        for dy in (-width*.35,0,width*.35):
            p=stair.sample_surface(start+length*.5)+side*dy;hit=trace(p+V(0,0,180),p-V(0,0,150));err=max(err,abs(hit.z-p.z))
    assert err<.1
    point=stair.sample_surface(50.)+V(0,0,50);hit=trace(point,point+side*(width*.5+80))
    side_distance=u.MathLibrary.vector_distance(point,hit);assert abs(side_distance-width*.5)<1
    print("HOE STAIR ART EDITOR PASS",name,result,len(tiles)*3,err,"guard_cm",side_distance)
assert level.save_current_level()
print("HOE STAIR ART EDITOR ALL PASS",len(sub.get_all_level_actors()))