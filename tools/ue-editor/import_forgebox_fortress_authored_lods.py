"""Import artist-authored lower LODs only into independent copies of verified 03.
No automatic bounds extension or reduction, no original geometry re-import."""
import unreal as u,json,re
from pathlib import Path
BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
VAR=BASE+"/BP_HOE_FortressWallSpline_Detailed"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
PFX=BASE+"/Meshes/SM_Fortress_"
ART=Path(r"D:\HOEForgeboxBuilds\Forgebox_FortressDetail_AuthoredLODSnapshot_20261229")
TOOLS=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
manifest=json.loads((ART/"manifest.json").read_text(encoding="utf-8-sig"))
if "assets" in manifest:manifest=manifest["assets"]
G=lambda a,p:a.get_editor_property(p)
eal=u.EditorAssetLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
api=u.HOEForgeboxFortressWallAuthoring;mse=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
bp=u.load_asset(VAR);assert bp
keys=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")
old=[u.load_asset(PFX+k+"_Weathered") for k in keys];assert all(old)
def ok(r):return isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True)
def checked(r):assert ok(r),r;return r
checked(api.inspect_wall_variant(bp,*old,True))

def coords(m):
    b=m.get_bounding_box();return (b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z)

def settings_value(obj):return re.sub(r"0x[0-9A-Fa-f]+","ADDRESS",str(obj))
def materials(m):return [(str(G(slot,"material_slot_name")),str(G(slot,"material_interface").get_path_name())) for slot in G(m,"static_materials")]
new=old[:2]
for k,m0 in zip(keys[2:],old[2:]):
    p=PFX+k+"_Weathered_AuthoredLOD";assert not eal.does_asset_exist(p)
    m=eal.duplicate_asset(PFX+k+"_Weathered",p);assert m
    a0=m0.get_num_vertices(0),m0.get_num_triangles(0),coords(m0),materials(m0),G(m0,"complex_collision_mesh")
    orig_build=settings_value(mse.get_lod_build_settings(m0,0));orig_reduce=settings_value(mse.get_lod_reduction_settings(m0,0))
    for i in (1,2):
        entry=manifest[k][str(i)];f=ART/entry["fbx"];assert f.is_file(),f
        assert mse.import_lod(m,i,str(f))==i,(k,i)
        n=m.get_num_triangles(i);assert n==entry["triangles"],(k,i,n,entry["triangles"])
    assert mse.set_lod_screen_sizes(m,[1.,.32,.12])
    assert m.get_num_vertices(0)==a0[0] and m.get_num_triangles(0)==a0[1]
    assert materials(m)==a0[3],(k,materials(m),a0[3])
    assert G(m,"complex_collision_mesh")==a0[4]
    assert settings_value(mse.get_lod_build_settings(m,0))==orig_build and settings_value(mse.get_lod_reduction_settings(m,0))==orig_reduce
    maxerr=max(abs(p-q) for p,q in zip(coords(m),coords(m0)))
    assert maxerr<.005,(k,"Authored LOD union bounds differ from verified 03 >0.005cm",maxerr)
    assert 0<m.get_num_triangles(2)<=m.get_num_triangles(1)<m.get_num_triangles(0)
    for i in range(3):assert m.get_num_sections(i)==m0.get_num_sections(0),(k,i,m.get_num_sections(i))
    assert eal.save_loaded_asset(m,False);new.append(m)
    print("HOE FORTRESS AUTHORED LOD",k,[m.get_num_triangles(i) for i in range(3)],"max union bounds delta cm",maxerr,"exact LOD0/proxy/materials")

def fresh():
    p=TOOLS/"refresh_forgebox_fortress_detail_fixtures.py";scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
try:
    checked(api.configure_wall_variant(bp,*old,True));checked(api.configure_wall_variant(bp,*new,False))
    checked(api.inspect_wall_variant(bp,*new,True));fresh();assert eal.save_loaded_asset(bp,False)
    print("HOE FORTRESS AUTHORED LOD EDITOR PASS exact active roles; SIE and forced visual LODs required")
except Exception:
    if ok(api.inspect_wall_variant(bp,*new,True)):checked(api.configure_wall_variant(bp,*new,True))
    if not ok(api.inspect_wall_variant(bp,*old,True)):checked(api.configure_wall_variant(bp,*old,False))
    checked(api.inspect_wall_variant(bp,*old,True));fresh();assert level.save_current_level() and eal.save_loaded_asset(bp,False)
    print("HOE FORTRESS AUTHORED LOD RESTORED 03 ON FAILURE");raise