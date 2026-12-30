"""Exercise actual physical switch during single-world SIE. No editor map changes."""
import unreal,math,time,json,traceback
from pathlib import Path
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert w,"Start SIE first"
def cls(n):return unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
vis=next(v for v in unreal.GameplayStatics.get_all_actors_of_class(w,cls("HOERailTurnoutVisual")) if v.get_actor_label().startswith("R479_Turnout_"))
net=vis.get_editor_property("route_network")
node=vis.get_editor_property("junction_node")
straight=vis.get_editor_property("straight_branch");branch=vis.get_editor_property("diverging_branch")
vehicle=next(v for v in unreal.GameplayStatics.get_all_actors_of_class(w,cls("HOERailVehiclePrototype")) if v.get_editor_property("route_network")==net)
manifest=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\turnout_preview_export\manifest.json").read_text(encoding="utf-8"))
mapping={"BladeStraight":"blade_straight","BladeBranch":"blade_branch","Crossing":"crossing","Lever":"lever","Stretcher":"stretcher"}
def state():return next(s for s in net.get_editor_property("switch_states") if s.get_editor_property("node")==node)
def motion():return vehicle.get_editor_property("motion")
def cur():return motion().get_editor_property("cursor")
def moving(s):return s.get_editor_property("switch_moving")
def selected(s):return s.get_editor_property("selected_branch")
def alpha():return vis.get_editor_property("visual_alpha")
def check_pose(a):
    for k,c in mapping.items():
        t=vis.get_editor_property(c).get_relative_transform()
        p0=unreal.Vector(*manifest[k]["start_pivot_ue_cm"]);p1=unreal.Vector(*manifest[k]["end_pivot_ue_cm"])
        expected=p0+(p1-p0)*a
        e=unreal.MathLibrary.vector_distance(t.translation,expected)
        assert e<.02,(k,a,e)
        qe=manifest[k]["delta_quat_ue_xyzw"];rot=t.rotation
        angle=2*math.acos(min(1.,abs(qe[3])))
        actual=2*math.acos(min(1.,abs(rot.w)))
        assert abs(actual-angle*a)<.0008,(k,a,actual,angle)
    print("HOE NATIVE TURNOUT POSE",a)
def probe_blocked():
    g=net.get_editor_property("graph")
    for seg in g.get_editor_property("segments"):
        sid=seg.get_editor_property("id");length=seg.get_editor_property("samples")[-1].get_editor_property("distance_cm")
        c=unreal.HOERailCursor();c.set_editor_property("segment_id",sid)
        f=sid==net.get_editor_property("graph").get_editor_property("junctions")[0].get_editor_property("stem");c.set_editor_property("forward",f);c.set_editor_property("distance_cm",0. if f else length)
        r=net.advance_cursor(c,length+100)
        print("HOE NATIVE TURNOUT BLOCK PROBE",sid,r)
        msg=str(r).lower().replace("_","")
        assert "switchblocked" in msg,(sid,r)
def begin(target):
    before=selected(state())
    assert vis.request_switch(target),"physical command refused"
    s=state();assert moving(s) and selected(s)==before
    assert s.get_editor_property("pending_branch")== (branch if target else straight)
    assert not net.set_switch(node,branch if target else straight),"direct bypass was allowed"
    assert not vis.request_switch(not target),"second throw accepted"
    probe_blocked()
phase=0;mid=False;started=time.monotonic();handle=None
assert selected(state())==straight and not moving(state())
assert state().get_editor_property("occupied_consists")==0
begin(True)
def callback(dt):
    global phase,mid,handle
    try:
        if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()!=w:raise RuntimeError("PIE ended")
        if time.monotonic()-started>100:raise RuntimeError("test timed out")
        s=state();a=alpha()
        if phase in (0,1,2):
            target=0. if phase==1 else 1.
            if moving(s) and .15<a<.85 and not mid:
                check_pose(a);mid=True
                print("HOE NATIVE TURNOUT MOVING",phase,a,selected(s),s.get_editor_property("pending_branch"))
            if not moving(s) and abs(a-target)<.0001:
                assert mid,"missing intermediate pose"
                check_pose(target)
                assert selected(s)==(straight if phase==1 else branch)
                print("HOE NATIVE TURNOUT COMMIT",phase,selected(s))
                phase+=1;mid=False
                if phase==1:begin(False)
                elif phase==2:begin(True)
                else:
                    assert vehicle.set_drive_command(.65,False)
        elif phase==3:
            c=cur();sid=str(c.get_editor_property("segment_id"));distance=c.get_editor_property("distance_cm")
            if sid==str(branch) and distance>300.:
                assert s.get_editor_property("occupied_consists")>0
                assert not vis.request_switch(False)
                print("HOE NATIVE TURNOUT OCCUPANCY BLOCK",sid,distance,s.get_editor_property("occupied_consists"))
                # Brake on the committed branch and check it does not teleport or flip tracks.
                assert vehicle.set_drive_command(0.,True);phase=4
        elif phase==4:
            m=motion()
            if m.get_editor_property("speed_cm_s")<.001:
                c=cur();assert str(c.get_editor_property("segment_id"))==str(branch)
                assert s.get_editor_property("occupied_consists")>0 and not vis.request_switch(False)
                print("HOE NATIVE TURNOUT LIVE PASS",c,s,a,m.get_editor_property("speed_cm_s"))
                unreal.unregister_slate_post_tick_callback(handle);handle=None
    except Exception as e:
        print("HOE NATIVE TURNOUT LIVE FAIL",str(e),traceback.format_exc())
        try:vehicle.set_drive_command(0.,True)
        except Exception:pass
        if handle is not None:unreal.unregister_slate_post_tick_callback(handle);handle=None
handle=unreal.register_slate_post_tick_callback(callback)
print("HOE NATIVE TURNOUT LIVE START")
