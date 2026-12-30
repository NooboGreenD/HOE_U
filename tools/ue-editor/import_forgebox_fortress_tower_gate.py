"""Import exact compatible tower and fixed gate art after 02/03 wall validation."""
import unreal as u,json
from pathlib import Path
BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
VAR=BASE+"/BP_HOE_FortressWallSpline_Detailed"
PFX=BASE+"/Meshes/"
PROTO="/Game/HOE/Editor/Tools/TowerPrototype/"
ART=Path(r"D:\HOEForgeboxBuilds\Forgebox_FortressTowerGate_ArtSnapshot_20261229")
WEATHER=Path(r"D:\HOEForgeboxBuilds\Forgebox_FortressDetail_WeatheredSnapshot_20261229")
TOOLS=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
api=u.HOEForgeboxFortressTowerGateAuthoring;wallapi=u.HOEForgeboxFortressWallAuthoring
variant=u.load_asset(VAR);assert variant
OLD=("SM_HOE_Tower_ShellSector30_Proto","SM_HOE_Tower_DoorSector30_Proto","SM_HOE_Tower_ObservationRoof_Proto","SM_HOE_GatehouseFinalLanding_Proto")
NEW=("SM_Fortress_Tower_ShellSector30_Detailed","SM_Fortress_Tower_DoorSector30_Detailed","SM_Fortress_Tower_ObservationRoof_Detailed","SM_Fortress_GatehouseFinalLanding_Detailed_Compat")
old=[u.load_asset(PROTO+k) for k in OLD];assert all(old)
manifest=json.loads((ART/"01_Tower/manifest.json").read_text())
gate=json.loads((ART/"03_Compat/manifest.json").read_text());assert gate["stairs_matched"]==324 and gate["passage_rays"]
material={}
weathered=all(eal.does_asset_exist(BASE+"/Weathered/Materials/M_Fortress_Weathered_"+k) for k in ("Ashlar","Foot","Dress","Paving","Crown"))
for family in ("Ashlar","Foot","Dress","Paving","Crown"):
    path=(BASE+"/Weathered/Materials/M_Fortress_Weathered_" if weathered else BASE+"/Materials/M_Fortress_")+family
    m=u.load_asset(path);assert m;material[family]=m

def import_asset(file,path,name,ui=None):
    assert file.is_file() and not eal.does_asset_exist(path+"/"+name),(file,path,name)
    t=u.AssetImportTask()
    for k,v in (("filename",str(file)),("destination_path",path),("destination_name",name),("automated",True),("replace_existing",False),("save",False)):S(t,k,v)
    if ui:S(t,"options",ui)
    assets.import_asset_tasks([t]);a=u.load_asset(path+"/"+name);assert a;return a
