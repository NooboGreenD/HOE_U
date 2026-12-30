"""Reload the saved timber bridge and warm actual material shaders; no map save."""
import unreal as u,time,traceback
V=u.Vector
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_editor_world();assert w and "Forgebox_TimberBridgeTest" in w.get_path_name()
sub=u.get_editor_subsystem(u.EditorActorSubsystem);assert len(sub.get_all_level_actors())==9
base="/Game/HOE/Art/Infrastructure/Forgebox/TimberBridge4m";ml=u.MaterialEditingLibrary
for family in ("Wood","Oak","End","Stone","Moss","Iron"):
    for kind in ("BaseColor","NormalDX","ORM"):
        t=u.load_asset(base+"/Textures/T_TimberBridge_"+family+"_"+kind);assert t
        print("HOE TIMBER RELOAD TEXTURE",family,kind,t.blueprint_get_size_x(),t.blueprint_get_size_y(),t.get_editor_property("srgb"))
    m=u.load_asset(base+"/Materials/M_TimberBridge_"+family);assert m
    if not m.get_editor_property("used_with_instanced_static_meshes"):
        m.set_editor_property("used_with_instanced_static_meshes",True)
        ml.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
    print("HOE TIMBER RELOAD MATERIAL",family,ml.get_num_material_expressions(m),"HISM",m.get_editor_property("used_with_instanced_static_meshes"))
u.EditorPythonScripting.set_keep_python_script_alive(True);sub.set_selected_level_actors([])
views=[("Steps",V(1500,-890,180),V(-1150,400,700)),("Flat",V(400,-1200,160),V(-870,850,560)),("StairDetail",V(1500,-1280,200),V(-620,-400,390)),("Overview",V(780,-800,150),V(-1200,1500,1750))]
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
            u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));when=now;phase=1
        elif phase==1 and now-when>1.5:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1")
            print("HOE TIMBER BRIDGE SHOT REQUEST",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>2.:
            idx+=1
            if idx==len(views):
                print("HOE TIMBER BRIDGE SHOT REQUESTS COMPLETE",idx)
                u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        print("HOE TIMBER BRIDGE SHOT FAIL",str(e),traceback.format_exc());u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)