"""Local same-process PIE server and actual connected client (listen or dedicated). No runtime edits to editor map.
Server drives, client observes received snapshots and must refuse direct non-authority commands.
"""
import unreal, math, time, traceback
W=unreal.EditorLevelLibrary.get_pie_worlds(True)
assert len(W)==2 and all("Forgebox_Net_ReplicationTest" in w.get_path_name() for w in W),W
server=next(w for w in W if unreal.GameplayStatics.get_game_mode(w));client=next(w for w in W if w!=server)
assert not unreal.GameplayStatics.get_game_mode(client)
print("HOE NET WORLDS",server.get_path_name(),client.get_path_name())
cls=lambda n:unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
def find(w,c,name):return next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w,cls(c)) if a.get_actor_label()==name),None)
def fixtures(w):
    l=find(w,"HOERailVehiclePrototype","Forgebox_Net_Lead");cars=[find(w,"HOERailWagonPrototype","Forgebox_Net_Wagon_"+str(i)) for i in range(1,6)]
    v=find(w,"HOERailTurnoutVisual","Forgebox_Net_Turnout");t=find(w,"HOERailTurntablePrototype","Forgebox_Net_Table")
    if None in [l,v,t]+cars:return None
    n=l.get_editor_property("route_network");sn=v.get_editor_property("route_network");tn=t.get_editor_property("route_network")
    if not all((n,sn,tn)):return None
    return l,cars,v,t,n,sn,tn
G=lambda a,p:a.get_editor_property(p)
def motion(f):return G(f[0],"motion")
def dist(f):return G(G(motion(f),"cursor"),"distance_cm")
def speed(f):return G(motion(f),"speed_cm_s")
def ready(f):return f and G(motion(f),"ready") and all(G(G(c,"state"),"ready") for c in f[1]) and len(G(f[5],"switch_states"))==1 and len(G(f[6],"gate_states"))==4
sstate=lambda f:G(f[5],"switch_states")[0]
tstate=lambda f:G(f[3],"state")
alpha=lambda f:G(f[2],"visual_alpha")
angle=lambda f:G(G(f[3],"visual_pose"),"angle_degrees")
def mask(f):
    by={str(G(s,"node")):not G(s,"blocked") for s in G(f[6],"gate_states")}
    return [by[str(p)] for p in G(f[3],"port_nodes")]
def adiff(a,b):return abs((a-b+180)%360-180)
def qdiff(a,b):return abs(1.-abs(a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w))
def posecheck(f):
    m=motion(f);expected=f[4].sample_cursor(G(m,"cursor")).translation
    assert unreal.MathLibrary.vector_distance(f[0].get_actor_location(),expected)<.1
    angle0=math.fmod(-G(m,"signed_travel_cm")/47.9,2*math.pi)
    q=G(f[0],"wheel_front").get_relative_transform().rotation
    assert abs(1.-abs(q.y*math.sin(angle0/2)+q.w*math.cos(angle0/2)))<.0002
    for c in f[1]:
        st=G(c,"state");placement=G(st,"placement");expected=G(placement,"world_pose").translation
        assert unreal.MathLibrary.vector_distance(c.get_actor_location(),expected)<.1
        a=math.fmod(-G(st,"signed_travel_cm")/47.9,2*math.pi);q=G(c,"wheel_front").get_relative_transform().rotation
        assert abs(1.-abs(q.y*math.sin(a/2)+q.w*math.cos(a/2)))<.0002
    return True

def compare(s,c,target):
    assert abs(dist(s)-target)<.3 and abs(dist(c)-target)<.3 and speed(s)<.01 and speed(c)<.01
    posecheck(s);posecheck(c);err=max(unreal.MathLibrary.vector_distance(a.get_actor_location(),b.get_actor_location()) for a,b in zip([s[0]]+s[1],[c[0]]+c[1]))
    assert err<.1,err
    for a,b in zip([s[0]]+s[1],[c[0]]+c[1]):
        assert qdiff(G(a,"wheel_front").get_relative_transform().rotation,G(b,"wheel_front").get_relative_transform().rotation)<.0002
    assert abs(G(motion(s),"signed_travel_cm")-G(motion(c),"signed_travel_cm"))<.01
    assert G(motion(s),"power")==G(motion(c),"power")==0.
    print("HOE NET CONSIST STOP",target,"server",dist(s),"client",dist(c),"max_position_error_cm",err,"signed",G(motion(s),"signed_travel_cm"))

