"""Actual end-to-end single locomotive, attached turnout and indexed turntable on one graph."""
import unreal,math,time,traceback
G=lambda a,p:a.get_editor_property(p)
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world();assert w and "Forgebox_IntegratedRailTest" in w.get_path_name()
cls=lambda n:unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
find=lambda n,l:next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w,cls(n)) if a.get_actor_label()==l)
tab=find("HOERailTurntablePrototype","Forgebox_Integrated_Table");vis=find("HOERailTurnoutVisual","Forgebox_Integrated_Turnout");v=find("HOERailVehiclePrototype","Forgebox_Integrated_Lead")
net=G(tab,"route_network");assert net==G(vis,"route_network")==G(v,"route_network")
ports=list(map(str,G(tab,"port_nodes")));aps=list(map(str,G(tab,"approach_segments")));decks=list(map(str,G(tab,"deck_segments")))
j=G(G(net,"graph"),"junctions")[0];stem=str(G(j,"stem"));straight=str(G(vis,"straight_branch"));branch=str(G(vis,"diverging_branch"))
m=lambda:G(v,"motion");c=lambda:G(m(),"cursor");sid=lambda:str(G(c(),"segment_id"));d=lambda:G(c(),"distance_cm");speed=lambda:G(m(),"speed_cm_s");held=lambda:G(m(),"turntable_held")
state=lambda:G(tab,"state");index=lambda:G(state(),"committed_index");angle=lambda:G(G(tab,"visual_pose"),"angle_degrees")
def mask():return [not {str(G(s,"node")):G(s,"blocked") for s in G(net,"gate_states")}[p] for p in ports]
adiff=lambda a,b:abs((a-b+180)%360-180)
RESULT=None;phase=0;last="";seen=[];start=time.monotonic();handle=None;occupied=near=False;mid=False;exit_block=False
assert G(tab,"binding_ready") and index()==0 and mask()==[True,False,True,False] and G(m(),"ready") and sid()=="Forgebox_Integrated_Base"
assert v.set_drive_command(1.,False)
def tick(dt):
    global RESULT,phase,last,handle,occupied,near,mid,base_pos,base_yaw,base_travel,exit_block
    try:
        if time.monotonic()-start>160:raise RuntimeError("integrated test timeout phase "+str(phase))
        if not held():assert unreal.MathLibrary.vector_distance(v.get_actor_location(),net.sample_cursor(c()).translation)<.2
        if sid()!=last:
            print("HOE INTEGRATED SEGMENT",phase,sid(),d(),speed());seen.append(sid());last=sid()
        if phase==0:
            s=G(net,"switch_states")[0]
            if G(s,"occupied_consists")>0 and not occupied:
                assert not vis.request_switch(True);occupied=True
            if sid()==aps[2]:
                assert v.set_drive_command(.7,False);phase=1
        elif phase==1:
            if sid()==aps[2] and d()<430 and not near:
                assert not tab.request_index(1);near=True
            if sid()==decks[0] and d()>200:
                assert occupied and near and seen[:5]==["Forgebox_Integrated_Base",stem,straight,aps[2],decks[0]] and branch not in seen
                assert v.set_drive_command(0.,True);phase=2
        elif phase==2 and speed()<.01:
            assert sid()==decks[0] and abs(d()-323.)<50.,(sid(),d())
            base_pos=v.get_actor_location();base_yaw=v.get_actor_rotation().yaw;base_travel=G(m(),"signed_travel_cm")
            print("HOE INTEGRATED BOARD",d(),base_travel)
            assert tab.request_index(1) and held() and mask()==[False]*4 and not v.set_drive_command(.5,False);phase=3
        elif phase==3:
            if G(state(),"moving"):
                assert held() and speed()<.01 and abs(G(m(),"signed_travel_cm")-base_travel)<.001 and mask()==[False]*4
                a=angle();center=tab.get_actor_location();theta=math.radians(a);dx=base_pos.x-center.x;dy=base_pos.y-center.y
                expect=unreal.Vector(center.x+math.cos(theta)*dx-math.sin(theta)*dy,center.y+math.sin(theta)*dx+math.cos(theta)*dy,base_pos.z)
                assert unreal.MathLibrary.vector_distance(expect,v.get_actor_location())<.5 and adiff(v.get_actor_rotation().yaw,base_yaw+a)<.15
                if adiff(a,0)>8 and adiff(a,-90)>8:mid=True
            else:
                assert mid and index()==1 and abs(angle()+90)<.05 and not held() and sid()==decks[1] and mask()==[False,True,False,True]
                print("HOE INTEGRATED ROTATED",index(),angle(),sid(),d(),G(m(),"signed_travel_cm"))
                assert v.set_drive_command(.7,False);phase=4
        elif phase==4:
            if sid()==aps[1] and 50.<d()<250. and not exit_block:
                assert not tab.request_index(2);exit_block=True
            if sid()==aps[1] and d()>700.:
                assert exit_block and v.set_drive_command(0.,True);phase=5
        elif phase==5 and speed()<.01:
            assert sid()==aps[1] and d()>700 and index()==1 and mask()==[False,True,False,True]
            RESULT="PASS";print("HOE INTEGRATED LIVE PASS",seen,d(),speed(),index(),G(m(),"signed_travel_cm"))
            unreal.unregister_slate_post_tick_callback(handle);handle=None
    except Exception as e:
        RESULT="FAIL";print("HOE INTEGRATED LIVE FAIL",str(e),traceback.format_exc())
        try:v.set_drive_command(0.,True)
        except Exception:pass
        if handle is not None:unreal.unregister_slate_post_tick_callback(handle);handle=None
handle=unreal.register_slate_post_tick_callback(tick);print("HOE INTEGRATED LIVE START")
