"""Single-world SIE: five real wagons on curve, forward/reverse end clearance, hidden graph aggregate occupancy."""
import unreal, math, time, traceback
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert w,"Start SIE first"
def cls(n):return unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
leads=unreal.GameplayStatics.get_all_actors_of_class(w,cls("HOERailVehiclePrototype"))
lead=next(v for v in leads if len(v.get_editor_property("consist_wagons"))==5)
topo=next(v for v in leads if len(v.get_editor_property("consist_wagons"))==1)
wagon=lead.get_editor_property("consist_wagons")
net=lead.get_editor_property("route_network");tnet=topo.get_editor_property("route_network")
g=net.get_editor_property("graph")
length=g.get_editor_property("segments")[0].get_editor_property("samples")[-1].get_editor_property("distance_cm")
def motion(v):return v.get_editor_property("motion")
def cursor(v):return motion(v).get_editor_property("cursor")
def dist(v):return cursor(v).get_editor_property("distance_cm")
def sid(v):return str(cursor(v).get_editor_property("segment_id"))
def speed(v):return motion(v).get_editor_property("speed_cm_s")
def travel(v):return motion(v).get_editor_property("signed_travel_cm")
def pos(c):return c.get_world_transform().translation
def vecdist(a,b):return unreal.MathLibrary.vector_distance(a,b)
def check_curve():
    previous_rear=lead.get_actor_location()-lead.get_actor_forward_vector()*215.9+lead.get_actor_up_vector()*84.5
    rear_offset=215.9;maxerr=0.;gaps=[]
    for v in wagon:
        m=v.get_editor_property("state");assert m.get_editor_property("ready")
        p=m.get_editor_property("placement");center=p.get_editor_property("center")
        front=v.get_editor_property("front_link_pivot");rear=v.get_editor_property("rear_link_pivot")
        back=rear_offset+30.-front.x;rear_offset=back+rear.x
        assert abs(center.get_editor_property("distance_cm")-(dist(lead)-back))<.05,(v.get_name(),center,dist(lead),back)
        assert vecdist(v.get_actor_location(),p.get_editor_property("world_pose").translation)<.02
        for key,ck in (("wheel_front","front_axle"),("wheel_rear","rear_axle")):
            c=v.get_editor_property(key);rt=net.sample_cursor(p.get_editor_property(ck))
            expected=rt.translation+unreal.Vector(0,0,47.9)
            err=vecdist(pos(c),expected);maxerr=max(maxerr,err)
            assert err<.12,(v.get_name(),key,err)
            ang=math.fmod(-travel(lead)/47.9,2*math.pi);q=c.get_relative_transform().rotation
            dot=abs(q.y*math.sin(ang/2)+q.w*math.cos(ang/2))
            assert abs(1.-dot)<.0002,(v.get_name(),key,dot)
        assert abs(m.get_editor_property("signed_travel_cm")-travel(lead))<.001
        gap=vecdist(previous_rear,pos(v.get_editor_property("link_front")));gaps.append(gap)
        assert 18.<gap<45.,(v.get_name(),gap)
        previous_rear=pos(v.get_editor_property("link_rear"))
    print("HOE CONSIST POSE",dist(lead),speed(lead),travel(lead),"axle_max_cm",maxerr,"pin_gaps_cm",gaps)
def tstate():return tnet.get_editor_property("switch_states")[0]
node=tstate().get_editor_property("node")
assert lead.get_editor_property("consist_ready") and topo.get_editor_property("consist_ready")
assert abs(dist(lead)-3500)<.1
check_curve()
assert tnet.set_switch(node,"Forgebox_Turnout_Branch")
assert lead.set_drive_command(.5,False) and topo.set_drive_command(.4,False)
phase=0;tphase=0;handle=None;started=time.monotonic();next_sample=4500.
def callback(dt):
    global phase,tphase,handle,next_sample
    try:
        if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()!=w:raise RuntimeError("PIE ended")
        if time.monotonic()-started>120:raise RuntimeError("consist timeout")
        if phase==0:
            if dist(lead)>next_sample:
                check_curve();next_sample+=2000.
            if dist(lead)>length-250 and speed(lead)<.001:
                assert abs(dist(lead)-(length-230.))<.15,(dist(lead),length)
                check_curve();print("HOE CONSIST FORWARD END",dist(lead),speed(lead))
                assert lead.set_drive_command(-.5,False);phase=1;next_sample=9000.
        elif phase==1:
            if dist(lead)<next_sample:
                check_curve();assert motion(lead).get_editor_property("reverse")
                next_sample-=2000.
            tc=lead.get_editor_property("tail_clearance_cm")
            if dist(lead)<tc+20 and speed(lead)<.001:
                assert abs(dist(lead)-tc)<.15,(dist(lead),tc,motion(lead))
                check_curve();print("HOE CONSIST REVERSE END",dist(lead),tc,speed(lead))
                phase=2
        if tphase==0 and sid(topo)=="Forgebox_Turnout_Branch" and dist(topo)>400.:
            assert tstate().get_editor_property("occupied_consists")==1
            assert not tnet.set_switch(node,"Forgebox_Turnout_Straight")
            v=topo.get_editor_property("consist_wagons")[0]
            print("HOE CONSIST TAIL OCCUPANCY",dist(topo),v.get_editor_property("state").get_editor_property("placement").get_editor_property("center"))
            tphase=1
        elif tphase==1 and dist(topo)>1200.:
            assert tstate().get_editor_property("occupied_consists")==0
            assert tnet.set_switch(node,"Forgebox_Turnout_Straight")
            assert topo.set_drive_command(0.,True)
            print("HOE CONSIST TAIL RELEASE",dist(topo),tstate().get_editor_property("occupied_consists"))
            tphase=2
        elif tphase==2 and speed(topo)<.001:tphase=3
        if phase==2 and tphase==3:
            print("HOE CONSIST LIVE PASS",len(wagon),dist(lead),lead.get_editor_property("tail_clearance_cm"),dist(topo))
            unreal.unregister_slate_post_tick_callback(handle);handle=None
    except Exception as e:
        print("HOE CONSIST LIVE FAIL",str(e),traceback.format_exc())
        try:
            lead.set_drive_command(0.,True);topo.set_drive_command(0.,True)
        except Exception:pass
        if handle is not None:unreal.unregister_slate_post_tick_callback(handle);handle=None
handle=unreal.register_slate_post_tick_callback(callback)
print("HOE CONSIST LIVE START")