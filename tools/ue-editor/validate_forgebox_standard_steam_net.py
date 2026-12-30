'''Dedicated local PIE + one owned client; standard seven-car consist and actual owner RPCs.'''
import unreal as u,time,traceback,hashlib,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_StandardSteamPlayTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
assert all(G(config,k)==x for k,x in zip(old,(False,False,'')))
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
started=time.monotonic();phase=-1;mark=0;handle=None;result='FAIL'
lc=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailVehicle')
wc=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailWagon')
def fixture(w):
    ls=u.GameplayStatics.get_all_actors_of_class(w,lc);h=u.GameplayStatics.get_player_pawn(w,0)
    ws={a.get_actor_label():a for a in u.GameplayStatics.get_all_actors_of_class(w,wc)}
    return (ls[0],h,ws) if len(ls)==1 and h and len(ws)==8 else (None,None,{})
def count(v):return len(G(v,'consist_wagons'))
def speed(v):return G(G(v,'motion'),'speed_cm_s')
def d(v):return G(G(v,'motion'),'signed_travel_cm')
def point(car,prop):return u.MathLibrary.transform_location(G(car,'visual').get_world_transform(),G(car,prop))
def same(a,b):return u.MathLibrary.vector_distance(a.get_actor_location(),b.get_actor_location())<1.
def same_parts(a,b):
    ca,cb=G(a,'standard_components'),G(b,'standard_components')
    return len(ca)==len(cb)>0 and all(u.MathLibrary.vector_distance(x.get_world_location(),y.get_world_location())<1. for x,y in zip(ca,cb))
def mounted(v,h):
    cap=G(h,'capsule_component');return G(v,'driver')==h and h.get_attach_parent_actor()==v and abs(cap.get_unscaled_capsule_radius()-22)<.05 and abs(cap.get_unscaled_capsule_half_height()-60)<.05
def restored(v,h):
    cap=G(h,'capsule_component');return G(v,'driver') is None and h.get_attach_parent_actor() is None and abs(cap.get_unscaled_capsule_radius()-35)<.1 and abs(cap.get_unscaled_capsule_half_height()-90)<.1
def move(h,target):
    p=h.get_actor_location();v=V(target.x-p.x,target.y-p.y,0);dist=math.hypot(v.x,v.y)
    if dist<12:return True
    h.add_movement_input(v/dist,min(1.,dist/45.),True);return False
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE STANDARD NET PHASE',phase,now)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
    global phase,mark,handle,side,tailname,prevname
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert all(G(config,k)==x for k,x in old.items()) and hashes()==before
            print('HOE STANDARD NET SESSION',result,'profile files unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-started>210:raise RuntimeError('timeout '+str(phase))
        worlds=u.EditorLevelLibrary.get_pie_worlds(True)
        if len(worlds)!=2:return
        s=next((x for x in worlds if u.GameplayStatics.get_game_mode(x)),None)
        if not s:return
        c=next(x for x in worlds if x!=s)
        sv,sh,sw=fixture(s);cv,ch,cw=fixture(c)
        if None in (sv,sh,cv,ch) or not G(G(sv,'motion'),'ready') or not G(G(cv,'motion'),'ready'):return
        now=u.GameplayStatics.get_time_seconds(s)
        if phase==-1:
            if now<5 or not ch.is_locally_controlled():return
            assert sv.has_authority() and sh.has_authority() and not cv.has_authority() and not ch.has_authority()
            assert count(sv)==count(cv)==7 and G(sw['Standard_Parked_Gondola_Repeat'],'parked') and G(cw['Standard_Parked_Gondola_Repeat'],'parked')
            assert all(G(G(x,'state'),'ready') for x in list(sw.values())+list(cw.values()))
            tailname=G(sv,'consist_wagons')[-1].get_actor_label();prevname=G(sv,'consist_wagons')[-2].get_actor_label()
            assert not cv.request_player_uncouple(ch,cw[tailname]) and not cv.request_driver_board(ch) and not cv.set_drive_command(1.,False)
            assert sv.can_board_driver(sh) and cv.can_board_driver(ch)
            side=1. if ch.get_actor_location().y>11000 else -1.
            ch.narrow_rail_interact(cv);go(0,now)
        elif phase==0:
            if mounted(sv,sh) and mounted(cv,ch):
                print('HOE STANDARD NET CLIENT OWNED BOARD REPLICATED');ch.narrow_rail_notch(1);go(1,now)
            elif now-mark>15:raise AssertionError('board replication')
        elif phase==1:
            assert count(sv)==count(cv)==7
            if d(sv)>500 and speed(cv)>10:
                ch.narrow_rail_aux(2);ch.narrow_rail_aux(0);go(2,now)
        elif phase==2:
            if speed(sv)<.01 and speed(cv)<.01 and abs(d(sv)-d(cv))<.25 and G(sv,'driver_lantern') and G(cv,'driver_lantern') and all(same(sw[k],cw[k]) and same_parts(sw[k],cw[k]) for k in sw) and same_parts(sv,cv):
                print('HOE STANDARD NET SEVEN-CAR AND ARTICULATED WHEELS REPLICATED',d(sv),d(cv));ch.narrow_rail_interact(cv);go(3,now)
            elif now-mark>12:raise AssertionError(('stop convergence',speed(sv),speed(cv),d(sv),d(cv)))
        elif phase==3:
            if restored(sv,sh) and restored(cv,ch) and same(sh,ch) and now-mark>.5:
                print('HOE STANDARD NET DRIVER EXIT REPLICATED',sh.get_actor_location(),ch.get_actor_location());go(4,now)
            elif now-mark>1.5:raise AssertionError(('exit convergence >1.5s',sh.get_actor_location(),ch.get_actor_location()))
        elif phase==4:
            joint=(point(cw[prevname],'rear_link_pivot')+point(cw[tailname],'front_link_pivot'))*.5
            target=V(joint.x,11000+side*220.,0)
            if move(ch,target) and sv.can_player_uncouple(sh,sw[tailname]) and cv.can_player_uncouple(ch,cw[tailname]):
                ch.narrow_rail_couple(cv,cw[tailname],True);go(5,now)
        elif phase==5:
            if count(sv)==count(cv)==6 and G(sw[tailname],'parked') and G(cw[tailname],'parked') and same(sw[tailname],cw[tailname]):
                print('HOE STANDARD NET CLIENT OWNED TAIL DETACH REPLICATED');go(6,now)
            elif now-mark>5:raise AssertionError('detach replication')
        elif phase==6:
            if now-mark>.7 and sv.can_player_couple(sh,sw[tailname]) and cv.can_player_couple(ch,cw[tailname]):
                ch.narrow_rail_couple(cv,cw[tailname],False);go(7,now)
        elif phase==7:
            if count(sv)==count(cv)==7 and not G(sw[tailname],'parked') and not G(cw[tailname],'parked') and same(sw[tailname],cw[tailname]):
                print('HOE STANDARD NET CLIENT OWNED REATTACH REPLICATED');finish(True)
            elif now-mark>5:raise AssertionError('reattach replication')
    except Exception as e:
        u.log_error('HOE STANDARD NET FAILURE '+repr(e)+' '+traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE STANDARD NET START')
