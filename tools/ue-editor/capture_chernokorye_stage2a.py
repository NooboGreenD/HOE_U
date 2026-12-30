"""Read-only visible candidate shots; actual saved street only, no Play or map changes."""
import unreal as u,os,time,math,json,traceback
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
assert (D/"manual_posad_stage2a_reloaded_physical.json").exists()
assert any(a.get_actor_label()=="C1Stage2A_EastStreet" for a in sub.get_all_level_actors())
O=u.Vector(-2337128.629,-856211.793,3671.268);theta=math.radians(74.61460876464841);c,s=math.cos(theta),math.sin(theta);V=u.Vector
def p(x,y,z):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
views=[("Stage2A_FromWest",p(27,12.4,-3.3),p(59,2.0,-3.8)),("Stage2A_FromEast",p(67,-2.4,-5.7),p(19,12.4,1.2)),("Stage2A_ConnectedOverview",p(61,56,30),p(25,10,-1.0))]
if any(a.get_actor_label()=="C1RearCourt_WalkwayAndGuards" for a in sub.get_all_level_actors()):
 views.append(("RearCourt_FromArch",p(10,27.5,-.9),p(29,35,-1.5)));views.append(("RearCourt_Overview",p(40,56,13),p(19,31,0)))
u.EditorPythonScripting.set_keep_python_script_alive(True);t=time.monotonic();i=0;phase=0;handle=None
def tick(dt):
 global i,phase,t,handle
 try:
  now=time.monotonic()
  if phase==0 and now-t>7:
   n,cam,aim=views[i];ue.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;t=now
  elif phase==1 and now-t>6:
   n=views[i][0];u.SystemLibrary.execute_console_command(w,"HighResShot 1 filename="+str(D/(n+".png")).replace("\\","/"));print("CHERNOKORYE STAGE2 SHOT",n);phase=2;t=now
  elif phase==2 and now-t>5:
   i+=1;t=now;phase=0
   if i==len(views):
    (D/"stage2a_capture_result.json").write_text(json.dumps({"captured":[x[0]for x in views],"map_saved":False},indent=2),encoding="utf8");u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
 except Exception:
  (D/"stage2a_capture_error.txt").write_text(traceback.format_exc(),encoding="utf8")
  if handle is not None:u.unregister_slate_post_tick_callback(handle)
  u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)
