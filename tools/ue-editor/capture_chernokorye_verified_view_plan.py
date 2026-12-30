"""Read-only visible candidate shots; actual saved street only, no Play or map changes."""
import unreal as u,os,time,math,json,traceback,hashlib
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
expected=os.environ["HOE_CITY_CAPTURE_MAP_SHA"].upper()
expected_n=int(os.environ["HOE_CITY_CAPTURE_COUNT"])
stamp=os.environ["HOE_CITY_CAPTURE_STAMP"]
mp=Path(r"E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap")
assert hashlib.sha256(mp.read_bytes()).hexdigest().upper()==expected
assert len(sub.get_all_level_actors())==expected_n
report=D/("CityCapture_"+stamp+"_result.json")
error=D/("CityCapture_"+stamp+"_error.txt")
O=u.Vector(-2337128.629,-856211.793,3671.268);theta=math.radians(74.61460876464841);c,s=math.cos(theta),math.sin(theta);V=u.Vector
def p(x,y,z):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
UC=V(-2314473.0435799686,-905127.9978263649,11962.567521171895);ut=math.radians(102.35445404052739);co,si=math.cos(ut),math.sin(ut)
def upper(x,y,z):return UC+V(100*(x*co-y*si),100*(x*si+y*co),100*z)
plan_path=Path(os.environ["HOE_CITY_CAPTURE_VIEW_PLAN"])
assert plan_path.parent.resolve()==D.resolve() and hashlib.sha256(plan_path.read_bytes()).hexdigest().upper()==os.environ["HOE_CITY_CAPTURE_VIEW_PLAN_SHA"].upper()
plan=json.loads(plan_path.read_text(encoding="utf-8-sig")); assert 1<=len(plan["views"])<=6
views=[]
for row in plan["views"]:
 name=row["name"]; assert name.isalnum() and len(name)<=36
 cam=V(*row["camera_cm"]); assert all(math.isfinite(x) for x in row["camera_cm"])
 if "aim_cm" in row: aim=V(*row["aim_cm"])
 else:
  pitch,yaw=map(math.radians,row["pitch_yaw_deg"]); aim=cam+V(10000*math.cos(pitch)*math.cos(yaw),10000*math.cos(pitch)*math.sin(yaw),10000*math.sin(pitch))
 views.append(("City_"+stamp+"_"+name,cam,aim))
assert len({v[0] for v in views})==len(views)
# Explicit realtime and invalidate: editor not focused can otherwise accept a console command without rendering a file.
keys=level.get_viewport_config_keys()
print("CITY CAPTURE VIEWPORT KEYS",keys,"active",level.get_active_viewport_config_key())
level.editor_set_viewport_realtime(True)
level.editor_set_game_view(True)
level.editor_invalidate_viewports()
u.EditorPythonScripting.set_keep_python_script_alive(True);t=time.monotonic();i=0;phase=0;handle=None;retry=0;captured=[]
def finish(error_text=None):
 global handle
 status="CAPTURE_PASS_NO_MAP_SAVE" if not error_text and len(captured)==len(views) and sha_check() else "CAPTURE_INCOMPLETE"
 report.write_text(json.dumps({"status":status,"captured":captured,"expected":[x[0]for x in views],"map_saved":False,"map_sha256":expected,"actor_count":expected_n,"error":error_text},indent=2),encoding="utf8")
 if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
 u.EditorPythonScripting.set_keep_python_script_alive(False)
def sha_check():
 return hashlib.sha256(mp.read_bytes()).hexdigest().upper()==expected and len(sub.get_all_level_actors())==expected_n
def tick(dt):
 global i,phase,t,handle,retry
 try:
  now=time.monotonic()
  if phase==0 and now-t>7:
   n,cam,aim=views[i];level.editor_set_viewport_realtime(True);ue.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));level.editor_invalidate_viewports();phase=1;t=now
  elif phase==1 and now-t>6:
   n=views[i][0];level.editor_invalidate_viewports();u.SystemLibrary.execute_console_command(w,"HighResShot 1 filename="+str(D/(n+".png")).replace("\\","/"));print("CHERNOKORYE CITY SHOT ATTEMPT",n,retry);phase=2;t=now
  elif phase==2:
   n=views[i][0];f=D/(n+".png")
   if f.is_file() and f.stat().st_size>10000 and now-t>4:
    captured.append({"name":n,"bytes":f.stat().st_size});print("CHERNOKORYE CITY SHOT FILE",n,f.stat().st_size);retry=0;i+=1;t=now;phase=0
    if i==len(views):finish()
   elif now-t>12:
    if retry==0:retry=1;phase=1;t=now-5;level.editor_set_viewport_realtime(True);level.editor_invalidate_viewports()
    else:finish("Viewport did not render screenshot file "+n)
   else:level.editor_invalidate_viewports()
 except Exception:
  error.write_text(traceback.format_exc(),encoding="utf8");finish(traceback.format_exc())
handle=u.register_slate_post_tick_callback(tick)


