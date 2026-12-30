"""Warm the saved river test material draw, then capture actual UE editor views. No map save."""
import unreal as u,time,traceback
V=u.Vector;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_RiverSplineTest" in w.get_path_name()
sub=u.get_editor_subsystem(u.EditorActorSubsystem);sub.set_selected_level_actors([])
u.EditorPythonScripting.set_keep_python_script_alive(True)
views=[("Stream",V(1750,-1440,60),V(-1000,-1050,730)),
("Torrent",V(1750,250,230),V(-1000,-900,790)),
("Wide",V(4200,2880,25),V(-1700,-2000,1750)),
("Overview",V(3900,1100,0),V(-6300,5800,6600))]
idx=0;phase=-1;when=time.monotonic();handle=None;busy=False
def callback(dt):
    global idx,phase,when,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==-1 and now-when>15.:phase=0
        if phase==0:
            label,aim,delta=views[idx];cam=aim+delta
            u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
            when=now;phase=1
        elif phase==1 and now-when>2.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1")
            print("HOE RIVER SHOT REQUEST",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>2.:
            idx+=1
            if idx==len(views):
                print("HOE RIVER SHOT REQUESTS COMPLETE",idx)
                u.unregister_slate_post_tick_callback(handle);handle=None
                u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        print("HOE RIVER SHOT FAIL",str(e),traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
