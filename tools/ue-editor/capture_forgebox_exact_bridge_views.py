"""Reload the saved art bridge and validate material parameters before lit captures. No map save."""
import unreal as u,time,traceback,json
from pathlib import Path
V=u.Vector
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_editor_world();assert w and "Forgebox_ExactBridgeTest" in w.get_path_name()
sub=u.get_editor_subsystem(u.EditorActorSubsystem);assert len(sub.get_all_level_actors())==12
base="/Game/HOE/Art/Infrastructure/Forgebox/StoneBridge6m"
ml=u.MaterialEditingLibrary
spec=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\stone_bridge\03_Final\materials.json").read_text())
for key,entry in spec.items():
    m=u.load_asset(base+"/Materials/MI_StoneBridge_"+key);assert m
    tint=ml.get_material_instance_vector_parameter_value(m,"StoneTint")
    assert max(abs(a-b) for a,b in zip((tint.r,tint.g,tint.b),entry["linear_rgb_multiplier"]))<.001,(key,tint)
for family in ("Masonry","Road"):
    for kind in ("BaseColor","NormalDX","ORM"):
        t=u.load_asset(base+"/Textures/T_StoneBridge_"+family+"_"+kind);assert t
        print("HOE STONE RELOAD TEXTURE",family,kind,t.blueprint_get_size_x(),t.blueprint_get_size_y(),t.get_editor_property("srgb"))
    m=u.load_asset(base+"/Materials/M_StoneBridge_"+family);assert m
    try:
        use=m.get_editor_property("used_with_instanced_static_meshes")
        if not use:
            m.set_editor_property("used_with_instanced_static_meshes",True)
            ml.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
        print("HOE STONE RELOAD MATERIAL",family,ml.get_num_material_expressions(m),"HISM",m.get_editor_property("used_with_instanced_static_meshes"))
    except Exception as e:print("HOE STONE RELOAD MATERIAL USAGE CHECK",family,str(e))
u.EditorPythonScripting.set_keep_python_script_alive(True);sub.set_selected_level_actors([])
views=[("Three",V(900,-2300,260),V(-1400,1750,1050)),("Deck",V(900,-2300,600),V(-1100,1000,1300)),("Two",V(600,0,250),V(-1300,1450,900)),("Overview",V(850,0,260),V(-2500,3200,4800))]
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
            print("HOE EXACT BRIDGE SHOT REQUEST",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>2.:
            idx+=1
            if idx==len(views):
                print("HOE EXACT BRIDGE SHOT REQUESTS COMPLETE",idx)
                u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        print("HOE EXACT BRIDGE SHOT FAIL",str(e),traceback.format_exc());u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)