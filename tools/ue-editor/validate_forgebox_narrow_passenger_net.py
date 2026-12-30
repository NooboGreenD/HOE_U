'''Dedicated local PIE with two owned clients sharing the two R479 passenger seats.'''
import unreal as u,time,math,hashlib,traceback
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_NarrowPassengerWalkTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-1;mark=0.;start=time.monotonic();handle=None;result='FAIL';way=[];seat_local=[]
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
def fixture(w):
    ls=u.GameplayStatics.get_all_actors_of_class(w,cl('HOERailVehiclePrototype'));ws=u.GameplayStatics.get_all_actors_of_class(w,cl('HOERailWagonPrototype'))
    return (ls[0],ws[0]) if len(ls)==1 and len(ws)==1 else (None,None)
def local(w,h):return u.MathLibrary.inverse_transform_location(G(w,'visual').get_world_transform(),h.get_actor_location())
def pt(w,x,y):return u.MathLibrary.transform_location(G(w,'visual').get_world_transform(),V(x,y,0))
def move(h,t):
    a=h.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
    if dist<3:return True
    h.add_movement_input(d/dist,min(1.,dist/35.),True);return False
def follow(h):
    if way and move(h,way[0]):way.pop(0)
    return not way
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE PASSENGER NET PHASE',phase)
def seats(w):return list(G(w,'passenger_seats'))
def complete(w,i,h):return seats(w)[i]==h and h.get_attach_parent_actor()==w and abs(G(h,'capsule_component').get_unscaled_capsule_half_height()-60)<.1
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
    global phase,mark,way,initial,seat_local,max_drift
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before;print('HOE PASSENGER NET',result,'profile unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>210:raise RuntimeError('timeout '+str(phase))
        worlds=u.EditorLevelLibrary.get_pie_worlds(True)
        if len(worlds)!=3:return
        s=next((x for x in worlds if u.GameplayStatics.get_game_mode(x)),None)
        if not s:return
        clients=sorted([x for x in worlds if x!=s],key=lambda x:x.get_path_name());sv,sw=fixture(s);cv0,cw0=fixture(clients[0]);cv1,cw1=fixture(clients[1]);h0=u.GameplayStatics.get_player_pawn(clients[0],0);h1=u.GameplayStatics.get_player_pawn(clients[1],0)
        if None in (sv,sw,cv0,cw0,cv1,cw1,h0,h1) or not h0.is_locally_controlled() or not h1.is_locally_controlled() or not G(G(sv,'motion'),'ready'):return
        Splayers=u.GameplayStatics.get_all_actors_of_class(s,u.load_class(None,'/Script/HOE.HoeCharacter'))
        if len(Splayers)!=2:return
        def pid(h):
            ps=G(h,'player_state')
            if not ps:return -1
            try:return ps.get_player_id()
            except AttributeError:
                try:return ps.player_id
                except AttributeError:return G(ps,'PlayerId')
        def server(h):
            matches=[x for x in Splayers if pid(x)==pid(h) and pid(h)>=0]
            return matches[0] if len(matches)==1 else None
        sh0=server(h0);sh1=server(h1);now=u.GameplayStatics.get_time_seconds(s)
        if not sh0 or not sh1 or sh0==sh1:return
        if phase>=0 and now-mark>25:
            vals=[(x.get_name(),pid(x),local(w,x),x.get_attach_parent_actor().get_name() if x.get_attach_parent_actor() else None,G(x,'capsule_component').get_unscaled_capsule_half_height()) for w,x in ((sw,sh0),(sw,sh1),(cw0,h0),(cw1,h1))]
            print('HOE PASSENGER NET DIAG',vals,[[a.get_name() if a else None for a in seats(w)] for w in (sw,cw0,cw1)])
            raise RuntimeError('phase timeout '+str(phase)+' way '+str(way))
        if phase==-1:
            if now<6:return
            print('HOE PASSENGER NET DISTINCT PLAYER IDS',pid(h0),pid(h1),sh0.get_name(),sh1.get_name());assert not cw0.request_access_action(h0,0) and not cw1.request_access_action(h1,1)
            way=[V(h0.get_actor_location().x,-210,0),pt(cw0,0,210)];go(0,now)
        elif phase==0:
            if follow(h0):h0.narrow_rail_passenger(cw0,0);go(1,now)
        elif phase==1:
            if G(sw,'entry_open') and G(cw0,'entry_open') and G(cw1,'entry_open'):way=[pt(cw0,0,y) for y in (165,125,80,0)]+[pt(cw0,-29,0)];go(2,now)
        elif phase==2:
            if follow(h0):h0.narrow_rail_passenger(cw0,1);go(3,now)
        elif phase==3:
            if complete(sw,0,sh0) and complete(cw0,0,h0):
                way=[V(h1.get_actor_location().x,-210,0),pt(cw1,0,210)]+[pt(cw1,0,y) for y in (165,125,80,0)]+[pt(cw1,29,0)];go(4,now)
        elif phase==4:
            if follow(h1):h1.narrow_rail_passenger(cw1,2);go(5,now)
        elif phase==5:
            if complete(sw,1,sh1) and complete(cw1,1,h1):
                assert complete(sw,0,sh0) and complete(cw0,0,h0) and all(x is not None for x in seats(cw0)+seats(cw1))
                seat_local=[V(-91.2,0,193),V(91.2,0,193)]
                if any(u.MathLibrary.vector_distance(local(w,h),seat_local[i])>1. for w,h,i in ((sw,sh0,0),(sw,sh1,1),(cw0,h0,0),(cw1,h1,1))):return
                initial=G(G(sv,'motion'),'signed_travel_cm');max_drift=0.;assert sv.set_drive_command(.2,False);go(6,now)
        elif phase==6:
            assert complete(sw,0,sh0) and complete(sw,1,sh1) and complete(cw0,0,h0) and complete(cw1,1,h1)
            sd=[u.MathLibrary.vector_distance(local(sw,h),seat_local[i]) for i,h in enumerate((sh0,sh1))]
            cd=[u.MathLibrary.vector_distance(local(w,h),seat_local[i]) for i,(w,h) in enumerate(((cw0,h0),(cw1,h1)))]
            max_drift=max(max_drift,*cd);assert max(sd)<.1 and max(cd)<15.,('seat drift',sd,cd)
            if G(G(sv,'motion'),'signed_travel_cm')-initial>180 and max(cd)<1. and not G(sw,'entry_open') and not G(cw0,'entry_open') and not G(cw1,'entry_open'):
                print('HOE PASSENGER NET TWO OWNED SEATS AND AUTO GATE PASS','server',sd,'client',cd,'max sampled client cm',max_drift);h0.narrow_rail_passenger(cw0,3);h1.narrow_rail_passenger(cw1,3);go(7,now)
        elif phase==7:
            if now-mark>1.:
                assert complete(sw,0,sh0) and complete(sw,1,sh1);assert sv.set_drive_command(0.,True);go(8,now)
        elif phase==8:
            if G(G(sv,'motion'),'speed_cm_s')<.01 and now-mark>.8 and all(u.MathLibrary.vector_distance(local(w,h),seat_local[i])<1. for w,h,i in ((sw,sh0,0),(sw,sh1,1),(cw0,h0,0),(cw1,h1,1))):h0.narrow_rail_passenger(cw0,3);go(9,now)
        elif phase==9:
            if seats(sw)[0] is None and h0.get_attach_parent_actor() is None:way=[pt(cw0,0,0)];go(10,now)
        elif phase==10:
            if follow(h0) and now-mark>.8:h0.narrow_rail_passenger(cw0,0);go(11,now)
        elif phase==11:
            if G(cw0,'entry_open'):way=[pt(cw0,0,y) for y in (80,125,165,210)];go(12,now)
        elif phase==12:
            if follow(h0):way=[pt(cw0,-110,210)];go(121,now)
        elif phase==121:
            # The first restored standing pawn must clear the shared exit so
            # the other 70cm capsule cannot be forced through the same spot.
            if follow(h0):h1.narrow_rail_passenger(cw1,3);go(13,now)
        elif phase==13:
            if seats(sw)[1] is None and h1.get_attach_parent_actor() is None:way=[pt(cw1,0,y) for y in (0,80,125,165,210)];go(14,now)
        elif phase==14:
            if follow(h1):
                assert all(x is None for x in seats(sw)+seats(cw0)+seats(cw1));assert all(abs(G(h,'capsule_component').get_unscaled_capsule_half_height()-90)<.1 for h in (h0,h1,sh0,sh1));print('HOE PASSENGER NET TWO RESTORED CLIENTS PASS');finish(True)
    except Exception as e:print('HOE PASSENGER NET FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE PASSENGER NET START')