"""Reload the saved detailed retaining/quay test; capture warm lit views only."""
import unreal as u,time,traceback
V=u.Vector;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_editor_world();assert w and "Forgebox_RetainingQuayTest" in w.get_path_name()
sub=u.get_editor_subsystem(u.EditorActorSubsystem);assert len(sub.get_all_level_actors())==4
base="/Game/HOE/Art/Infrastructure/Forgebox/RetainingQuay";ml=u.MaterialEditingLibrary
for family in ("Wall","Wet","Moss","Steel","Stone"):
    m=u.load_asset(base+"/Materials/M_RetainingQuay_"+family)
    if m:print("HOE QUAY RELOAD MATERIAL",family,ml.get_num_material_expressions(m),m.get_editor_property("used_with_spline_meshes"))
u.EditorPythonScripting.set_keep_python_script_alive(True);sub.set_selected_level_actors([])
views=[("Wall",V(600,-1200,120),V(-900,1250,470)),("Quay",V(600,970,210),V(-900,1100,650)),("Walk",V(500,750,340),V(-550,-310,250)),("Overview",V(600,0,180),V(-1700,2200,1400))]
idx=0;phase=-1;when=time.monotonic();handle=None;busy=False
def callback(dt):
    global idx,phase,when,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==-1 and now-when>15.:phase=0
        if phase==0:
            label,aim,delta=views[idx];cam=aim+delta;u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));when=now;phase=1
        elif phase==1 and now-when>1.5:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE QUAY SHOT REQUEST",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>2.:
            idx+=1
            if idx==len(views):
                print("HOE QUAY SHOT REQUESTS COMPLETE",idx);u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        print("HOE QUAY SHOT FAIL",str(e),traceback.format_exc());u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