def mechanisms(s,c,index,diverging):
    if any((G(sstate(f),"switch_moving") or G(tstate(f),"moving")) for f in (s,c)):return False
    if not all(G(tstate(f),"committed_index")==index for f in (s,c)):return False
    if not all(G(sstate(f),"selected_branch")==G(f[2],"diverging_branch" if diverging else "straight_branch") for f in (s,c)):return False
    assert all(abs(alpha(f)-(1. if diverging else 0.))<.001 and adiff(angle(f),-90*index)<.05 and mask(f)==[i%2==index%2 for i in range(4)] for f in (s,c))
    for k in ("blade_straight","blade_branch","crossing","lever","stretcher"):
        a=G(s[2],k).get_relative_transform();b=G(c[2],k).get_relative_transform();assert unreal.MathLibrary.vector_distance(a.translation,b.translation)<.05 and qdiff(a.rotation,b.rotation)<.0002
    print("HOE NET MECHANISM COMMIT",index,diverging,"server_angle",angle(s),"client_angle",angle(c),"mask",mask(c));return True

phase=-1;started=time.monotonic();handle=None;moving_client=False;switch_mid=False;table_mid=False;gate_closed=False;max_lag=0.;last_report=-1.;stable=0.
def tick(dt):
    global phase,handle,moving_client,switch_mid,table_mid,gate_closed,max_lag,last_report,stable
    try:
        if time.monotonic()-started>100:raise RuntimeError("network test timeout phase "+str(phase))
        if len(unreal.EditorLevelLibrary.get_pie_worlds(True))!=2:raise RuntimeError("PIE ended")
        s=fixtures(server);c=fixtures(client)
        if not ready(s) or not ready(c):return
        if phase==-1:
            assert s[0].has_authority() and not c[0].has_authority() and not c[5].has_authority() and not c[3].has_authority()
            server_pcs=unreal.GameplayStatics.get_all_actors_of_class(server,unreal.PlayerController); assert len(server_pcs) in (1,2), len(server_pcs)
            assert len(unreal.GameplayStatics.get_all_actors_of_class(client,unreal.PlayerController))==1
            assert abs(dist(s)-3500)<.1 and abs(dist(c)-3500)<.1
            assert not c[0].set_drive_command(1.,False) and not c[2].request_switch(True) and not c[3].request_index(1)
            assert not c[5].set_switch(G(c[2],"junction_node"),G(c[2],"diverging_branch"))
            assert s[2].request_switch(True) and s[3].request_index(1) and s[0].set_drive_command(1.,False)
            print("HOE NET CLIENT COMMANDS REFUSED; SERVER ACCEPTED",server.get_path_name(),client.get_path_name(),"server PCs",len(server_pcs));phase=0
        else:
            if speed(c)>5.:
                moving_client=True;posecheck(c);max_lag=max(max_lag,abs(dist(s)-dist(c)))
                if time.monotonic()-last_report>1.5:
                    print("HOE NET MOVING",phase,dist(s),dist(c),speed(c),G(motion(c),"power"));last_report=time.monotonic()
            if G(sstate(c),"switch_moving") and .05<alpha(c)<.95:switch_mid=True
            if G(tstate(c),"moving") and adiff(angle(c),0)>8 and adiff(angle(c),-90)>8:table_mid=True
            if G(tstate(c),"moving") and mask(c)==[False]*4:gate_closed=True
            target=6270. if phase==0 else 2156.3
            if abs(dist(s)-target)<.3 and abs(dist(c)-target)<.3 and speed(s)<.01 and speed(c)<.01 and mechanisms(s,c,phase+1,phase==0):
                if not stable:stable=time.monotonic()
                if time.monotonic()-stable<.3:return
                compare(s,c,target);assert moving_client and switch_mid and table_mid and gate_closed,(moving_client,switch_mid,table_mid,gate_closed)
                if phase==0:
                    assert s[0].set_drive_command(-1.,False) and s[2].request_switch(False) and s[3].request_index(2)
                    phase=1;stable=0.;moving_client=switch_mid=table_mid=gate_closed=False
                else:
                    assert G(motion(s),"reverse") and G(motion(c),"reverse")
                    print("HOE NET ACTUAL REPLICATION PASS",len(c[1]),"two PIE worlds, max snapshot lag cm",max_lag)
                    unreal.unregister_slate_post_tick_callback(handle);handle=None
            else:stable=0.
    except Exception as e:
        print("HOE NET ACTUAL REPLICATION FAIL",str(e),traceback.format_exc())
        try:s[0].set_drive_command(0.,True)
        except Exception:pass
        if handle is not None:unreal.unregister_slate_post_tick_callback(handle);handle=None
handle=unreal.register_slate_post_tick_callback(tick);print("HOE NET ACTUAL REPLICATION START")