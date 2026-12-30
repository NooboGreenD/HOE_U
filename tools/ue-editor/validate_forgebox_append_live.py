"""Actual SIE travel through retained physical turnout and appended terminal segments, forward then reverse."""
import unreal,time,traceback
G=lambda a,p:a.get_editor_property(p)
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world();assert w and "Forgebox_RailConnectionTest" in w.get_path_name()
cls=lambda n:unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
find=lambda n,l:next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w,cls(n)) if a.get_actor_label()==l)
net=find("HOERailRouteNetwork","Forgebox_Connect_Network");vis=find("HOERailTurnoutVisual","Forgebox_Connect_Turnout")
lead=find("HOERailVehiclePrototype","Forgebox_Connect_Lead");car=find("HOERailWagonPrototype","Forgebox_Connect_Ore")
assert G(lead,"route_network")==net and len(G(G(net,"graph"),"segments"))==6
j=G(G(net,"graph"),"junctions")[0]
stem=str(G(j,"stem"));straight=str(G(vis,"straight_branch"));branch=str(G(vis,"diverging_branch"))
Sext="Forgebox_Connect_StemExt";Bext="Forgebox_Connect_BranchExt"
state=lambda:G(net,"switch_states")[0]
phase=0;seen=[];handle=None;started=time.monotonic();last=None;lastcar=None;car_seen=[]
assert vis.request_switch(True)
def callback(dt):
    global phase,handle,last,lastcar
    try:
        if time.monotonic()-started>150:raise RuntimeError("timeout phase "+str(phase))
        m=G(lead,"motion");c=G(m,"cursor");sid=str(G(c,"segment_id"));d=G(c,"distance_cm");speed=G(m,"speed_cm_s")
        assert unreal.MathLibrary.vector_distance(net.sample_cursor(c).translation,lead.get_actor_location())<.2
        ws=G(car,"state");assert G(ws,"ready");pose=G(G(ws,"placement"),"world_pose")
        assert unreal.MathLibrary.vector_distance(pose.translation,car.get_actor_location())<.2
        if sid!=last:
            print("HOE APPEND LIVE SEGMENT",phase,sid,d,speed);seen.append(sid);last=sid
        if phase==0 and not G(state(),"switch_moving"):
            assert str(G(state(),"selected_branch"))==branch
            assert lead.set_drive_command(1.,False);phase=1
        elif phase==1 and sid==Bext and speed<.01 and d>2000:
            assert stem in seen and branch in seen and straight not in seen and Sext in seen
            assert G(state(),"occupied_consists")==0
            print("HOE APPEND LIVE FORWARD STOP",sid,d,speed,G(m,"signed_travel_cm"))
            assert lead.set_drive_command(-1.,False);phase=2
        elif phase==2 and sid==Sext and speed<.01 and d>2100:
            assert seen[-3:]==[branch,stem,Sext],seen
            assert G(m,"reverse") and G(state(),"occupied_consists")==0
            print("HOE APPEND LIVE PASS",seen,d,speed,G(m,"signed_travel_cm"))
            unreal.unregister_slate_post_tick_callback(handle);handle=None
    except Exception as e:
        print("HOE APPEND LIVE FAIL",str(e),traceback.format_exc())
        try:lead.set_drive_command(0.,True)
        except Exception:pass
        if handle is not None:unreal.unregister_slate_post_tick_callback(handle);handle=None
handle=unreal.register_slate_post_tick_callback(callback)
print("HOE APPEND LIVE START")
