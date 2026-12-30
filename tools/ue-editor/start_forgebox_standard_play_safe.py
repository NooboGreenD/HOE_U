'''Manual standard steam test session only: preserve current profile settings and restore on Stop.'''
import unreal as u,time,hashlib,traceback,re,os
from pathlib import Path
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
world=ue.get_editor_world();assert world and any(n in world.get_path_name() for n in ('Forgebox_StandardSteamPlayTest','Forgebox_StandardAccessTest')),'Open the approved isolated standard steam test map first'
assert not level.is_in_play_in_editor(),'Stop the current session first'
assert os.environ.get('HOE_STANDARD_SAFE_LAUNCH')=='1','Use the protected standard PowerShell launcher; it isolates standalone PIE and restores play preferences'
cls=u.load_class(None,'/Script/HOE.HoeCombatSettings');cfg=u.get_default_object(cls)
props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''}
old={k:cfg.get_editor_property(k) for k in props}
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();handle=None;started=time.monotonic();seen=False;restored=False;spawn_verified=False
play_ini=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini')
play_pattern=rb'(?m)^LastExecutedPlayModeLocation=[^\r\n]+'
data=play_ini.read_bytes()
# Startup can normalize the last-used spawn setting on disk after loading it into memory.
# The protected outer launcher writes the four values before startup and restores them on exit.
# Reject a contradictory multiplayer setting, then independently check the live world and spawn below.
lines=data.splitlines()
print('HOE SAFE PLAY PREF ACTUAL FILE',[x for x in lines if any(k in x for k in (b'LastExecutedPlayModeLocation',b'PlayNetMode',b'RunUnderOneProcess',b'PlayNumberOfClients'))])
for line in (b'PlayNetMode=PIE_Standalone',b'RunUnderOneProcess=True',b'PlayNumberOfClients=1'):
    key=line.split(b'=')[0]+b'='
    found=[x.strip() for x in lines if x.strip().startswith(key)]
    assert not found or found==[line],'Protected standalone play preference is contradictory: '+str(found)
saved_line=re.search(play_pattern,data);play=None
play_name='last_executed_play_mode_location'
try:
    play=u.get_default_object(u.load_class(None,'/Script/UnrealEd.LevelEditorPlaySettings'))
    play_old=play.get_editor_property(play_name)
    play_target=getattr(type(play_old),'PLAY_LOCATION_DEFAULT_PLAYER_START')
except Exception:
    play=None
    # The protected PowerShell launcher can set the config before editor startup.
    # Explicit outer process marker and actual player spawn check below protect this fallback.

def restore():
    global handle,restored
    if restored:return
    restored=True
    for k,v in old.items():cfg.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    if play is not None:play.set_editor_property(play_name,play_old,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    # The editor may save play-location when PIE starts. Restore only that preference, if changed.
    data=play_ini.read_bytes()
    if saved_line and re.search(play_pattern,data) and re.search(play_pattern,data).group()!=saved_line.group():
        play_ini.write_bytes(re.sub(play_pattern,lambda _:saved_line.group(),data,count=1))
    unchanged=hashes()==before
    settings_restored=all(cfg.get_editor_property(k)==v for k,v in old.items()) and (play is None or play.get_editor_property(play_name)==play_old)
    if not settings_restored:u.log_error('HOE SAFE MANUAL PLAY: restoration readback failed')
    if unchanged and settings_restored:print('HOE SAFE MANUAL PLAY COMPLETE: persistence unchanged, settings restored/verified',len(before))
    elif not unchanged:u.log_warning('HOE SAFE MANUAL PLAY: persistence records changed during session; no record reverted or deleted. Settings restoration verified: '+str(settings_restored))
    if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
    u.EditorPythonScripting.set_keep_python_script_alive(False)

def tick(dt):
    global seen,spawn_verified
    try:
        live=level.is_in_play_in_editor()
        if live:
            seen=True
            w=ue.get_game_world()
            if w and not spawn_verified and u.GameplayStatics.get_time_seconds(w)>.1:
                h=u.GameplayStatics.get_player_pawn(w,0)
                lead=u.GameplayStatics.get_actor_of_class(w,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailVehicle'))
                if h and lead:
                    assert len(u.EditorLevelLibrary.get_pie_worlds(True))==1,'Expected one offline PIE world'
                    assert h.has_authority() and h.is_locally_controlled(),'Expected one locally possessed authoritative pawn'
                    if not h.get_editor_property('character_movement').is_moving_on_ground() and lead.get_editor_property('driver')!=h and u.GameplayStatics.get_time_seconds(w)<3.:return
                    assert lead.can_board_driver(h) or lead.get_editor_property('driver')==h,'Expected saved boarding-ready local PlayerStart'
                    spawn_verified=True
                    print('HOE SAFE MANUAL PLAYERSTART/LOCAL WORLD VERIFIED')
                elif time.monotonic()-started>45:raise RuntimeError('No local boarding-ready pawn')
        elif seen or time.monotonic()-started>45:restore()
    except Exception as e:
        u.log_error('HOE SAFE MANUAL PLAY: '+repr(e)+' '+traceback.format_exc())
        if level.is_in_play_in_editor():level.editor_request_end_play()
        else:restore()
try:
    for k,v in props.items():cfg.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    assert all(cfg.get_editor_property(k)==v for k,v in props.items()),'Profile safety settings did not apply'
    if play is not None:
        play.set_editor_property(play_name,play_target,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
        assert play.get_editor_property(play_name)==play_target,'Could not use saved standard PlayerStart'
    u.EditorPythonScripting.set_keep_python_script_alive(True);handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play()
    print('HOE SAFE MANUAL PLAY START: only this session has automatic persistence and newcomer story disabled. Stop PIE to restore settings.')
except Exception:
    restore();raise
