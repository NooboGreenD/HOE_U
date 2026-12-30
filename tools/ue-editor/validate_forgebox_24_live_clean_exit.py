"""Independent 0.24 actual SIE regression on saved visual kit, no editor transaction."""
import unreal as u,time,traceback
from pathlib import Path
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);w=ue.get_editor_world();assert w and "Forgebox_LocomotiveArtTest" in w.get_path_name()
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\validate_forgebox_loco_rigid_live.py")
u.EditorPythonScripting.set_keep_python_script_alive(True);phase=0;started=time.monotonic();wait=None;handle=None;busy=False;success=False
def tick(dt):
    global phase,wait,handle,busy,success
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0:phase=1;level.editor_play_simulate()
        elif phase==1:
            game=ue.get_game_world()
            if game and "Forgebox_LocomotiveArtTest" in game.get_path_name():
                if wait is None:wait=now
                elif now-wait>3.:
                    env={"__name__":"__main__","__file__":str(base)};exec(compile(base.read_text(encoding="utf-8-sig"),str(base),"exec"),env,env)
                    cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype");v=u.GameplayStatics.get_all_actors_of_class(game,cls)[0];m=v.get_editor_property("motion")
                    assert m.get_editor_property("speed_cm_s")>1. and abs(m.get_editor_property("signed_travel_cm"))>10.
                    for p in ("visual","wheel_front","wheel_rear","rod_left","rod_right"):assert v.get_editor_property(p).get_editor_property("static_mesh").get_name().startswith("SM_Loco07_PBR_")
                    assert v.set_drive_command(0.,True);print("HOE LOCO SWAP LIVE CLEAN PASS",m.get_editor_property("signed_travel_cm"));success=True;phase=2;level.editor_request_end_play()
            if now-started>150.:raise RuntimeError("SIE timeout")
        elif phase==2 and not level.is_in_play_in_editor():phase=3
        if phase==3:
            print("HOE LOCO SWAP LIVE CLEAN SESSION",success);phase=4;u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE LOCO SWAP LIVE CLEAN FAIL",str(e),traceback.format_exc());success=False
        if level.is_in_play_in_editor():phase=2;level.editor_request_end_play()
        else:phase=3
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick)
