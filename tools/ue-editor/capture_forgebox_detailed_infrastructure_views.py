"""Reload the saved detailed rope and pipe test sandbox; no map save."""
import unreal as u,time,traceback
V=u.Vector
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_editor_world();assert w and "Forgebox_DetailedInfrastructureTest" in w.get_path_name()
sub=u.get_editor_subsystem(u.EditorActorSubsystem);assert len(sub.get_all_level_actors())==9
base="/Game/HOE/Art/Infrastructure/Forgebox/";ml=u.MaterialEditingLibrary
for kit,families,splinefamily in (("RopeBridge",("Wood","Oak","End","Stone","Iron","Hemp"),"Hemp"),("SteamPipe",("Copper","Seal","Steel","Bright","Brass"),"Copper")):
    for family in families:
        for kind in ("BaseColor","NormalDX","ORM"):
            t=u.load_asset(base+kit+"/Textures/T_"+kit+"_"+family+"_"+kind);assert t
            print("HOE INFRA RELOAD TEXTURE",kit,family,kind,t.blueprint_get_size_x(),t.blueprint_get_size_y(),t.get_editor_property("srgb"))
        m=u.load_asset(base+kit+"/Materials/M_"+kit+"_"+family);assert m
        changed=False
        if not m.get_editor_property("used_with_instanced_static_meshes"):
            m.set_editor_property("used_with_instanced_static_meshes",True);changed=True
        if family==splinefamily and not m.get_editor_property("used_with_spline_meshes"):
            m.set_editor_property("used_with_spline_meshes",True);changed=True
        if changed:ml.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
        print("HOE INFRA RELOAD MATERIAL",kit,family,ml.get_num_material_expressions(m),"HISM",m.get_editor_property("used_with_instanced_static_meshes"),"Spline",m.get_editor_property("used_with_spline_meshes"))
u.EditorPythonScripting.set_keep_python_script_alive(True);sub.set_selected_level_actors([])
views=[("Rope",V(900,0,320),V(-1250,1800,1000)),("RopeJoint",V(350,0,385),V(-480,450,380)),("StraightPipe",V(600,2000,180),V(-950,1100,650)),("CurvePipe",V(600,3500,180),V(-1000,1300,700))]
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
            print("HOE INFRA SHOT REQUEST",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>2.:
            idx+=1
            if idx==len(views):
                print("HOE INFRA SHOT REQUESTS COMPLETE",idx)
                u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        print("HOE INFRA SHOT FAIL",str(e),traceback.format_exc());u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)