"""Warm reload six actor components and show actual PBR locomotive views, no map save."""
import unreal as u,time,traceback
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_editor_world();assert w and "Forgebox_LocomotiveArtTest" in w.get_path_name()
sub=u.get_editor_subsystem(u.EditorActorSubsystem);v=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_LocoArt_Lead");pos=v.get_actor_location();base="/Game/HOE/Art/Transportation/Forgebox/VeinLocomotiveR479/"
for prop in ("visual","wheel_front","wheel_rear","rod_left","rod_right"):
    c=G(v,prop);m=G(c,"static_mesh");assert m.get_path_name().startswith(base+"Meshes/")
    slots=[c.get_material(i).get_path_name() for i in range(c.get_num_materials())];assert all(x.startswith(base+"Materials/") for x in slots),(prop,slots)
    print("HOE LOCO PBR RELOAD",prop,len(slots),m.get_name())
vc=G(v,"vein");assert "M_Forgebox_Vein_AnimatedPreview" in vc.get_material(0).get_path_name()
u.EditorPythonScripting.set_keep_python_script_alive(True);sub.set_selected_level_actors([])
views=[("Front3Q",pos+V(0,0,130),V(550,-610,230)),("Rear3Q",pos+V(0,0,135),V(-550,610,240)),("Wheels",pos+V(20,0,50),V(60,-300,70)),("Vein",pos+V(-10,0,150),V(130,-290,70)),("Side",pos+V(0,0,135),V(30,-760,130))]
idx=0;phase=-1;when=time.monotonic();handle=None;busy=False
def callback(dt):
    global idx,phase,when,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==-1 and now-when>20.:phase=0
        if phase==0:
            label,aim,delta=views[idx];cam=aim+delta;u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));when=now;phase=1
        elif phase==1 and now-when>1.5:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE LOCO PBR SHOT",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>2.:
            idx+=1
            if idx==len(views):
                print("HOE LOCO PBR SHOTS COMPLETE",idx);u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        print("HOE LOCO PBR SHOTS FAIL",str(e),traceback.format_exc());u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
