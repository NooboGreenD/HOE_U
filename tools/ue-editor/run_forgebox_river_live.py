"""Run actual generated river SIE validation in a test-only GameModeBase world; stop and exit cleanly."""
import unreal as u,time,traceback,pathlib,hashlib
BASE=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RiverSplineTest" in w.get_path_name()
assert not level.is_in_play_in_editor()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''}
old={k:config.get_editor_property(k) for k in props}
root=BASE.parent.parent/'HOE'/'Saved'/'Persistence'
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes()
for k,v in props.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
def restore():
    for k,v in old.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    unchanged=hashes()==before
    print('HOE RIVER SIE PROFILE UNCHANGED',unchanged,len(before))
    return unchanged
u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=0;started=time.monotonic();ready=None;handle=None;success=False;busy=False
def callback(dt):
    global phase,ready,handle,success,busy
    if busy:return
    busy=True
    try:
        if phase==0:
            level.editor_play_simulate();phase=1
        elif phase==1:
            gw=ue.get_game_world()
            if gw and "Forgebox_RiverSplineTest" in gw.get_path_name():
                if ready is None:ready=time.monotonic()
                elif time.monotonic()-ready>2.:
                    p=BASE/"validate_forgebox_river_live.py"
                    env={"__name__":"__main__","__file__":str(p)}
                    exec(compile(p.read_text(encoding="utf-8"),str(p),"exec"),env,env)
                    success=True;phase=2;level.editor_request_end_play()
            elif time.monotonic()-started>180.:raise RuntimeError("River SIE world timeout")
        elif phase==2 and not level.is_in_play_in_editor():
            phase=3
            print("HOE RIVER SIE SESSION","PASS" if (restore() and success) else "FAIL")
            u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE RIVER SIE FAIL",e,traceback.format_exc());success=False
        if level.is_in_play_in_editor():phase=2;level.editor_request_end_play()
        else:
            phase=3;restore();u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
