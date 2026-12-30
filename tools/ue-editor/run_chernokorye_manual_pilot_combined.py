import unreal as u, os, runpy, traceback,json,math,time
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
R=Path(r"E:/HOE_5/HOE_U/tools/ue-editor")
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
errors=[];done=[]
def execute(p):
 try:runpy.run_path(str(p),run_name="__main__");done.append(str(p));return True
 except Exception:
  errors.append({"file":str(p),"trace":traceback.format_exc()});u.log_error(errors[-1]["trace"]);return False
# Dry rail preflight comes first on clean saved candidate, no mutations.
os.environ["HOE_W04_CANDIDATE_AUTHOR"]="0"
execute(Path(r"D:/HOEForgeboxBuilds/W04RailSurveyStaging/preflight_author_w04_rebuild_candidate_pilot.py"))
arch=Path(r"E:/HOE_5/HOE_U/tools/art/w04/house_catalog_candidate/DenseRowKit_ArchCandidate/import_arch_pilot_ue.py")
if execute(arch):execute(R/"assemble_chernokorye_manual_posad_pilot.py")
# Wall diagnostic is unsaved and may mark the candidate dirty due temporary preview. No subsequent general save.
os.environ["HOE_CHERNOKORYE_WALL_PILOT_AUTHORIZED"]="1"
os.environ["HOE_CHERNOKORYE_WALL_PILOT_MAP"]="/Game/HOE/Maps/Chernokorye_RebuildCandidate"
os.environ["HOE_CHERNOKORYE_WALL_PILOT_REPORT"]=str(D/"wall_height_diagnostic.json")
os.environ["HOE_CHERNOKORYE_WALL_PILOT_CAPTURE"]="0"
execute(R/"diagnose_chernokorye_fortress_height_clearance.py")
if not (D/"manual_posad_pilot_result.json").exists():
 (D/"manual_pilot_combined_result.json").write_text(json.dumps({"done":done,"errors":errors,"captures":[]},ensure_ascii=False,indent=2),encoding="utf8")
else:
 # Capture saved manual layout with known ground data and eye-level viewpoint.
 u.EditorPythonScripting.set_keep_python_script_alive(True)
 data=json.loads((D/"pilot_candidate_ground.json").read_text(encoding="utf8"))
 grid={(p["x"],p["y"]):p["terrain"]["pos"][2]for p in data["grid"]}
 O=u.Vector(-2337128.629,-856211.793,3671.268);a=math.radians(74.61460876464841);c,s=math.cos(a),math.sin(a)
 def p(x,y,z):return O+u.Vector(100*(x*c-y*s),100*(x*s+y*c),100*z)
 def ground(x,y):
  xx=round(x/2)*2;yy=round(y/2)*2;return grid.get((xx,yy),-1.)
 views=[("Pilot_Street_FromLower",p(29,12.4,ground(29,12.4)+1.85),p(-12,12.4,ground(-12,12.4)+3)),("Pilot_Street_H07",p(11,14,ground(11,14)+2.2),p(0,5,5)),("Pilot_Arch",p(14,11,ground(14,11)+2.1),p(10,21,ground(10,21)+3.0)),("Pilot_Overview",p(49,45,33),p(0,13,3))]
 i=0;phase=0;t=time.monotonic();handle=None
 def tick(dt):
  global i,phase,t,handle
  try:
   now=time.monotonic()
   if phase==0 and now-t>8:
    n,cam,aim=views[i];ue.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;t=now
   elif phase==1 and now-t>6:
    n=views[i][0];u.SystemLibrary.execute_console_command(w,"HighResShot 1 filename="+str(D/(n+".png")).replace("\\","/"));print("CHERNOKORYE_PILOT_SHOT",n);phase=2;t=now
   elif phase==2 and now-t>5:
    i+=1;t=now;phase=0
    if i==len(views):
     sav=u.EditorLoadingAndSavingUtils
     dirty=[p.get_path_name() for p in list(sav.get_dirty_map_packages())+list(sav.get_dirty_content_packages())]
     (D/"manual_pilot_combined_result.json").write_text(json.dumps({"done":done,"errors":errors,"captures":[x[0]for x in views],"dirty_unsaved":dirty},ensure_ascii=False,indent=2),encoding="utf8")
     u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
  except Exception:
   (D/"manual_pilot_capture_error.txt").write_text(traceback.format_exc(),encoding="utf8")
   u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
 handle=u.register_slate_post_tick_callback(tick)
