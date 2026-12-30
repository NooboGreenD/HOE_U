'''Manual R479 test session only: preserve current profile settings and restore on Stop. No project configuration writes.'''
import unreal as u,time,hashlib,traceback
from pathlib import Path
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
world=ue.get_editor_world();assert world and any(n in world.get_path_name() for n in ('Forgebox_NarrowRailPlayTest','Forgebox_NarrowRailCouplingTest','Forgebox_NarrowRailDriveTest','Forgebox_NarrowPassengerWalkTest','Forgebox_NarrowMultiCollisionTest')),'Open an approved isolated R479 test map first'
assert not level.is_in_play_in_editor(),'Stop the current session first'
cls=u.load_class(None,'/Script/HOE.HoeCombatSettings');cfg=u.get_default_object(cls)
props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''}
old={k:cfg.get_editor_property(k) for k in props}
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();handle=None;started=time.monotonic();seen=False;restored=False

def restore():
    global handle,restored
    if restored:return
    restored=True
    for k,v in old.items():cfg.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    unchanged=hashes()==before
    settings_restored=all(cfg.get_editor_property(k)==v for k,v in old.items())
    if not settings_restored:u.log_error('HOE SAFE MANUAL PLAY: restoration readback failed')
    if unchanged and settings_restored:print('HOE SAFE MANUAL PLAY COMPLETE: persistence unchanged, settings restored/verified',len(before))
    elif not unchanged:u.log_warning('HOE SAFE MANUAL PLAY: persistence records changed during session; no record reverted or deleted. Settings restoration verified: '+str(settings_restored))
    if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
    u.EditorPythonScripting.set_keep_python_script_alive(False)

def tick(dt):
    global seen
    try:
        live=level.is_in_play_in_editor()
        if live:seen=True
        elif seen or time.monotonic()-started>45:restore()
    except Exception as e:
        u.log_error('HOE SAFE MANUAL PLAY: '+repr(e)+' '+traceback.format_exc())
        if level.is_in_play_in_editor():level.editor_request_end_play()
        else:restore()
try:
    for k,v in props.items():cfg.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    assert all(cfg.get_editor_property(k)==v for k,v in props.items()),'Profile safety settings did not apply'
    u.EditorPythonScripting.set_keep_python_script_alive(True);handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play()
    print('HOE SAFE MANUAL PLAY START: only this session has automatic persistence and newcomer story disabled. Stop PIE to restore settings.')
except Exception:
    restore();raise
