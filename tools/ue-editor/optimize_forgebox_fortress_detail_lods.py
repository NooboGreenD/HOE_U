"""Optional measured visual LODs on NEW parapet copies, never overwrite first art kit."""
import unreal as u
from pathlib import Path
BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
VAR=BASE+"/BP_HOE_FortressWallSpline_Detailed"
PFX=BASE+"/Meshes/SM_Fortress_"
keys=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")
uasset=u.EditorAssetLibrary
sub=u.get_editor_subsystem(u.EditorActorSubsystem)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
mse=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
api=u.HOEForgeboxFortressWallAuthoring
variant=u.load_asset(VAR);assert variant
old=[u.load_asset(PFX+k) for k in keys];assert all(old)
def ok(r):return isinstance(r,str) or r is True or (isinstance(r,tuple) and len(r)>0 and r[0] is True)
def check(r):assert ok(r),r;return r[-1] if isinstance(r,tuple) else r
suffix=""
weathered=[u.load_asset(PFX+k+"_Weathered") for k in keys]
if all(weathered) and ok(api.inspect_wall_variant(variant,*weathered,True)):old=weathered;suffix="_Weathered"
print("HOE FORTRESS LOD BASE",check(api.inspect_wall_variant(variant,*old,True)))
candidate=old[:2]
for k,original in zip(keys[2:],old[2:]):
    path=PFX+k+suffix+"_LODTrial";assert not uasset.does_asset_exist(path),path
    mesh=uasset.duplicate_asset(PFX+k+suffix,path);assert mesh
    assert mesh.get_editor_property("complex_collision_mesh")==original.get_editor_property("complex_collision_mesh")
    opt=u.StaticMeshReductionOptions()
    opt.set_editor_property("auto_compute_lod_screen_size",False)
    settings=[]
    for ratio,screen in ((1.0,1.0),(.48,.32),(.22,.12)):
        s=u.StaticMeshReductionSettings()
        s.set_editor_property("percent_triangles",ratio);s.set_editor_property("screen_size",screen);settings.append(s)
    opt.set_editor_property("reduction_settings",settings)
    assert mse.set_lods(mesh,opt)==3
    for lod,deviation in ((1,.5),(2,2.0)):
        s=mse.get_lod_reduction_settings(mesh,lod)
        if isinstance(s,tuple):s=s[-1]
        s.set_editor_property("max_deviation",deviation)
        s.set_editor_property("silhouette_importance",u.MeshFeatureImportance.HIGHEST)
        s.set_editor_property("texture_importance",u.MeshFeatureImportance.HIGHEST)
        s.set_editor_property("shading_importance",u.MeshFeatureImportance.HIGH)
        mse.set_lod_reduction_settings(mesh,lod,s)
    assert mse.set_lod_screen_sizes(mesh,[1.,.32,.12])
    tris=[mesh.get_num_triangles(i) for i in range(3)]
    assert tris[0]==original.get_num_triangles(0) and 0<tris[2]<=tris[1]<tris[0],(k,tris)
    assert mesh.get_editor_property("complex_collision_mesh")==original.get_editor_property("complex_collision_mesh")
    assert uasset.save_loaded_asset(mesh,False)
    candidate.append(mesh)
    print("HOE FORTRESS LOD TRIS",k,tris,"screen",mse.get_lod_screen_sizes(mesh),"source proxy unchanged")
def rebuild():
    for a in sub.get_all_level_actors():
        if a.get_actor_label() in ("Fortress_Straight_Detail","Fortress_Curve_Detail"):check(api.rebuild_fixture_wall(a))
def validate():
    p=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\validate_forgebox_fortress_detail.py")
    scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
try:
    check(api.configure_wall_variant(variant,*old,True))
    check(api.configure_wall_variant(variant,*candidate,False))
    check(api.inspect_wall_variant(variant,*candidate,True))
    rebuild();validate()
    assert uasset.save_loaded_asset(variant,False)
    print("HOE FORTRESS LOD TRIAL INTEGRATION PASS")
except Exception:
    # Preserve the first visual proof if the reduction fails any check.
    state=api.inspect_wall_variant(variant,*candidate,True)
    if ok(state):check(api.configure_wall_variant(variant,*candidate,True))
    if not ok(api.inspect_wall_variant(variant,*old,True)):check(api.configure_wall_variant(variant,*old,False))
    check(api.inspect_wall_variant(variant,*old,True));rebuild()
    assert level.save_current_level() and uasset.save_loaded_asset(variant,False)
    print("HOE FORTRESS LOD TRIAL REVERTED")
    raise
