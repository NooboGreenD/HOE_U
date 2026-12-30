"""Build only new opt-in materials, assign 4 natural roads, capture actual views. No old maps/asset changes."""
import unreal as u,pathlib,time,traceback
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RoadNaturalQATest" in w.get_path_name() and not level.is_in_play_in_editor()
BASE="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Materials/M_RoadNatural_"
names=["Cobble","Gravel","Dirt","Footpath"]
if not any(eal.does_asset_exist(BASE+k) for k in names):
    p=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor\build_forgebox_road_natural_materials.py");scope={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
assert all(eal.does_asset_exist(BASE+k) for k in names),"Partial import, refuse overwrite"
roads=[]
for k in names:
    a=next(x for x in sub.get_all_level_actors() if x.get_actor_label()=="Forgebox_RoadNatural_"+k)
    assert G(G(a,"profile"),"natural_surface")
    mat=u.load_asset(BASE+k);assert mat
    for prop in ("carriageway_material","left_shoulder_material","right_shoulder_material"):S(a,prop,mat)
    a.rebuild_road();assert G(a,"last_build_valid"),G(a,"generation_status")
    m=G(a,"road_mesh");assert all(m.get_material(j)==mat for j in range(3));roads.append(a)
assert level.save_current_level()
print("HOE ROAD NATURAL MATERIAL ASSIGN PASS",len(roads),"same material lane/shoulders")
sub.set_selected_level_actors([]);views=[]
for k,a in zip(names,roads):
    s=G(a,"path_spline");L=s.get_spline_length();c=s.get_location_at_distance_along_spline(L*.35,u.SplineCoordinateSpace.WORLD);d=s.get_direction_at_distance_along_spline(L*.35,u.SplineCoordinateSpace.WORLD);cam=c-d*500.+V(0,-550,190);aim=c+d*700.
    views.append((k,cam,aim))
views.append(("Overview",V(-4000,-5500,7000),V(-2000,0,100)))
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();phase=0;idx=0;handle=None;busy=False
def cb(dt):
    global mark,phase,idx,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0 and now-mark>15.:
            name,cam,aim=views[idx];u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;mark=now
        elif phase==1 and now-mark>3.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE ROAD NATURAL MATERIAL CAPTURE",views[idx][0]);phase=2;mark=now
        elif phase==2 and now-mark>3.:
            idx+=1
            if idx==len(views):
                print("HOE ROAD NATURAL MATERIAL ACTUAL SESSION PASS");u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0;mark=now-15.
    except Exception as e:
        print("HOE ROAD NATURAL MATERIAL FAIL",e,traceback.format_exc());u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(cb)
