"""Verify the independently native-authored consist, including undone sixth wagon, in actual SIE."""
import unreal, math, time, traceback
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert w
C=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype")
lead=next(v for v in unreal.GameplayStatics.get_all_actors_of_class(w,C) if v.get_actor_label().startswith("HOE_R479_Locomotive_"))
cars=list(lead.get_editor_property("consist_wagons"));assert len(cars)==5 and all(c.validate_rig() for c in cars)
net=lead.get_editor_property("route_network")
assert net.get_actor_label()=="Forgebox_Authoring_Network"
def motion():return lead.get_editor_property("motion")
def dist():return motion().get_editor_property("cursor").get_editor_property("distance_cm")
def speed():return motion().get_editor_property("speed_cm_s")
def state(v):return v.get_editor_property("state")
def pos(v,p):return v.get_editor_property(p).get_world_transform().translation
def check():
    assert lead.get_editor_property("consist_ready")
    offset=215.9;maxerr=0.;gaps=[]
    prev=lead.get_actor_location()-lead.get_actor_forward_vector()*215.9+lead.get_actor_up_vector()*84.5
    for v in cars:
        s=state(v);assert s.get_editor_property("ready")
        p=s.get_editor_property("placement")
        f=v.get_editor_property("front_link_pivot");r=v.get_editor_property("rear_link_pivot")
        back=offset+30.-f.x;offset=back+r.x
        c=p.get_editor_property("center")
        assert abs(c.get_editor_property("distance_cm")-(dist()-back))<.04
        for key,ck in (("wheel_front","front_axle"),("wheel_rear","rear_axle")):
            t=net.sample_cursor(p.get_editor_property(ck))
            maxerr=max(maxerr,unreal.MathLibrary.vector_distance(pos(v,key),t.translation+unreal.Vector(0,0,47.9)))
            spin=v.get_editor_property(key).get_relative_transform().rotation
            angle=math.fmod(-motion().get_editor_property("signed_travel_cm")/47.9,2*math.pi)
            assert abs(1.-abs(spin.y*math.sin(angle/2.)+spin.w*math.cos(angle/2.)))<.0002
        gaps.append(unreal.MathLibrary.vector_distance(prev,pos(v,"link_front")))
        prev=pos(v,"link_rear")
    assert maxerr<.06 and all(abs(g-30.)<.08 for g in gaps),(maxerr,gaps)
    print("HOE NATIVE AUTHORING LIVE POSE",dist(),speed(),maxerr,gaps)
assert abs(dist()-3500.)<.05
check();assert lead.set_drive_command(1.,False)
phase=0;handle=None;started=time.monotonic();last_sample=3500.
def callback(dt):
    global phase,handle,last_sample
    try:
        if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()!=w:raise RuntimeError("PIE stopped")
        if time.monotonic()-started>90:raise RuntimeError("timeout")
        if abs(dist()-last_sample)>1000.:
            check();last_sample=dist()
        if phase==0 and dist()>6250. and speed()<.01:
            assert abs(dist()-6270.)<.15
            check();assert lead.set_drive_command(-1.,False);phase=1
        elif phase==1 and speed()<.01 and dist()<2200.:
            assert abs(dist()-2156.3)<.15 and motion().get_editor_property("reverse")
            check();print("HOE NATIVE AUTHORING LIVE PASS",len(cars),dist(),lead.get_editor_property("tail_clearance_cm"))
            unreal.unregister_slate_post_tick_callback(handle);handle=None
    except Exception as e:
        print("HOE NATIVE AUTHORING LIVE FAIL",str(e),traceback.format_exc())
        try:lead.set_drive_command(0.,True)
        except Exception:pass
        if handle is not None:unreal.unregister_slate_post_tick_callback(handle);handle=None
handle=unreal.register_slate_post_tick_callback(callback)
print("HOE NATIVE AUTHORING LIVE START")
