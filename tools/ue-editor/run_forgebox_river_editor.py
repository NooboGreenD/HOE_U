"""Create and verify Forgebox RiverSplineTest in a single non-PIE editor session; no other package saves."""
import pathlib,traceback
BASE=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
def run(name):
    p=BASE/name;env={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8"),str(p),"exec"),env,env)
try:
    run("prepare_forgebox_river_sandbox.py")
    run("validate_forgebox_river_editor.py")
    print("HOE RIVER AUTHORING SESSION PASS")
except Exception as exc:
    print("HOE RIVER AUTHORING SESSION FAIL",exc,traceback.format_exc());raise
