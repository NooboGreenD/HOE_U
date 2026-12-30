"""Unreal native editor API regression run, used if the desktop interface is unavailable.
Only explicitly named isolated test maps, no production map or global preferences.
The -unattended launch is documented UE behaviour; it does not display Nvidia's link dialog.
"""
import unreal,time,traceback,re
from pathlib import Path
BASE=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
LOG=Path(r"E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_15_Unattended_20261229.log")
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
assert ue.get_editor_world() and "Forgebox_RailConnectionTest" in ue.get_editor_world().get_path_name()
phase=0;started=time.monotonic();handle=None;live_env=None;sie_wait=None;success=False
def run(name):
    p=BASE/name;env={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8"),str(p),"exec"),env,env)
    return env
def actor(label):return next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
def attach(label,table):
    net=actor("Forgebox_Integrated_Network");anchor=actor(label)
    r=unreal.HOEForgeboxRailAuthoring.attach_new_rail_assembly(net,anchor,table)
    value=r[0] if isinstance(r,tuple) else r
    assert value==net,r
    print("HOE INTEGRATED API ATTACHED",label,table,len(sub.get_all_level_actors()))
def finish():
    global phase
    if level.is_in_play_in_editor():phase=3;level.editor_request_end_play()
    else:phase=4
def callback(dt):
    global phase,handle,live_env,sie_wait,success
    try:
        if phase==0:
            s=LOG.read_text(encoding="utf-8",errors="replace") if LOG.exists() else ""
            completed=re.findall(r"Test Completed\. Result=\{([^}]+)\}[^\n]*Path=\{(HOE\.Forgebox[^}]+)\}",s)
            if completed and any(result!="Success" for result,_ in completed):raise RuntimeError("native regression failed: "+repr(completed))
            if len({name for result,name in completed if result=="Success"})==9:
                phase=-1  # Guard reentrant Slate callbacks during NewLevel/save.
                print("HOE UNATTENDED NATIVE NINE PASS",completed)
                run("prepare_forgebox_integrated_sandbox.py")
                attach("Forgebox_Integrated_TurnoutAnchor",False)
                run("prepare_forgebox_integrated_table.py")
                attach("Forgebox_Integrated_TableAnchor",True)
                run("validate_forgebox_integrated_editor.py")
                # This uses LevelEditorSubsystem's own SIE API, not desktop input.
                level.editor_play_simulate();phase=1
            elif time.monotonic()-started>100:raise RuntimeError("native regression did not report all nine within 100 seconds")
        elif phase==1:
            w=ue.get_game_world()
            if w and "Forgebox_IntegratedRailTest" in w.get_path_name():
                if sie_wait is None:sie_wait=time.monotonic()
                elif time.monotonic()-sie_wait>2:
                    live_env=run("validate_forgebox_integrated_live.py");phase=2
            elif time.monotonic()-started>130:raise RuntimeError("SIE startup timeout")
        elif phase==2:
            if live_env.get("RESULT") is not None:
                success=live_env["RESULT"]=="PASS";finish()
        elif phase==3:
            if not level.is_in_play_in_editor():phase=4
        if phase==4:
            print("HOE UNATTENDED V15 SESSION", "PASS" if success else "FAIL", "API not native UI clicks")
            unreal.unregister_slate_post_tick_callback(handle);handle=None
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE UNATTENDED V15 FAIL",str(e),traceback.format_exc());success=False;finish()
handle=unreal.register_slate_post_tick_callback(callback)
unreal.SystemLibrary.execute_console_command(ue.get_editor_world(),"Automation RunTests HOE.Forgebox")
print("HOE UNATTENDED V15 START")
