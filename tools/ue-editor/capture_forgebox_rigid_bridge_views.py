"""Capture only saved rigid-bridge sandbox from lit side. No scene actors changed; no camera save."""
import unreal,time,traceback
V=unreal.Vector
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_RigidBridgeTest" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);assert len(sub.get_all_level_actors())==11
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
sub.set_selected_level_actors([])
views=[("Stone",V(900,-2500,220),V(-1600,1800,1000)),("Timber",V(1200,0,230),V(-2000,2100,1300)),("Industrial",V(750,2500,220),V(-1300,1500,900)),("Overview",V(1200,0,200),V(-2800,4200,5000))]
idx=0;phase=0;when=0.;handle=None;busy=False
def callback(dt):
    global idx,phase,when,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0:
            label,aim,delta=views[idx];cam=aim+delta
            unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim));when=now;phase=1
        elif phase==1 and now-when>.7:
            unreal.SystemLibrary.execute_console_command(w,"HighResShot 1")
            print("HOE RIGID BRIDGE SHOT REQUEST",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>2.:
            idx+=1
            if idx==len(views):
                print("HOE RIGID BRIDGE SHOT REQUESTS COMPLETE",idx)
                unreal.unregister_slate_post_tick_callback(handle);handle=None;unreal.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        print("HOE RIGID BRIDGE SHOT FAIL",str(e),traceback.format_exc());unreal.unregister_slate_post_tick_callback(handle);handle=None;unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=unreal.register_slate_post_tick_callback(callback)
