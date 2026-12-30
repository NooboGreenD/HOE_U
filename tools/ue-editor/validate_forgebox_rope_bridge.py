"""Validate actual rope bridge actor, collision and cosmetic motion; no landscape edits."""
import unreal,math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def find(label):return next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
a,b=find("Forgebox_RopeAnchor_A"),find("Forgebox_RopeAnchor_B")
api=unreal.HOEForgeboxBridgeAuthoring
def value(r):return r[0] if isinstance(r,tuple) else r
def count():return len(sub.get_all_level_actors())
n=count();assert not value(api.create_rope_bridge(a,b,5000.,160.)) and count()==n
assert not value(api.create_rope_bridge(a,a,55.,160.)) and count()==n
bridge=next((x for x in sub.get_all_level_actors() if x.get_class().get_name()=="HOERopeBridgeActor" and x.get_folder_path()==a.get_folder_path()),None)
if not bridge:
    bridge=value(api.create_rope_bridge(a,b,55.,160.));assert bridge and count()==n+1
n=count();assert not value(api.create_rope_bridge(a,b,55.,160.)) and count()==n
assert not value(api.create_rope_bridge(b,a,55.,160.)) and count()==n
def check_endpoints():
    assert unreal.MathLibrary.vector_distance(bridge.sample_deck(0.),a.get_actor_location())<.05
    assert unreal.MathLibrary.vector_distance(bridge.sample_deck(1.),b.get_actor_location())<.05
def check_components():
    h=bridge.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
    r=bridge.get_components_by_class(unreal.SplineMeshComponent)
    guards=bridge.get_components_by_class(unreal.BoxComponent)
    n=bridge.get_editor_property("plank_count");m=bridge.get_editor_property("rope_segments")
    assert len(h)==5 and len(r)==m and len(guards)==m//2 and n>0
    assert sum(c.get_instance_count()==n for c in h)==2
    assert all(c.get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION for c in r)
    return n,m,r,h,guards
check_endpoints()
with unreal.ScopedEditorTransaction("HOE Forgebox: tested bridge configuration"):
    bridge.modify();bridge.set_editor_property("sag_cm",120.);bridge.set_editor_property("deck_width_cm",180.);bridge.rebuild_bridge()
    n,m,r,h,guards=check_components()
    arc=bridge.get_editor_property("arc_length_cm")
    c=(a.get_actor_location()+b.get_actor_location())*.5-unreal.Vector(0,0,120.)
    assert unreal.MathLibrary.vector_distance(bridge.sample_deck(.5),c)<.05
    assert arc>unreal.MathLibrary.vector_distance(a.get_actor_location(),b.get_actor_location())
    for i in range(2):
        bridge.rebuild_bridge();nn,mm,r,h,guards=check_components();assert (nn,mm)==(n,m)
check_endpoints()
# Actual simple collision traces at center and either side. All other actors ignored.
ignored=[x for x in sub.get_all_level_actors() if x!=bridge]
side=bridge.get_actor_right_vector()
def trace(p):
    z=unreal.Vector(0,0,140)
    r=unreal.SystemLibrary.line_trace_single(w,p+z,p-z,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,unreal.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    assert h and h.to_tuple()[0],("no collision",p)
    return h.to_tuple()[5]
maxerr=0.
for i in range(1,20):
    for offset in (-55.,0.,55.):
        p=bridge.sample_deck(i/20.)+side*offset
        hit=trace(p);maxerr=max(maxerr,abs(hit.z-p.z))
assert maxerr<3.0,maxerr
def rope_positions():
    return [(x.get_start_position(),x.get_end_position()) for x in r]
bridge.evaluate_rope_sway(0.);p0=rope_positions()
bridge.evaluate_rope_sway(1.3);p1=rope_positions()
deltas=[unreal.MathLibrary.vector_distance(x,y) for m0,m1 in zip(p0,p1) for x,y in zip(m0,m1)]
assert max(deltas)>.5 and max(deltas)<3.1 and sum(d<.0001 for d in deltas)>=8,deltas
# Restore exactly static state and check collision unchanged.
bridge.rebuild_bridge();nn,mm,r,h,guards=check_components();assert (nn,mm)==(n,m)
p=bridge.sample_deck(.5);assert abs(trace(p).z-p.z)<3.
# Add only the two endpoint foundation blocks for this isolated prototype.
cube=unreal.load_asset("/Engine/BasicShapes/Cube");mat=unreal.load_asset("/Game/HOE/Editor/Tools/ForgeboxMeasurements/dark")
def ground(marker):return float(next(str(x).split("_")[-1] for x in marker.get_editor_property("tags") if str(x).startswith("ForgeboxGround_")))
with unreal.ScopedEditorTransaction("HOE Forgebox: rope bridge endpoint supports"):
    for marker,name,sign in ((a,"Forgebox_RopeSupport_A",-1),(b,"Forgebox_RopeSupport_B",1)):
        if any(x.get_actor_label()==name for x in sub.get_all_level_actors()):continue
        pos=marker.get_actor_location();height=pos.z-ground(marker)+10.
        center=pos+bridge.get_actor_forward_vector()*sign*70-unreal.Vector(0,0,height*.5+1.)
        s=sub.spawn_actor_from_class(unreal.StaticMeshActor,center,bridge.get_actor_rotation());s.set_actor_label(name);s.set_folder_path(marker.get_folder_path());s.set_actor_scale3d(unreal.Vector(1.6,2.4,height/100.))
        c=s.get_components_by_class(unreal.StaticMeshComponent)[0];c.set_static_mesh(cube);c.set_material(0,mat);c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
sub.set_selected_level_actors([bridge])
assert unreal.EditorLevelLibrary.save_current_level()
aim=bridge.sample_deck(.5);cam=aim+unreal.Vector(-850,-1450,900)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE ROPE EDITOR PASS",n,m,arc,maxerr,max(deltas),count(),bridge.get_actor_label())
