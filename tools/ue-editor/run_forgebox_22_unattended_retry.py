"""Native unattended editor regression for Forgebox 0.22 (isolated stair map only)."""
import unreal,time,traceback,re
from pathlib import Path
BASE=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
LOG=Path(r"E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_22_Unattended_Retry_20261229.log")
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_DetailedInfrastructureTest" in w.get_path_name()
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
phase=0;started=time.monotonic();last=0.;wait_start=None;success=False;busy=False;handle=None
def run(name):
    p=BASE/name;env={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8"),str(p),"exec"),env,env)
def finish():
    global phase
    if level.is_in_play_in_editor():phase=3;level.editor_request_end_play()
    else:phase=4
def callback(dt):
    global phase,handle,last,wait_start,success,busy
    if busy:return
    busy=True
    try:
        if phase==0:
            now=time.monotonic()
            if now-last<.3:return
            last=now;s=LOG.read_text(encoding="utf-8",errors="replace") if LOG.exists() else ""
            completed=re.findall(r"Test Completed\. Result=\{([^}]+)\}[^\n]*Path=\{(HOE\.Forgebox[^}]+)\}",s)
            if completed and any(result!="Success" for result,_ in completed):raise RuntimeError("native regression failed: "+repr(completed))
            if len({name for result,name in completed if result=="Success"})==14:
                phase=-1
                print("HOE DETAIL INFRA NATIVE FOURTEEN PASS",completed)
                actors=sub.get_all_level_actors()
                if len(actors)==0:run("prepare_forgebox_detailed_infrastructure_retry.py")
                else:
                    assert len(actors)==9 and any(a.get_actor_label()=="Forgebox_Detailed_Rope" for a in actors),[(a.get_actor_label(),a.get_class().get_name()) for a in actors]
                run("validate_forgebox_detailed_infrastructure_editor.py")
                unreal.SystemLibrary.execute_console_command(ue.get_editor_world(),"HighResShot 1")
                wait_start=time.monotonic();phase=1
            elif now-started>180:raise RuntimeError("native regression did not report all fourteen")
        elif phase==1:
            if time.monotonic()-wait_start>2:
                phase=2;wait_start=None;level.editor_play_simulate()
        elif phase==2:
            game=ue.get_game_world()
            if game and "Forgebox_DetailedInfrastructureTest" in game.get_path_name():
                if wait_start is None:wait_start=time.monotonic()
                elif time.monotonic()-wait_start>2:
                    phase=-1
                    run("validate_forgebox_detailed_infrastructure_live.py");success=True;finish()
            elif time.monotonic()-started>360:raise RuntimeError("SIE startup timeout")
        elif phase==3 and not level.is_in_play_in_editor():phase=4
        if phase==4:
            if success:
                assert "Forgebox_DetailedInfrastructureTest" in ue.get_editor_world().get_path_name() and len(sub.get_all_level_actors())==9
            print("HOE DETAIL INFRA UNATTENDED SESSION","PASS" if success else "FAIL","native API, not GUI clicks")
            phase=5;unreal.unregister_slate_post_tick_callback(handle);handle=None
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE DETAIL INFRA UNATTENDED FAIL",str(e),traceback.format_exc());success=False;finish()
    finally:busy=False
handle=unreal.register_slate_post_tick_callback(callback)
unreal.SystemLibrary.execute_console_command(w,"Automation RunTests HOE.Forgebox")
print("HOE DETAIL INFRA UNATTENDED START")