if weathered:
    path=BASE+"/Weathered/Materials/M_Fortress_Weathered_Metal"
    if eal.does_asset_exist(path):metal=u.load_asset(path)
    else:
        metal=assets.create_asset("M_Fortress_Weathered_Metal",BASE+"/Weathered/Materials",u.Material,u.MaterialFactoryNew());assert metal
        nodes={}
        for i,k in enumerate(("BaseColor","NormalDX","ORM")):
            tex=import_asset(WEATHER/("Metal_"+k+".png"),BASE+"/Weathered/Textures","T_Fortress_Weathered_Metal_"+k)
            if k=="NormalDX":S(tex,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(tex,"srgb",False);S(tex,"flip_green_channel",False)
            elif k=="ORM":S(tex,"compression_settings",u.TextureCompressionSettings.TC_MASKS);S(tex,"srgb",False)
            else:S(tex,"srgb",True)
            n=ml.create_material_expression(metal,u.MaterialExpressionTextureSample,-700,200*i-250);S(n,"texture",tex)
            S(n,"sampler_type",getattr(u.MaterialSamplerType,{"BaseColor":"SAMPLERTYPE_COLOR","NormalDX":"SAMPLERTYPE_NORMAL","ORM":"SAMPLERTYPE_MASKS"}[k]));nodes[k]=n
            assert eal.save_loaded_asset(tex,False)
        for k,out,p in (("BaseColor","RGB","MP_BASE_COLOR"),("NormalDX","RGB","MP_NORMAL"),("ORM","R","MP_AMBIENT_OCCLUSION"),("ORM","G","MP_ROUGHNESS"),("ORM","B","MP_METALLIC")):
            assert ml.connect_material_property(nodes[k],out,getattr(u.MaterialProperty,p))
        S(metal,"used_with_instanced_static_meshes",True);S(metal,"used_with_spline_meshes",True);ml.recompile_material(metal);assert eal.save_loaded_asset(metal,False)
else:metal=u.load_asset(BASE+"/Materials/M_Fortress_Metal")
assert metal;material["Metal"]=metal

def xyz(v):return (v.x,v.y,v.z)
def bounds(m):
    b=m.get_bounding_box();return xyz(b.min)+xyz(b.max)
new=[]
for i,key in enumerate(("ShellSector30","DoorSector30","ObservationRoof","GatehouseFinalLanding")):
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene_unit",True),("auto_generate_collision",False),("vertex_color_import_option",u.VertexColorImportOption.REPLACE)):S(d,k,v)
    try:S(d,"build_nanite",False)
    except Exception:pass
    file=(ART/"01_Tower"/manifest[key]["fbx"]) if i<3 else (ART/"03_Compat"/gate["file"])
    m=import_asset(file,PFX.rstrip("/"),NEW[i],ui);assert isinstance(m,u.StaticMesh)
    err=max(abs(p-q) for p,q in zip(bounds(m),bounds(old[i])))
    assert err<.25,(key,bounds(m),bounds(old[i]),err,"incompatible axis or pivot; no swap")
    used=[]
    for j,slot in enumerate(G(m,"static_materials")):
        names=(str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name")))
        family=next((x for x in names if x in material),None);assert family,(key,names)
        m.set_material(j,material[family]);used.append(family)
    expected=manifest[key]["materials"] if i<3 else gate["slots"]
    assert set(used)==set(expected),(key,used,expected)
    assert G(m,"complex_collision_mesh") is None,"Visual geometry must be tested before using old collision mesh."
    S(G(m,"body_setup"),"collision_trace_flag",u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    mse=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);ns=mse.get_nanite_settings(m)
    if G(ns,"enabled"):S(ns,"enabled",False);mse.set_nanite_settings(m,ns,True)
    assert not G(mse.get_nanite_settings(m),"enabled")
    new.append(m)
    print("HOE FORTRESS TOWER GATE IMPORT",key,bounds(m),"max bounds error cm",err,"tris",m.get_num_triangles(0),"materials",used)

def check(r):assert isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True),r;return r
p=TOOLS/"validate_forgebox_fortress_tower_gate.py";scope={"__name__":"__main__","__file__":str(p)}
exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
scope["standalone_visual"](old,new)
# Only after physical rendered-mesh apertures and stairs pass, preserve the known
# exact original collision geometry on each compatible art asset.
for a,b in zip(old,new):
    S(b,"complex_collision_mesh",a);assert G(b,"complex_collision_mesh")==a
    assert eal.save_loaded_asset(b,False)
    print("HOE FORTRESS TOWER GATE PROXY",b.get_name(),b.get_num_triangles(0),a.get_num_triangles(0))
print("HOE FORTRESS TOWER GATE REFERENCES BEFORE",check(api.inspect_tower_gate_variant(variant,*new,False)))
# Preserve independent wall-only verified BP even if swap is successful.
backup=VAR+"_WallOnlyVerified";assert not eal.does_asset_exist(backup)
b=eal.duplicate_asset(VAR,backup);assert b and eal.save_loaded_asset(b,False)

def rebuild():
    # Existing detailed instances may retain SCS archetype assets after BP compile;
    # verify new generator defaults by replacing only the two isolated test fixtures.
    p=TOOLS/"refresh_forgebox_fortress_detail_fixtures.py"
    scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
def full_validate():
    p=TOOLS/"validate_forgebox_fortress_detail.py";scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
    p=TOOLS/"validate_forgebox_fortress_tower_gate.py";scope={"__name__":"__main__","__file__":str(p),"RUN_OPERATIONAL":True}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
try:
    check(api.configure_tower_gate_variant(variant,*new,False))
    check(api.inspect_tower_gate_variant(variant,*new,True))
    u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO")
    print("HOE FORTRESS TOWER GATE UNDO",check(api.inspect_tower_gate_variant(variant,*new,False)))
    u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO")
    print("HOE FORTRESS TOWER GATE REDO",check(api.inspect_tower_gate_variant(variant,*new,True)))
    rebuild();full_validate();assert eal.save_loaded_asset(variant,False)
    print("HOE FORTRESS TOWER GATE INTEGRATION PASS")
except Exception:
    active=api.inspect_tower_gate_variant(variant,*new,True)
    if isinstance(active,str) or active is True or (isinstance(active,tuple) and active[0] is True):check(api.configure_tower_gate_variant(variant,*new,True))
    check(api.inspect_tower_gate_variant(variant,*new,False));rebuild();assert level.save_current_level() and eal.save_loaded_asset(variant,False)
    print("HOE FORTRESS TOWER GATE REVERTED");raise