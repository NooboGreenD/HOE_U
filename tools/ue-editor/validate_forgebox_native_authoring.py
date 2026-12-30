"""Exercise editor-native R479 authoring API on the isolated 65 m native authoring fixture.
Test error paths without mutation, all measured parts, reverse refit, then save only if all pass."""
import unreal, math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
net=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_Authoring_Network")
api=unreal.HOEForgeboxRailAuthoring
k=unreal.HOEForgeboxWagonKind
sid=net.get_editor_property("graph").get_editor_property("segments")[0].get_editor_property("id")
def cursor(d,fwd=True):
    c=unreal.HOERailCursor()
    c.set_editor_property("segment_id",sid);c.set_editor_property("distance_cm",d);c.set_editor_property("forward",fwd)
    return c
def value(r):
    if isinstance(r,tuple):return r[0]
    return r
def ok(r):
    print("HOE AUTHORING REFIT RESULT",repr(r))
    return r[0] if isinstance(r,tuple) else (r is True or r=="")
def count():return len(sub.get_all_level_actors())
n=count()
assert not value(api.create_locomotive(net,cursor(50.))),"Bad clearance allowed"
assert count()==n
# Spawn through native menu before this script, or create via API if no native lead yet.
leads=[a for a in sub.get_all_level_actors() if a.get_class().get_name()=="HOERailVehiclePrototype" and a.get_editor_property("route_network")==net]
assert len(leads)<=1
if leads:lead=leads[0]
else:
    lead=value(api.create_locomotive(net,cursor(500.)))
    assert lead and count()==n+1
assert lead.get_editor_property("initial_test_throttle")==0
assert all(lead.get_editor_property(p).get_editor_property("static_mesh") for p in ("visual","wheel_front","wheel_rear","rod_left","rod_right","vein"))
n=count();assert not value(api.create_locomotive(net,cursor(3500.))) and count()==n
lead.modify();lead.set_editor_property("initial_cursor",cursor(500.))
assert ok(api.refit_consist(lead))
assert not value(api.append_wagon(lead,k.ORE)) and count()==n and not list(lead.get_editor_property("consist_wagons"))
lead.modify();lead.set_editor_property("initial_cursor",cursor(3500.))
assert ok(api.refit_consist(lead))
for kind in (k.ORE,k.WATER,k.TIMBER,k.FREIGHT,k.PASSENGER):
    before=count()
    car=value(api.append_wagon(lead,kind))
    assert car and car.validate_rig() and count()==before+1,kind
cars=list(lead.get_editor_property("consist_wagons"));assert len(cars)==5 and len(set(c.get_path_name() for c in cars))==5
assert cars[-1].get_editor_property("entry_bar1").get_editor_property("static_mesh") and cars[-1].get_editor_property("entry_bar2").get_editor_property("static_mesh")
def check(d,fwd):
    p=net.sample_cursor(cursor(d,fwd))
    assert unreal.MathLibrary.vector_distance(p.translation,lead.get_actor_location())<.05
    forward=lead.get_actor_forward_vector()
    assert forward.x>0.999 if fwd else forward.x<-.999
    prev=215.9
    for car in cars:
        front=car.get_editor_property("front_link_pivot");rear=car.get_editor_property("rear_link_pivot")
        behind=prev+30.-front.x;prev=behind+rear.x
        t=net.sample_cursor(cursor(d-behind if fwd else d+behind,fwd))
        assert unreal.MathLibrary.vector_distance(t.translation,car.get_actor_location())<.05
        assert unreal.MathLibrary.dot_vector_vector(car.get_actor_forward_vector(),forward)>.999
    # Expected tail = previous aft pin plus 15cm safety.
    assert abs(prev+15.-2156.3)<.03
    print("HOE NATIVE AUTHORING POSE",d,fwd,prev+15.)
check(3500.,True)
lead.modify();lead.set_editor_property("initial_cursor",cursor(2500.,False))
assert ok(api.refit_consist(lead))
check(2500.,False)
lead.modify();lead.set_editor_property("initial_cursor",cursor(3500.,True))
assert ok(api.refit_consist(lead));check(3500.,True)
n=count();lead.modify();lead.set_editor_property("initial_cursor",cursor(100.,True))
assert not ok(api.refit_consist(lead)) and count()==n
# Errors did not change previous poses; restore the valid start cursor.
lead.modify();lead.set_editor_property("initial_cursor",cursor(3500.,True))
check(3500.,True)
sub.set_selected_level_actors([lead])
assert unreal.EditorLevelLibrary.save_current_level()
aim=net.sample_cursor(cursor(2500.)).translation
cam=aim+unreal.Vector(-400,-1800,950)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE NATIVE AUTHORING PASS",len(cars),count(),lead.get_actor_label())
