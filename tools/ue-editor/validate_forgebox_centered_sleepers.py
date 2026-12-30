"""Verify actual native UI-split sections, rigid sleepers, no duplicate seam, and deterministic rebuild."""
import unreal,math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=[a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_CenteredSleepers")]
master=next(a for a in actors if a.get_actor_label().endswith("_Master"))
parts=sorted([a for a in actors if "_Section_" in a.get_actor_label()],key=lambda a:a.get_editor_property("section_index"))
assert len(parts)>=3 and not master.get_editor_property("generate_geometry") and master.get_editor_property("generated_pieces")==0
def check(a):
    p=a.get_components_by_class(unreal.SplineComponent)[0];length=p.get_spline_length()
    h=a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
    assert len(h)==1
    h=h[0];count=math.ceil(length/50)
    assert h.get_instance_count()==count
    assert "SleeperFasteners" in h.get_editor_property("static_mesh").get_name()
    meshes=a.get_components_by_class(unreal.SplineMeshComponent)
    assert len(meshes)==2*math.ceil(length/400)
    assert a.get_editor_property("generated_pieces")==len(meshes)+count
    out=[]
    for i in range(count):
        result=h.get_instance_transform(i,True)
        t=result[1] if isinstance(result,tuple) else result
        expected=p.get_location_at_distance_along_spline(length*(i+.5)/count,unreal.SplineCoordinateSpace.WORLD)
        err=unreal.MathLibrary.vector_distance(t.translation,expected)
        assert err<.1,(a.get_actor_label(),i,err)
        assert unreal.MathLibrary.vector_distance(t.scale3d,unreal.Vector(1,1,1))<.001
        out.append(t.translation)
    a.rebuild_spline()
    h2=a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
    assert len(h2)==1 and h2[0].get_instance_count()==count
    for i in [0,count//2,count-1]:
        t=h2[0].get_instance_transform(i,True);t=t[1] if isinstance(t,tuple) else t
        assert unreal.MathLibrary.vector_distance(t.translation,out[i])<.1
    print("HOE CENTERED SECTION",a.get_actor_label(),length,count,len(meshes),a.get_editor_property("generated_pieces"))
    return p,length,out
prev=None
for a in parts:
    p,length,pts=check(a)
    if prev:
        pp,pl,ppts=prev
        edge=pp.get_location_at_distance_along_spline(pl,unreal.SplineCoordinateSpace.WORLD)
        start=p.get_location_at_distance_along_spline(0,unreal.SplineCoordinateSpace.WORLD)
        seam=unreal.MathLibrary.vector_distance(edge,start)
        gap=unreal.MathLibrary.vector_distance(ppts[-1],pts[0])
        assert seam<.1 and 21.8<gap<=50.1,(seam,gap)
        print("HOE CENTERED SEAM",seam,gap)
    prev=p,length,pts
assert unreal.EditorLevelLibrary.save_current_level()
print("HOE CENTERED SLEEPERS LIVE PASS",len(parts))