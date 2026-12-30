"""Capture the real saved fortress art showcase under its own scene lighting."""
import unreal as u,time,traceback
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
TEST="/Game/HOE/Maps/Forgebox_FortressArtShowcase"
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();find=lambda n:next(a for a in actors if a.get_actor_label()==n)
wall=find("Showcase_Fortress_Detailed");s=wall.get_components_by_class(u.SplineComponent)[0]
assert find("Showcase_WarmSun") and find("Showcase_SkyAmbient") and find("Showcase_SkyAtmosphere")
sub.set_selected_level_actors([])
gate=None;roof=None
for c in wall.get_components_by_class(u.StaticMeshComponent):
    m=G(c,"static_mesh")
    if not m:continue
    n=m.get_name()
    if isinstance(c,u.InstancedStaticMeshComponent):
        if c.get_instance_count()<1:continue
        t=c.get_instance_transform(0,True)
    else:t=c.get_world_transform()
    if n=="SM_Fortress_GatehouseFinalLanding_Detailed_Compat":gate=t
    if n=="SM_Fortress_Tower_ObservationRoof_Detailed" and roof is None:roof=t
assert gate and roof
physical=lambda x,y,z:gate.transform_location(V(x/3.,y/(3500/1880),z/(2500/1200)))
# Choose the facade facing afternoon sunlight; no duplicated prototype lane here.
gate_cam=min((physical(-7800,-1800,1600),physical(7800,1800,1600)),key=lambda v:v.y)
arch_cam=min((physical(-3400,700,220),physical(3400,-700,220)),key=lambda v:v.y)
human=find("Showcase_HumanScale_Deck")
def at(d):return s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
def deck(d):return at(d)+V(0,0,2340)
L=s.get_spline_length();d=min(range(0,int(L),100),key=lambda d:(at(d)-V(human.get_actor_location().x,human.get_actor_location().y,0)).length())
cam_d=max(0,d-550);deck_cam=deck(cam_d)+V(0,0,175);deck_aim=human.get_actor_location()+V(0,0,145)
face_d=min(12000,L-2000);p=at(face_d);right=s.get_right_vector_at_distance_along_spline(face_d,u.SplineCoordinateSpace.WORLD)
face_cam=p-right*1800+V(-400,0,1900);face_aim=p-right*384+V(0,0,2000)
# The ground scale reference is on the other facade, so give it a dedicated angle.
gscale=find("Showcase_HumanScale_Gate");gpos=gscale.get_actor_location();gcam=max((physical(-2800,-400,170),physical(2800,400,170)),key=lambda v:v.y)
views=[
 ("01_WideSunlit",V(10500,800,1500),V(10300,-15500,6500)),
 ("02_GateHero",physical(0,0,1450),gate_cam),
 ("03_WallMaterial",face_aim,face_cam),
 ("04_WalkDeckHumanScale",deck_aim,deck_cam),
 ("05_ArchGround",physical(0,0,540),arch_cam),
 ("06_TowerRoof",roof.transform_location(V(0,0,50)),roof.transform_location(V(1700,-2000,1100))),
 ("07_GateHumanScale",gpos+V(0,0,100),gcam),
 ("08_WideCurved",V(15000,1500,1500),V(17800,12800,6800)),
]
# Optional dressing proof only when the explicit validated component is present.
scuppers=[]
for c in wall.get_components_by_class(u.InstancedStaticMeshComponent):
    if "HOE.Fortress.Showcase.Scupper.v1" in [str(t) for t in G(c,"component_tags")]:
        scuppers.extend(c.get_instance_transform(i,True) for i in range(c.get_instance_count()))
if scuppers:
    t=min(scuppers,key=lambda v:v.translation.y)
    center=t.translation;out=t.transform_location(V(0,100,0))-center
    tangent=t.transform_location(V(100,0,0))-center;up=t.transform_location(V(0,0,100))-center
    views.append(("09_ScupperClose",center+out*.09,center+out*1.6+tangent*.55+up*.35))
    views.append(("10_ScupperFacade",center,center+out*5.+tangent*2.+up*1.))
u.EditorPythonScripting.set_keep_python_script_alive(True)
idx=0;phase=-1;when=time.monotonic();handle=None;busy=False
def callback(dt):
    global idx,phase,when,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==-1 and now-when>20.:phase=0
        if phase==0:
            label,aim,cam=views[idx]
            u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));when=now;phase=1
        elif phase==1 and now-when>3.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1")
            print("HOE FORTRESS SHOWCASE SHOT",views[idx][0]);when=now;phase=2
        elif phase==2 and now-when>3.:
            idx+=1
            if idx==len(views):
                print("HOE FORTRESS SHOWCASE CAPTURE PASS",idx)
                u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception as e:
        print("HOE FORTRESS SHOWCASE CAPTURE FAIL",str(e),traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)