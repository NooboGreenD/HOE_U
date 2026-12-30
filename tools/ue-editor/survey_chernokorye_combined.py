"""Combined read-only W04 survey; captures actual editor viewport and exits."""
import unreal as u, os, time, runpy, traceback, json, math
from pathlib import Path
R=Path(r"E:/HOE_5/HOE_U/tools/ue-editor")
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
assert not (D/"wall_live_survey_v2.json").exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert ue.get_editor_world().get_name()=="Province_West" and not level.is_in_play_in_editor()
u.EditorPythonScripting.set_keep_python_script_alive(True)
errors=[]
def execute(p):
 try:runpy.run_path(str(p),run_name="__main__")
 except Exception:
  errors.append({"file":str(p),"trace":traceback.format_exc()})
  print("CHERNOKORYE_SURVEY_SUBERROR",errors[-1]["trace"])
execute(R/"survey_chernokorye_city_live.py")
os.environ["HOE_CHERNOKORYE_SURVEY_REPORT"]=str(D/"wall_live_survey_v2.json")
execute(R/"survey_chernokorye_fortress_rebuild_v2.py")
execute(Path(r"D:/HOEForgeboxBuilds/W04RailSurveyStaging/survey_w04_quarry_city_rail_readonly.py"))
w=ue.get_editor_world(); V=u.Vector
a=math.radians(102.35445404);c,s=math.cos(a),math.sin(a)
def pos(x,y,z):return V(-2314473.044+100*(x*c-y*s),-905127.998+100*(x*s+y*c),11962.568+100*z)
views=[("CityOverview",pos(740,-360,150),pos(245,0,-25)),("PosadH07",pos(540,93,-78),pos(526,117,-75)),("LeftCliff",pos(390,190,-35),pos(130,90,-15)),("RightGardens",pos(210,-180,25),pos(115,-50,-12)),("Quarry",pos(795,-410,-10),pos(906,-252,-160))]
i=0;phase=0;t=time.monotonic();handle=None
def tick(dt):
 global i,phase,t,handle
 try:
  now=time.monotonic()
  if phase==0 and now-t>8:
   n,cam,aim=views[i];ue.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;t=now
  elif phase==1 and now-t>6:
   n=views[i][0];u.SystemLibrary.execute_console_command(w,"HighResShot 1 filename="+str(D/(n+".png")).replace("\\","/"));print("CHERNOKORYE_BEFORE_SHOT",n);phase=2;t=now
  elif phase==2 and now-t>5:
   i+=1;t=now;phase=0
   if i==len(views):
    saving=u.EditorLoadingAndSavingUtils
    dirty=[p.get_path_name() for p in list(saving.get_dirty_map_packages())+list(saving.get_dirty_content_packages())]
    (D/"combined_survey_end.json").write_text(json.dumps({"errors":errors,"dirty":dirty,"captures":[v[0] for v in views]},ensure_ascii=False,indent=2),encoding="utf-8")
    print("CHERNOKORYE_COMBINED_DONE",len(errors),dirty)
    u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
 except Exception:
  (D/"combined_survey_error.txt").write_text(traceback.format_exc(),encoding="utf8")
  u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)
