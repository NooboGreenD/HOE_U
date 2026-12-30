"""Import isolated weathered candidate, trial LOD copies, validate + actual SIE/capture.
If an optional stage fails, only proceed on a known verified 02/03 reference set."""
import unreal as u,traceback
from pathlib import Path
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")

def run(name,optional=False):
    p=base/name;scope={"__name__":"__main__","__file__":str(p),"CAPTURE_AFTER_SIE":True}
    try:
        exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
        return True
    except Exception:
        if not optional:raise
        print("HOE FORTRESS OPTIONAL STAGE FAIL",name,traceback.format_exc());return False

def verify_stable():
    p="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/"
    bp=u.load_asset(p+"BP_HOE_FortressWallSpline_Detailed");assert bp
    for suffix in ("_Weathered",""):
        names=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")
        meshes=[u.load_asset(p+"Meshes/SM_Fortress_"+n+suffix) for n in names]
        if all(meshes):
            v=u.HOEForgeboxFortressWallAuthoring.inspect_wall_variant(bp,*meshes,True)
            if isinstance(v,str) or v is True or (isinstance(v,tuple) and v[0] is True):
                print("HOE FORTRESS FALLBACK VERIFIED",suffix or "02");return
    raise RuntimeError("No stable 02/03 active wall reference set; do not capture or save unverified variant")
weather=run("import_forgebox_fortress_weathered.py",True)
lod=run("optimize_forgebox_fortress_detail_lods.py",True) if weather else False
if not (weather and lod):
    verify_stable();run("validate_forgebox_fortress_detail.py")
run("run_forgebox_fortress_detail_live.py")