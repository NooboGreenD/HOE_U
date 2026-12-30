"""Warm lit shots of the actual fortress fixtures; no scene edits or saving."""
import unreal as u,time,traceback
V=u.Vector
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_FortressWallDetailTest" in w.get_path_name()
sub=u.get_editor_subsystem(u.EditorActorSubsystem)
sub.set_selected_level_actors([])
# Temporary comparison lighting only: test map has one directional sun but no
# ambient sky. Illuminate both facades equally; never save these preview actors.
fill=[]
for yaw,intensity in ((90.,2.8),(-90.,1.4)):
    a=sub.spawn_actor_from_class(u.DirectionalLight,V(0,0,3200),u.Rotator(pitch=-22,yaw=yaw));assert a
    fill.append(a);a.set_actor_label("Fortress_EvidenceFill_TEMP")
    c=a.get_components_by_class(u.DirectionalLightComponent)[0]
    c.set_editor_property("intensity",intensity);c.set_editor_property("cast_shadows",False)
sub.set_selected_level_actors([])
u.EditorPythonScripting.set_keep_python_script_alive(True)
trial_components=[c for a in sub.get_all_level_actors()
                  if a.get_actor_label() in ("Fortress_Straight_Detail","Fortress_Curve_Detail")
                  for c in a.get_components_by_class(u.StaticMeshComponent)
                  if c.get_editor_property("static_mesh") and
                     c.get_editor_property("static_mesh").get_name().endswith(("_LODTrial","_AuthoredLOD"))]
old_forced=[c.get_editor_property("forced_lod_model") for c in trial_components]
def force_lod(n):
    for c in trial_components:c.set_forced_lod_model(n)
def restore_lod():
    for c,n in zip(trial_components,old_forced):c.set_forced_lod_model(n)
    for a in fill:sub.destroy_actor(a)
    fill.clear()
views=[
    ("NearFace",V(6000,-2384,2000),V(5000,-3650,2150),0),
    ("PrototypeNearFace",V(6000,-5884,2000),V(5000,-7150,2150),0),
    ("Deck",V(7200,-2000,2420),V(5200,-2100,2520),0),
    ("FarStraight",V(6500,-2000,1500),V(3200,-9000,4500),0),
    ("CurvedGateOverview",V(10000,7000,1600),V(18000,2000,10500),0),
    ("CurvedNear",V(18500,7900,2350),V(16200,6500,2550),0)
]
if trial_components:
    # Same camera and component visibility, only the chosen render LOD changes.
    views.extend([
        ("LOD0Seam",V(6400,-2210,2440),V(5350,-2900,2570),1),
        ("LOD1Seam",V(6400,-2210,2440),V(5350,-2900,2570),2),
        ("LOD2Seam",V(6400,-2210,2440),V(5350,-2900,2570),3),
        ("CurveLOD0Seam",V(18500,7900,2350),V(16200,6500,2550),1),
        ("CurveLOD1Seam",V(18500,7900,2350),V(16200,6500,2550),2),
        ("CurveLOD2Seam",V(18500,7900,2350),V(16200,6500,2550),3),
        ("LOD2Far",V(10000,7000,1600),V(18000,2000,10500),3)])

# Additional actual tower/gate views only if the optional art is active.
for a in sub.get_all_level_actors():
    if a.get_actor_label()!="Fortress_Curve_Detail":continue
    seen=set()
    for c in a.get_components_by_class(u.StaticMeshComponent):
        m=c.get_editor_property("static_mesh")
        if not m:continue
        n=m.get_name()
        if n in seen:continue
        if isinstance(c,u.InstancedStaticMeshComponent):
            if c.get_instance_count()<1:continue
            t=c.get_instance_transform(0,True)
        else:t=c.get_world_transform()
        if n=="SM_Fortress_GatehouseFinalLanding_Detailed_Compat":
            def physical(x,y,z):return t.transform_location(V(x/3.,y/(3500/1880),z/(2500/1200)))
            outward=max((physical(-3200,-600,2300),physical(3200,600,2300)),key=lambda v:v.y)
            views.append(("GateFront",physical(0,0,1450),outward,0))
            views.append(("GateStair",physical(690,-1150,1800),physical(760,-900,2400),0))
            seen.add(n)
        elif n=="SM_Fortress_Tower_ObservationRoof_Detailed":
            views.append(("TowerRoof",t.transform_location(V(0,0,50)),t.transform_location(V(1600,-1700,800)),0));seen.add(n)
        elif n=="SM_Fortress_Tower_DoorSector30_Detailed":
            views.append(("TowerDoor",t.transform_location(V(800,0,130)),t.transform_location(V(1250,350,240)),0));seen.add(n)
idx=0;phase=-1;when=time.monotonic();handle=None;busy=False
def callback(dt):
    global idx,phase,when,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==-1 and now-when>15.:phase=0
        if phase==0:
            label,aim,cam,lod=views[idx];force_lod(lod)
            u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));when=now;phase=1
        elif phase==1 and now-when>2.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1")
            print("HOE FORTRESS SHOT REQUEST",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>3.:
            idx+=1
            if idx==len(views):
                restore_lod();print("HOE FORTRESS SHOT REQUESTS COMPLETE",idx)
                u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        restore_lod();print("HOE FORTRESS SHOT FAIL",str(e),traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
