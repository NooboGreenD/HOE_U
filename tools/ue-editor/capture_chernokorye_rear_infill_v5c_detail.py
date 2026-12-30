"""Read-only visible candidate shots; actual saved street only, no Play or map changes."""
import unreal as u,os,time,math,json,traceback,hashlib
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
assert (D/"manual_posad_stage2a_reloaded_physical.json").exists()
assert any(a.get_actor_label()=="C1Stage2A_EastStreet" for a in sub.get_all_level_actors())
O=u.Vector(-2337128.629,-856211.793,3671.268);theta=math.radians(74.61460876464841);c,s=math.cos(theta),math.sin(theta);V=u.Vector
def p(x,y,z):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
assert (D/"manual_west_t_saved_readback.json").exists() and (D/"manual_rear_court_saved_readback.json").exists()
assert any(a.get_actor_label()=="C1WestT_Market" for a in sub.get_all_level_actors()) and any(a.get_actor_label()=="C1RearCourt_WalkwayAndGuards" for a in sub.get_all_level_actors())
assert (D/"west_massing_readback.json").exists()
assert len([a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("C1WestMass_")])==39
assert (D/"rear_infill_v5c_saved_readback.json").exists() and len(sub.get_all_level_actors())==300
assert hashlib.sha256(Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap').read_bytes()).hexdigest().upper()=='B823184186B362D4F764C462AFF1DFAAFBE2045ED93C433FF7D7C0B30E67F4C6'
views=[("RearInfill_CloseFromSlope",p(25,41,2.4),p(20,31,-3.3)),("RearInfill_CloseBench",p(36,41,3.8),p(25,31,-3.4))]
u.EditorPythonScripting.set_keep_python_script_alive(True);t=time.monotonic();i=0;phase=0;handle=None
def tick(dt):
 global i,phase,t,handle
 try:
  now=time.monotonic()
  if phase==0 and now-t>7:
   n,cam,aim=views[i];ue.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;t=now
  elif phase==1 and now-t>6:
   n=views[i][0];u.SystemLibrary.execute_console_command(w,"HighResShot 1 filename="+str(D/(n+".png")).replace("\\","/"));print("CHERNOKORYE REAR INFILL SHOT",n);phase=2;t=now
  elif phase==2 and now-t>5:
   i+=1;t=now;phase=0
   if i==len(views):
    (D/"rear_infill_detail_capture_result.json").write_text(json.dumps({"captured":[x[0]for x in views],"map_saved":False},indent=2),encoding="utf8");u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
 except Exception:
  (D/"rear_infill_detail_capture_error.txt").write_text(traceback.format_exc(),encoding="utf8")
  if handle is not None:u.unregister_slate_post_tick_callback(handle)
  u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)



