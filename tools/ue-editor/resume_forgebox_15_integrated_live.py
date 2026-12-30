"""Resume the already verified saved integrated rail sandbox; actual SIE only.
No map mutation, no new actors, no native UI actions. Reentrancy guarded.
"""
import unreal,time,traceback
from pathlib import Path
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_IntegratedRailTest" in w.get_path_name()
actors=sub.get_all_level_actors()
assert len(actors)==30 and len([a for a in actors if a.get_class().get_name()=="HOERailRouteNetwork"])==1
net=next(a for a in actors if a.get_actor_label()=="Forgebox_Integrated_Network");lead=next(a for a in actors if a.get_actor_label()=="Forgebox_Integrated_Lead")
table=next(a for a in actors if a.get_actor_label()=="Forgebox_Integrated_Table")
assert len(net.get_editor_property("graph").get_editor_property("segments"))==10 and lead.get_editor_property("route_network")==table.get_editor_property("route_network")==net
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
phase=1;handle=None;started=time.monotonic();ready=None;live_env=None;success=False;busy=False
level.editor_play_simulate()
def callback(dt):
    global phase,handle,ready,live_env,success,busy
    if busy:return
    busy=True
    try:
        if phase==1:
            game=ue.get_game_world()
            if game and "Forgebox_IntegratedRailTest" in game.get_path_name():
                if ready is None:ready=time.monotonic()
                elif time.monotonic()-ready>2:
                    phase=2
                    p=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\validate_forgebox_integrated_live.py")
                    live_env={"__name__":"__main__","__file__":str(p)}
                    exec(compile(p.read_text(encoding="utf-8"),str(p),"exec"),live_env,live_env)
            elif time.monotonic()-started>60:raise RuntimeError("SIE startup timeout")
        elif phase==2:
            if live_env and live_env.get("RESULT") is not None:
                success=live_env["RESULT"]=="PASS";phase=3;level.editor_request_end_play()
            elif time.monotonic()-started>200:raise RuntimeError("live validator timeout")
        elif phase==3 and not level.is_in_play_in_editor():
            assert ue.get_editor_world()==w and len(sub.get_all_level_actors())==30
            print("HOE INTEGRATED UNATTENDED SIE SESSION", "PASS" if success else "FAIL", "saved editor actors",len(actors))
            phase=4;unreal.unregister_slate_post_tick_callback(handle);handle=None
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE INTEGRATED UNATTENDED SIE FAIL",str(e),traceback.format_exc());success=False
        phase=3
        if level.is_in_play_in_editor():level.editor_request_end_play()
    finally:busy=False
handle=unreal.register_slate_post_tick_callback(callback)
print("HOE INTEGRATED UNATTENDED SIE START")
