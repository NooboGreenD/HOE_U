"""Resume after successful immutable first import; the unsaved BP copy never reached disk."""
import unreal as u
from pathlib import Path
BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
SOURCE="/Game/HOE/Editor/Tools/BP_HOE_FortressWallSpline"
VARIANT=BASE+"/BP_HOE_FortressWallSpline_Detailed"
PFX=BASE+"/Meshes/SM_Fortress_"
keys=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")
uasset=u.EditorAssetLibrary
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
assert not sub.get_all_level_actors()
art=[u.load_asset(PFX+k) for k in keys];assert all(art)
for mesh in art:
    collision=mesh.get_editor_property("complex_collision_mesh")
    assert collision and collision.get_path_name().startswith("/Game/HOE/Editor/Tools/TowerPrototype/"),mesh
    print("HOE FORTRESS PERSISTED IMPORT",mesh.get_path_name(),mesh.get_num_triangles(0),collision.get_num_triangles(0))
variant=u.load_asset(VARIANT) if uasset.does_asset_exist(VARIANT) else uasset.duplicate_asset(SOURCE,VARIANT)
assert variant and variant.get_path_name()==VARIANT+".BP_HOE_FortressWallSpline_Detailed"
api=u.HOEForgeboxFortressWallAuthoring
def ok(r):return isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True)
def c(r):
    print("HOE FORTRESS NATIVE",repr(r),type(r))
    assert ok(r),r
c(api.inspect_wall_variant(variant,*art,False))
c(api.configure_wall_variant(variant,*art,False))
c(api.inspect_wall_variant(variant,*art,True))
assert uasset.save_loaded_asset(variant,False)
print("HOE FORTRESS OPT-IN VARIANT SAVED")
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
for name in ("prepare_forgebox_fortress_detail.py","validate_forgebox_fortress_detail.py"):
    p=base/name;scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
print("HOE FORTRESS RESUME AUTHORING PASS")
