'''Actual PIE authority motion proof on isolated new standard route, not player boarding.'''
import unreal as u,time,hashlib,traceback
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_StandardRailTest' in ue.get_editor_world().get_path_name()
assert not level.is_in_play_in_editor()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
assert all(G(config,k)==x for k,x in zip(old,(False,False,'')))
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-1;mark=0;started=time.monotonic();handle=None;result='FAIL';lead=narrow=None
def m():return G(lead,'motion')
def sp():return G(m(),'speed_cm_s')
def travel():return G(m(),'signed_travel_cm')
def seg():return str(G(G(m(),'cursor'),'segment_id'))
def go(i,now): 
    global phase,mark
    phase=i;mark=now;print('HOE STANDARD LIVE PHASE',phase,now,lead.get_actor_location() if lead else None,sp() if lead else None,seg() if lead else None,travel() if lead else None)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
    global phase,mark,lead,narrow,handle,stop_dist
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert all(G(config,k)==x for k,x in old.items()) and hashes()==before
            print('HOE STANDARD LIVE SESSION',result,'profile files unchanged',len(before))
            u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-started>220:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world or 'Forgebox_StandardRailTest' not in world.get_path_name():return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<2:return
            pawn=u.GameplayStatics.get_player_pawn(world,0)
            ls=u.GameplayStatics.get_all_actors_of_class(world,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype'))
            if not pawn or len(ls)!=2:return
            lead=next(x for x in ls if G(x,'standard_gauge_vehicle'))
            narrow=next(x for x in ls if not G(x,'standard_gauge_vehicle'))
            assert G(m(),'ready') and G(G(narrow,'motion'),'ready')
            assert G(lead,'driver') is None and not G(lead,'player_drive_enabled')
            assert lead.set_drive_command(1.,False);go(0,now)
        elif phase==0:
            assert G(G(narrow,'motion'),'speed_cm_s')<.01
            if seg()=='Standard_Curve':
                print('HOE STANDARD ROUTE CROSS SEAM',lead.get_actor_location(),sp())
                assert lead.set_drive_command(0.,True);go(1,now)
        elif phase==1:
            if sp()<.01:
                stop_dist=travel();assert stop_dist>22000 and seg()=='Standard_Curve'
                assert lead.set_drive_command(-.5,False);go(2,now)
        elif phase==2:
            if travel()<stop_dist-1500.:
                assert lead.set_drive_command(0.,True);go(3,now)
        elif phase==3 and sp()<.01:
            assert travel()<stop_dist-1500
            print('HOE STANDARD MOVEMENT PASS, forward seam, brake, reverse, stationary narrow gauge; no boarding claim')
            finish(True)
    except Exception as e:
        u.log_error('HOE STANDARD LIVE FAILURE '+repr(e)+' '+traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play()
