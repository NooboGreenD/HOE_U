"""Actual SIE collision regression, explicitly GameModeBase-only isolated map."""
import unreal as u,time,traceback,hashlib
from pathlib import Path
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);ed=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_FortressWallDetailTest" in w.get_path_name()
settings=u.GameplayStatics.get_actor_of_class(w,u.WorldSettings)
assert settings.get_editor_property("default_game_mode").get_path_name()=="/Script/Engine.GameModeBase"
config=u.get_default_object(u.load_class(None,"/Script/HOE.HoeCombatSettings"))
props={"bEnableAutoPersistence":False,"bStoryForNewcomers":False,"PersistenceServerUrl":""}
old={k:config.get_editor_property(k) for k in props}
persistence=Path(r"E:\HOE_5\HOE_U\HOE\Saved\Persistence")
def hashes():return {str(p.relative_to(persistence)):hashlib.sha256(p.read_bytes()).hexdigest() for p in persistence.rglob("*.json")}
before=hashes()
for k,v in props.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();when=None;phase=0;busy=False;handle=None;success=False
def done():
    for k,v in old.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    unchanged=hashes()==before
    restored=all(config.get_editor_property(k)==v for k,v in old.items())
    print("HOE FORTRESS SIE SETTINGS","restored",restored,"persistence unchanged",unchanged,len(before))
    u.unregister_slate_post_tick_callback(handle)
    if success and unchanged and restored and globals().get("CAPTURE_AFTER_SIE",False):
        path=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\capture_forgebox_fortress_detail_views.py")
        scope={"__name__":"__main__","__file__":str(path)}
        exec(compile(path.read_text(encoding="utf-8-sig"),str(path),"exec"),scope,scope)
    else:u.EditorPythonScripting.set_keep_python_script_alive(False)
def cb(dt):
    global when,phase,busy,success
    if busy:return
    busy=True
    try:
        if phase==0:
            game=ue.get_game_world()
            if game and "Forgebox_FortressWallDetailTest" in game.get_path_name():
                if when is None:when=time.monotonic()
                elif time.monotonic()-when>2:
                    p=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\validate_forgebox_fortress_detail.py")
                    env={"__name__":"__main__","__file__":str(p),"EXPECTED_WALL_MESHES":globals().get("EXPECTED_WALL_MESHES")}
                    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),env,env)
                    if globals().get("TOWER_GATE_AFTER_SIE",False):
                        p=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\validate_forgebox_fortress_tower_gate.py")
                        env={"__name__":"__main__","__file__":str(p),"RUN_OPERATIONAL":True}
                        exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),env,env)
                    success=True;phase=1;ed.editor_request_end_play()
            elif time.monotonic()-start>120:raise RuntimeError("SIE startup timeout")
        elif phase==1 and not ed.is_in_play_in_editor():
            print("HOE FORTRESS SIE SESSION","PASS" if success else "FAIL");done();phase=2
    except Exception as e:
        print("HOE FORTRESS SIE FAIL",str(e),traceback.format_exc())
        success=False
        if ed.is_in_play_in_editor():phase=1;ed.editor_request_end_play()
        else:done();phase=2
    finally:busy=False
handle=u.register_slate_post_tick_callback(cb)
ed.editor_play_simulate()
