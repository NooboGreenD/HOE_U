"""Revert only new fortress variant from LOD trial -> verified weathered or original 02."""
import unreal as u
from pathlib import Path
BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
VAR=BASE+"/BP_HOE_FortressWallSpline_Detailed"
PFX=BASE+"/Meshes/SM_Fortress_"
keys=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
api=u.HOEForgeboxFortressWallAuthoring;variant=u.load_asset(VAR);assert variant

def ok(r):return isinstance(r,str) or r is True or (isinstance(r,tuple) and len(r)>0 and r[0] is True)
def check(r):assert ok(r),r;return r
old=[u.load_asset(PFX+k) for k in keys];assert all(old)
weathered=[u.load_asset(PFX+k+"_Weathered") for k in keys]
# Marker: set target mode in isolated runner only. Default preserve 03 materials.
base=weathered if all(weathered) and globals().get("KEEP_WEATHERED",True) else old
def load(suffix):return [u.load_asset(PFX+k+suffix+("_LODTrial" if i>=2 else "")) for i,k in enumerate(keys)]
authored=[u.load_asset(PFX+k+"_Weathered"+("_AuthoredLOD" if i>=2 else "")) for i,k in enumerate(keys)]
candidates=[authored,load("_Weathered"),load(""),weathered,old]
active=next((x for x in candidates if all(x) and ok(api.inspect_wall_variant(variant,*x,True))),None);assert active
if active!=base:
    check(api.configure_wall_variant(variant,*active,True));check(api.configure_wall_variant(variant,*base,False))
check(api.inspect_wall_variant(variant,*base,True))
p=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\refresh_forgebox_fortress_detail_fixtures.py"); scope={"__name__":"__main__","__file__":str(p)}
exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
assert u.EditorAssetLibrary.save_loaded_asset(variant,False)
print("HOE FORTRESS VISUAL RESTORE PASS",[x.get_path_name() for x in base])