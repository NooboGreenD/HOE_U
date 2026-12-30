"""Transfer and validate PBR visual assets in isolated editor + live SIE, not a new game build."""
import unreal as u,time,traceback
from pathlib import Path
BASE=Path(r"E:\HOE_5\HOE_U\tools\ue-editor");ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_IntegratedRailTest" in w.get_path_name()
u.EditorPythonScripting.set_keep_python_script_alive(True);phase=0;started=time.monotonic();wait=None;handle=None;busy=False;success=False
def run(name):
    p=BASE/name;env={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),env,env)
def finish():
    global phase
    if level.is_in_play_in_editor():phase=3;level.editor_request_end_play()
    else:phase=4
def tick(dt):
    global phase,wait,handle,busy,success
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0:
            phase=-1;run("import_forgebox_loco_pbr.py");run("prepare_forgebox_loco_pbr_sandbox.py");wait=time.monotonic();phase=1
        elif phase==1 and now-wait>10.:
            phase=2;wait=None;level.editor_play_simulate()
        elif phase==2:
            game=ue.get_game_world()
            if game and "Forgebox_LocomotiveArtTest" in game.get_path_name():
                if wait is None:wait=now
                elif now-wait>3.:
                    cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype");v=u.GameplayStatics.get_all_actors_of_class(game,cls)[0];m=v.get_editor_property("motion")
                    assert m.get_editor_property("ready") and m.get_editor_property("speed_cm_s")>1. and abs(m.get_editor_property("signed_travel_cm"))>10.,m
                    for prop in ("visual","wheel_front","wheel_rear","rod_left","rod_right"):
                        c=v.get_editor_property(prop);assert c.get_editor_property("static_mesh").get_name().startswith("SM_Loco07_PBR_")
                    run("validate_forgebox_loco_rigid_live.py");assert v.set_drive_command(0.,True)
                    print("HOE LOCO PBR LIVE PASS",m.get_editor_property("signed_travel_cm"),m.get_editor_property("speed_cm_s"));success=True;finish()
            elif now-started>300.:raise RuntimeError("SIE did not start")
        elif phase==3 and not level.is_in_play_in_editor():phase=4
        if phase==4:
            if success:assert "Forgebox_LocomotiveArtTest" in ue.get_editor_world().get_path_name()
            print("HOE LOCO PBR SESSION","PASS" if success else "FAIL")
            phase=5;u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE LOCO PBR FAIL",str(e),traceback.format_exc());success=False;finish()
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick);print("HOE LOCO PBR START")
