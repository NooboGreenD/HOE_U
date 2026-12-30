"""Single-world SIE: board the actual deck, secure, indexed rotation, route rebind and drive off."""
import unreal, math, time, traceback
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert w,"Start SIE first"
def cls(n):return unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
tab=next(v for v in unreal.GameplayStatics.get_all_actors_of_class(w,cls("HOERailTurntablePrototype")) if v.get_actor_label().startswith("R479_Turntable_"))
net=tab.get_editor_property("route_network")
vehicle=next(v for v in unreal.GameplayStatics.get_all_actors_of_class(w,cls("HOERailVehiclePrototype")) if v.get_editor_property("route_network")==net)
ports=[str(n) for n in tab.get_editor_property("port_nodes")]
aps=[str(n) for n in tab.get_editor_property("approach_segments")];decks=[str(n) for n in tab.get_editor_property("deck_segments")]
g=net.get_editor_property("graph")
segs={str(s.get_editor_property("id")):s for s in g.get_editor_property("segments")}
def length(s):return segs[s].get_editor_property("samples")[-1].get_editor_property("distance_cm")
def state():return tab.get_editor_property("state")
def pose():return tab.get_editor_property("visual_pose")
def motion():return vehicle.get_editor_property("motion")
def cursor():return motion().get_editor_property("cursor")
def moving():return state().get_editor_property("moving")
def index():return state().get_editor_property("committed_index")
def dist():return cursor().get_editor_property("distance_cm")
def sid():return str(cursor().get_editor_property("segment_id"))
def speed():return motion().get_editor_property("speed_cm_s")
def held():return motion().get_editor_property("turntable_held")
def travel():return motion().get_editor_property("signed_travel_cm")
def angle():return pose().get_editor_property("angle_degrees")
def adiff(a,b):return abs((a-b+180)%360-180)
def mask(expected):
    ss={str(s.get_editor_property("node")):s.get_editor_property("blocked") for s in net.get_editor_property("gate_states")}
    assert [not ss[n] for n in ports]==expected,(ss,expected)
    for i,seg in enumerate(aps):
        c=unreal.HOERailCursor();c.set_editor_property("segment_id",seg)
        c.set_editor_property("distance_cm",length(seg));c.set_editor_property("forward",False)
        res=net.advance_cursor(c,length(seg)+40.)
        if expected[i]:
            assert "ADVANCED" in str(res).upper() and str(res[1].get_editor_property("segment_id"))==decks[i%2],(i,res)
        else:
            assert "SWITCH_BLOCKED" in str(res).upper() and abs(res[1].get_editor_property("distance_cm")-100.)<.02,(i,res)
    print("HOE NATIVE TURNTABLE GATES",expected)
def check_visual(p):
    u=p.get_editor_property("unlock_alpha");b=p.get_editor_property("barrier_alpha");a=p.get_editor_property("angle_degrees");s=p.get_editor_property("selector_index")
    assert adiff(tab.get_editor_property("deck").get_relative_transform().rotation.rotator().yaw,a)<.02
    for comp,part in zip(tab.get_editor_property("part_components"),tab.get_editor_property("part_poses")):
        fn=str(part.get_editor_property("function")).upper()
        alpha=u if "LOCK_PIN" in fn or "FLAG" in fn else b if "BARRIER" in fn else 0.
        p0=part.get_editor_property("rest_location");p1=part.get_editor_property("active_location")
        tr=comp.get_relative_transform()
        assert unreal.MathLibrary.vector_distance(tr.translation,p0+(p1-p0)*alpha)<.03,comp.get_name()
        factor=part.get_editor_property("rotation_factor")
        deg=(a*factor if any(k in fn for k in ("ROLLER","DRIVE","INDICATOR")) else s*factor if "SELECTOR" in fn else u*factor if "FLAG" in fn else 0.)
        axis=part.get_editor_property("axis");d=math.sqrt(axis.x**2+axis.y**2+axis.z**2)
        q=tr.rotation;rad=math.radians(deg)/2
        dot=abs((axis.x*q.x+axis.y*q.y+axis.z*q.z)/d*math.sin(rad)+q.w*math.cos(rad))
        assert abs(1.-dot)<.0003,(comp.get_name(),fn,deg,dot)
def start_rotation(target,onboard):
    global target_index,start_index,start_angle,base_pos,base_yaw,base_travel,had_vehicle,mid,secured,locking
    target_index=target;start_index=index();start_angle=angle()
    had_vehicle=onboard;mid=secured=locking=False
    base_pos=vehicle.get_actor_location();base_yaw=vehicle.get_actor_rotation().yaw;base_travel=travel()
    assert tab.request_index(target),("rotation refused",target,sid(),dist(),speed())
    assert moving() and index()==start_index
    assert not tab.request_index((target+1)%4)
    if onboard:assert held() and not vehicle.set_drive_command(.5,False)
    mask([False]*4)
