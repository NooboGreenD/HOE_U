"""Wait for deferred asset physics state after the map opens; run normal guarded candidate verification."""
import unreal as u,time,runpy,os,traceback
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
R=Path(r"E:/HOE_5/HOE_U/tools/ue-editor");D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
u.EditorPythonScripting.set_keep_python_script_alive(True)
t=time.monotonic();handle=None
def tick(dt):
 global handle
 if time.monotonic()-t<8.:return
 try:
  u.unregister_slate_post_tick_callback(handle);handle=None
  os.environ["HOE_C1_STAIR_ACTION"]="readback"
  runpy.run_path(str(R/"verify_chernokorye_pilot_stair_collision.py"),run_name="__main__")
  runpy.run_path(str(R/"run_chernokorye_stage2a_verified.py"),run_name="__main__")
 except Exception:
  (D/"stage2a_after_physics_error.txt").write_text(traceback.format_exc(),encoding="utf8");u.log_error(traceback.format_exc())
 finally:
  if os.environ.get("HOE_C1_STAGE2A_PENDING_DEFERRED")!="1":u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)
