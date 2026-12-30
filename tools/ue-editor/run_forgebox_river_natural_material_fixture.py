"""Staged: build opt-in natural material if missing, assign on separate natural transition map and capture actual views."""
import unreal as u, pathlib, time, traceback
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RiverNaturalTransitionTest" in w.get_path_name() and not level.is_in_play_in_editor()
path="/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/Materials/M_RiverNatural_unified"
if not eal.does_asset_exist(path):
    script=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor\build_forgebox_river_natural_material.py")
    scope={"__name__":"__main__","__file__":str(script)}
    exec(compile(script.read_text(encoding="utf-8-sig"),str(script),"exec"),scope,scope)
mat=u.load_asset(path);assert mat
a=next(x for x in sub.get_all_level_actors() if x.get_actor_label()=="Forgebox_Natural_Transition")
assert G(G(a,"profile"),"natural_bed") and G(G(a,"profile"),"fit_natural_bank_crests")
S(a,"water_material",mat);S(a,"shallow_material",mat);a.rebuild_river();assert G(a,"last_build_valid"),G(a,"generation_status")
wm=G(a,"water_mesh");assert wm.get_num_sections()==3 and all(wm.get_material(i)==mat for i in range(3))
assert level.save_current_level()
print("HOE NATURAL MATERIAL ASSIGN PASS",mat.get_path_name(),"same three wet strips",G(a,"generation_status"))
sub.set_selected_level_actors([])
s=G(a,"path_spline");L=s.get_spline_length()
def view(frac,offset,aimoff):
    c=s.get_location_at_distance_along_spline(L*frac,u.SplineCoordinateSpace.WORLD);return(c+offset,c+aimoff)
views=[("Rapid",*view(.2,V(-650,-650,400),V(500,0,0))),("Ease",*view(.46,V(-700,-850,450),V(850,0,0))),("Pool",*view(.8,V(-650,-550,250),V(500,0,-10))),("Underwater",*view(.77,V(-250,0,-18),V(600,0,-70))),("Overview",*view(.5,V(-6500,-3500,3500),V(0,0,0)))]
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();phase=0;idx=0;handle=None;busy=False
def cb(dt):
    global mark,phase,idx,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0 and now-mark>20.:
            name,cam,aim=views[idx];u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;mark=now
        elif phase==1 and now-mark>3.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE NATURAL MATERIAL CAPTURE",views[idx][0]);phase=2;mark=now
        elif phase==2 and now-mark>3.:
            idx+=1
            if idx==len(views):
                print("HOE NATURAL MATERIAL ACTUAL SESSION PASS");u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0;mark=now-20.
    except Exception as e:
        print("HOE NATURAL MATERIAL FAIL",e,traceback.format_exc());u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(cb)