def check_rotation():
    global mid,secured,locking
    p=pose();a=angle();u=p.get_editor_property("unlock_alpha");b=p.get_editor_property("barrier_alpha")
    if moving():
        assert index()==start_index and not state().get_editor_property("fault")
        if .01<b<.99 and adiff(a,start_angle)<.01 and not secured:
            check_visual(p);secured=True;print("HOE NATIVE TURNTABLE SECURING",start_index,target_index,b,u)
        if adiff(a,start_angle)>8 and adiff(a,-90*target_index)>8 and not mid:
            assert b==1. and u==1.
            check_visual(p);mid=True;print("HOE NATIVE TURNTABLE ROTATING",a)
        if adiff(a,-90*target_index)<.01 and .01<u<.99 and not locking:
            assert b==1.;check_visual(p);locking=True;print("HOE NATIVE TURNTABLE LOCKING",u)
        if had_vehicle:
            assert held() and speed()<.01 and abs(travel()-base_travel)<.001
            center=tab.get_actor_location();theta=math.radians(a-start_angle)
            dx=base_pos.x-center.x;dy=base_pos.y-center.y
            expected=unreal.Vector(center.x+math.cos(theta)*dx-math.sin(theta)*dy,center.y+math.sin(theta)*dx+math.cos(theta)*dy,base_pos.z)
            assert unreal.MathLibrary.vector_distance(vehicle.get_actor_location(),expected)<.5
            assert adiff(vehicle.get_actor_rotation().yaw,base_yaw+a-start_angle)<.12
        return False
    assert not state().get_editor_property("fault") and index()==target_index
    assert secured and mid and locking,("missing phase",secured,mid,locking)
    assert adiff(angle(),-90*target_index)<.02
    assert p.get_editor_property("unlock_alpha")==0 and p.get_editor_property("barrier_alpha")==0
    check_visual(p);mask([i%2==target_index%2 for i in range(4)])
    if had_vehicle:
        assert not held() and sid()==decks[target_index%2] and speed()<.01 and abs(travel()-base_travel)<.001
        assert unreal.MathLibrary.vector_distance(vehicle.get_actor_location(),net.sample_cursor(cursor()).translation)<.2
        assert adiff(vehicle.get_actor_rotation().yaw,base_yaw+angle()-start_angle)<.12
    print("HOE NATIVE TURNTABLE COMMIT",target_index,sid(),dist(),travel(),angle())
    return True
phase=0;handle=None;started=time.monotonic();near_refused=False;exit_refused=False
assert index()==0 and not moving() and tab.get_editor_property("binding_ready")
assert sid()==aps[2] and speed()<.01
mask([True,False,True,False])
assert vehicle.set_drive_command(.7,False)
def callback(dt):
    global phase,handle,near_refused,exit_refused
    try:
        if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()!=w:raise RuntimeError("PIE ended")
        if time.monotonic()-started>100:raise RuntimeError("turntable timeout")
        if phase==0:
            if sid()==aps[2] and dist()<430. and not near_refused:
                assert not tab.request_index(1),"turn while approaching accepted"
                near_refused=True;print("HOE NATIVE TURNTABLE APPROACH BLOCK",dist(),speed())
            if sid()==decks[0] and dist()>200.:
                assert near_refused and vehicle.set_drive_command(0.,True);phase=1
        elif phase==1:
            if speed()<.01:
                assert sid()==decks[0] and abs(dist()-323.)<50.,(sid(),dist())
                print("HOE NATIVE TURNTABLE BOARDED",dist(),speed(),travel())
                start_rotation(1,True);phase=2
        elif phase==2:
            if check_rotation():
                start_rotation(3,True);phase=3
        elif phase==3:
            if check_rotation():
                assert vehicle.set_drive_command(.7,False);phase=4
        elif phase==4:
            if sid()==aps[3] and 50.<dist()<250. and not exit_refused:
                assert not tab.request_index(2),"turn while exiting accepted"
                exit_refused=True;print("HOE NATIVE TURNTABLE EXIT BLOCK",dist(),speed())
            if sid()==aps[3] and dist()>700.:
                assert exit_refused and vehicle.set_drive_command(0.,True);phase=5
        elif phase==5:
            if speed()<.01:
                assert sid()==aps[3] and dist()>700.
                print("HOE NATIVE TURNTABLE EXIT",sid(),dist(),speed())
                start_rotation(2,False);phase=6
        elif phase==6:
            if check_rotation():
                start_rotation(0,False);phase=7
        elif phase==7:
            if check_rotation():
                assert sid()==aps[3] and speed()<.01 and not held()
                print("HOE NATIVE TURNTABLE LIVE PASS",sid(),dist(),speed(),index())
                unreal.unregister_slate_post_tick_callback(handle);handle=None
    except Exception as e:
        print("HOE NATIVE TURNTABLE LIVE FAIL",str(e),traceback.format_exc())
        try:vehicle.set_drive_command(0.,True)
        except Exception:pass
        if handle is not None:unreal.unregister_slate_post_tick_callback(handle);handle=None
handle=unreal.register_slate_post_tick_callback(callback)
print("HOE NATIVE TURNTABLE LIVE START")