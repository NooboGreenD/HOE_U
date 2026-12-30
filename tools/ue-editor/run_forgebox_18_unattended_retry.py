"""Run native tests and compare read-only survey with real Landscape and existing prop, no save."""
import unreal,time,traceback,re
from pathlib import Path
BASE=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
LOG=Path(r"E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_18_Unattended_Retry_20261229.log")
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_IntegratedRailTest" in w.get_path_name()
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
started=time.monotonic();last=0.;handle=None;busy=False
def callback(dt):
    global busy,last,handle
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if now-last<.3:return
        last=now;s=LOG.read_text(encoding="utf-8",errors="replace") if LOG.exists() else ""
        done=re.findall(r"Test Completed\. Result=\{([^}]+)\}[^\n]*Path=\{(HOE\.Forgebox[^}]+)\}",s)
        if done and any(result!="Success" for result,_ in done):raise RuntimeError("native regression failed: "+repr(done))
        if len({name for result,name in done if result=="Success"})==12:
            print("HOE SURVEY NATIVE TWELVE PASS",done)
            p=BASE/"validate_forgebox_terrain_survey.py";env={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8"),str(p),"exec"),env,env)
            print("HOE SURVEY UNATTENDED SESSION PASS")
            unreal.unregister_slate_post_tick_callback(handle);handle=None;unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        elif now-started>150:raise RuntimeError("native regression did not report all twelve")
    except Exception as e:
        print("HOE SURVEY UNATTENDED FAIL",str(e),traceback.format_exc());unreal.unregister_slate_post_tick_callback(handle);handle=None;unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=unreal.register_slate_post_tick_callback(callback)
unreal.SystemLibrary.execute_console_command(w,"Automation RunTests HOE.Forgebox")
print("HOE SURVEY UNATTENDED START")