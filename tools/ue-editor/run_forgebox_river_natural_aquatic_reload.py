"""Read-only aquatic saved map reload and actual fixed-camera frame pairs, no save."""
import unreal as u,time,traceback,math
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RiverNaturalAquaticTest" in w.get_path_name() and not level.is_in_play_in_editor()
parts=[a for a in sub.get_all_level_actors() if isinstance(a,u.HOERiverAquaticSectionActor)];assert parts and all(a.validate_installed() for a in parts)
data=[]
for a in parts:
    c=G(a,"plants");assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    for i,p in enumerate(G(a,"instances")):
        t=c.get_instance_transform(i,True);data.append((G(p,"speed01"),t.translation,a.get_actor_label()))
assert len(data)>8
source=next(x for x in sub.get_all_level_actors() if x.get_actor_label()=="Forgebox_Natural_Transition")
wm=G(source,"water_mesh");mat=wm.get_material(0);assert all(wm.get_material(i)==mat for i in range(3))
print("HOE AQUATIC RELOAD DATA PASS",len(data),len(parts),"speed",min(x[0] for x in data),max(x[0] for x in data),"water",mat.get_name())
sub.set_selected_level_actors([]);slow=min(data,key=lambda x:x[0])[1];fast=max(data,key=lambda x:x[0])[1]
views=[("SlowPlant_A",slow+V(-95,-80,24),slow+V(0,0,18)),("SlowPlant_B",slow+V(-95,-80,24),slow+V(0,0,18)),("FastPlant_A",fast+V(-95,-80,24),fast+V(0,0,18)),("FastPlant_B",fast+V(-95,-80,24),fast+V(0,0,18))]
obstacles=[a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_Natural_ExplicitObstacle_")]
for a in obstacles:
    loc=a.get_actor_location();views.append((a.get_actor_label(),loc+V(-500,-450,320),loc+V(140,0,80)))
rocks=[a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_Natural_ContactRock_")]
assert len(rocks)>=8
rock=next((x for x in rocks if x.get_actor_label().endswith("_Shelf")),rocks[0]);rp=rock.get_actor_location()
views.append(("BankFootprint",rp+V(-150,-120,70),rp+V(0,0,20)))
views.append(("IntegratedOverview",V(-6500,-3500,3500),V(0,0,300)))
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();phase=0;idx=0;handle=None;busy=False
def cb(dt):
    global mark,phase,idx,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0 and now-mark>15.:
            name,cam,aim=views[idx];u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;mark=now
        elif phase==1 and now-mark>2.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE AQUATIC CAPTURE",views[idx][0]);phase=2;mark=now
        elif phase==2 and now-mark>3.:
            idx+=1
            if idx==len(views):
                print("HOE AQUATIC RELOAD ACTUAL SESSION PASS");u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0;mark=now-15.
    except Exception as e:print("HOE AQUATIC RELOAD FAIL",e,traceback.format_exc());u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(cb)
