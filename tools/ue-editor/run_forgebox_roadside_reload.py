"""Read-only roadside saved reload. Validates lamp emitters and finite support, profile exceptions; capture actual views."""
import unreal as u,math,time,traceback
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RoadsideQATest" in w.get_path_name() and not level.is_in_play_in_editor()
roads=[a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_Roadside_") and isinstance(a,u.HOERoadProfileActor)];assert len(roads)==4
for a in roads:
    p=G(a,"profile");lamps=G(a,"lamp_posts");lights=list(G(a,"lamp_light_components"));assert G(a,"last_build_valid") and len(lights)==lamps.get_instance_count()
    if a.get_actor_label().endswith("_Footpath"):assert not len(lights)
    else:
        assert len(lights)>2
        for i,L in enumerate(lights):
            t=lamps.get_instance_transform(i,True);assert (L.get_world_location()-u.MathLibrary.transform_location(t,G(p,"lamp_emitter_local_cm"))).length()<.02
    print("HOE ROADSIDE RELOAD PASS",a.get_actor_label(),G(a,"fence_posts").get_instance_count(),G(a,"fence_panels").get_instance_count(),len(lights))
# Capture each lamp from close beside its road, plus interrupted gap; do not save scene changes.
sub.set_selected_level_actors([]);views=[]
for a in roads:
    if a.get_actor_label().endswith("_Footpath"):continue
    comp=G(a,"lamp_posts");loc=comp.get_instance_transform(min(1,comp.get_instance_count()-1),True).translation;views.append((a.get_actor_label(),loc+V(-420,-380,220),loc+V(0,0,160)))
cobble=next(a for a in roads if a.get_actor_label().endswith("Cobble"));p=cobble.get_actor_location()+V(10200,0,-100);views.append(("Gap",p+V(-700,-850,420),p+V(700,0,0)))
sun=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_Roadside_Sun").get_component_by_class(u.DirectionalLightComponent)
sky=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_Roadside_SkyLight").get_component_by_class(u.SkyLightComponent)
old_sun=G(sun,"intensity");old_sky=G(sky,"intensity");night_idx=len(views)
for a in roads:
    if a.get_actor_label().endswith("_Footpath"):continue
    comp=G(a,"lamp_posts");loc=comp.get_instance_transform(min(1,comp.get_instance_count()-1),True).translation;views.append(("Night_"+a.get_actor_label(),loc+V(-420,-380,220),loc+V(0,0,120)))
def restore_light():
    sun.set_intensity(old_sun);sky.set_intensity(old_sky)
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();phase=0;idx=0;handle=None;busy=False
def cb(dt):
    global mark,phase,idx,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0 and now-mark>15.:
            if idx==night_idx:sun.set_intensity(0.);sky.set_intensity(.025)
            name,cam,aim=views[idx];u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;mark=now
        elif phase==1 and now-mark>3.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE ROADSIDE CAPTURE",views[idx][0]);phase=2;mark=now
        elif phase==2 and now-mark>3.:
            idx+=1
            if idx==len(views):
                restore_light();print("HOE ROADSIDE RELOAD ACTUAL SESSION PASS");u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0;mark=now-15.
    except Exception as e:restore_light();print("HOE ROADSIDE RELOAD FAIL",e,traceback.format_exc());u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(cb)
