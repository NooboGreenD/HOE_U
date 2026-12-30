'''Dedicated local PIE + one actual client; RPCs originate at client-owned character.'''
import unreal as u,time,traceback,hashlib
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_NarrowRailDriveTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''}
old={}
for k,x in props.items():
    old[k]=G(config,k);config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes()
u.EditorPythonScripting.set_keep_python_script_alive(True)
started=time.monotonic();phase=-1;mark=None;handle=None;result='FAIL'
cls=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype')
def fixture(w):
    a=u.GameplayStatics.get_all_actors_of_class(w,cls);hero=u.GameplayStatics.get_player_pawn(w,0)
    return (a[0],hero) if len(a)==1 and hero else (None,None)
def motion(v):return G(v,'motion')
def d(v):return G(motion(v),'signed_travel_cm')
def speed(v):return G(motion(v),'speed_cm_s')
def notch(v):return G(v,'driver_notch')
def mounted(v,h):
    cap=G(h,'capsule_component')
    return G(v,'driver')==h and h.get_attach_parent_actor()==v and abs(cap.get_unscaled_capsule_radius()-22)<.01 and abs(cap.get_unscaled_capsule_half_height()-60)<.01
def restored(v,h):
    cap=G(h,'capsule_component')
    return G(v,'driver') is None and h.get_attach_parent_actor() is None and abs(cap.get_unscaled_capsule_radius()-35)<.01 and abs(cap.get_unscaled_capsule_half_height()-90)<.01
def finish(ok):
    global phase,result
    result='PASS' if ok else 'FAIL';phase=99
    if level.is_in_play_in_editor():level.editor_request_end_play()
def restore():
    global phase,handle
    for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    assert hashes()==before
    print('HOE DRIVER NET SESSION',result,'persistence unchanged',len(before))
    u.unregister_slate_post_tick_callback(handle);handle=None;phase=100;u.EditorPythonScripting.set_keep_python_script_alive(False)
def tick(dt):
    global phase,mark,handle,result,moving,client_error
    try:
        if phase==99:
            if not level.is_in_play_in_editor():restore()
            return
        if time.monotonic()-started>180:raise RuntimeError('driver net timeout phase '+str(phase))
        worlds=u.EditorLevelLibrary.get_pie_worlds(True)
        if len(worlds)!=2:return
        s=next((x for x in worlds if u.GameplayStatics.get_game_mode(x)),None)
        if not s:return
        c=next(x for x in worlds if x!=s)
        sv,sh=fixture(s);cv,ch=fixture(c)
        if None in (sv,sh,cv,ch) or not G(motion(sv),'ready') or not G(motion(cv),'ready'):return
        now=u.GameplayStatics.get_time_seconds(s)
        if phase==-1:
            if now<5. or not ch.is_locally_controlled():return
            print("HOE DRIVER NET ROLES",sh.get_local_role(),ch.get_local_role(),ch.is_locally_controlled())
            assert sv.has_authority() and sh.has_authority() and not cv.has_authority() and not ch.has_authority()
            assert sh.get_class().get_name()==ch.get_class().get_name()=='HoeCharacter'
            assert not cv.request_driver_board(ch) and not cv.request_driver_notch(ch,1) and not cv.set_drive_command(1.,False)
            assert sv.can_board_driver(sh) and cv.can_board_driver(ch)
            ch.narrow_rail_interact(cv)
            print('HOE DRIVER NET CLIENT RPC BOARD',s.get_path_name(),c.get_path_name());phase=0;mark=now
        elif phase==0:
            if mounted(sv,sh) and mounted(cv,ch):
                assert G(G(ch,'camera_boom'),'target_arm_length')==12.
                print('HOE DRIVER NET BOARD REPLICATED',sh.get_actor_location(),ch.get_actor_location())
                ch.narrow_rail_notch(1);phase=1;mark=now;moving=False;client_error=0.
            elif now-mark>15.:raise AssertionError(('driver attachment replication',G(sv,'driver'),G(cv,'driver'),sh.get_attach_parent_actor(),ch.get_attach_parent_actor()))
        elif phase==1:
            if speed(cv)>5:
                moving=True;assert mounted(sv,sh) and mounted(cv,ch)
                client_error=max(client_error,abs(d(sv)-d(cv)))
            if speed(sv)>100 and speed(cv)>100:
                assert notch(sv)==notch(cv)==1
                ch.narrow_rail_aux(2);ch.narrow_rail_aux(0)
                print('HOE DRIVER NET CLIENT RPC DRIVE',d(sv),d(cv),speed(sv),speed(cv));phase=2;mark=now
        elif phase==2:
            if speed(sv)<.01 and speed(cv)<.01 and notch(sv)==notch(cv)==0 and G(sv,'driver_lantern') and G(cv,'driver_lantern') and now-mark>1.:
                assert moving and abs(d(sv)-d(cv))<.25
                assert u.MathLibrary.vector_distance(sh.get_actor_location(),ch.get_actor_location())<1.
                print('HOE DRIVER NET STOP REPLICATED',d(sv),d(cv),'max transient snapshot cm',client_error)
                ch.narrow_rail_interact(cv);phase=3;mark=now
        elif phase==3:
            if restored(sv,sh) and restored(cv,ch) and u.MathLibrary.vector_distance(sh.get_actor_location(),ch.get_actor_location())<1. and now-mark>.5:
                assert G(G(ch,'camera_boom'),'target_arm_length')==220.
                print('HOE DRIVER NET EXIT REPLICATED',sh.get_actor_location(),ch.get_actor_location());finish(True)
            elif now-mark>1.5:raise AssertionError(('exit replication exceeded 1.5s',G(sv,'driver'),G(cv,'driver'),sh.get_actor_location(),ch.get_actor_location()))
    except Exception as e:
        print('HOE DRIVER NET FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE DRIVER NET START')
