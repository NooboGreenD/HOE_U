"""Import only new cinematic fortress wall modules. The existing BP and city maps are not written."""
import unreal as u
import json
from pathlib import Path

BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
SOURCE="/Game/HOE/Editor/Tools/BP_HOE_FortressWallSpline"
VARIANT=BASE+"/BP_HOE_FortressWallSpline_Detailed"
ART=Path(r"D:\HOEForgeboxBuilds\Forgebox_FortressDetail_ArtSnapshot_20261229")
PRIMARY=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")
OPTIONAL=("Parapet610_StraightB","Parapet610_CurveB","Foundation610","Scupper")
MAT_NAMES=("Ashlar","Paving","Dress","Foot","Crown","Metal")
V=u.Vector
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
ml=u.MaterialEditingLibrary
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=ue.get_editor_world()
assert w and "/Game/HOE/Maps/Forgebox_" in w.get_path_name() and not level.is_in_play_in_editor(),w
assert not eal.does_asset_exist(TEST),"Refuse replacing an existing fortress fixture map."
assert not (eal.does_directory_exist(BASE) and eal.list_assets(BASE,recursive=True)),"Refuse replacing existing kit; inspect partial result first."

manifest=json.loads((ART/"manifest.json").read_text(encoding="utf-8-sig"))
if "assets" in manifest:manifest=manifest["assets"]
def source_fbx(key,entry):
    if entry.get("fbx"):
        p=ART/entry["fbx"]
        assert p.is_file(),p
        return p
    options=[p for p in ART.rglob("*.fbx") if p.stem in (key,"SM_"+key,"SM_Fortress_"+key)]
    assert len(options)==1,(key,options)
    return options[0]

assert set(PRIMARY)<=set(manifest),list(manifest)
keys=PRIMARY+tuple(k for k in OPTIONAL if k in manifest)
source_files={k:source_fbx(k,manifest[k]) for k in keys}
used=set().union(*(set(manifest[k]["materials"]) for k in keys))
assert used<=set(MAT_NAMES),used
for family in used:
    for kind in ("BaseColor","NormalDX","ORM"):assert (ART/"Maps"/(family+"_"+kind+".png")).is_file()
assert level.new_level(TEST,False)
w=ue.get_editor_world()
assert w and TEST in w.get_path_name()
assets=[]

def import_asset(file,path,name,ui=None):
    task=u.AssetImportTask()
    for k,v in (("filename",str(file)),("destination_path",path),("destination_name",name),
                ("automated",True),("replace_existing",False),("save",False)):S(task,k,v)
    if ui:S(task,"options",ui);S(task,"factory",u.FbxFactory())
    tools.import_asset_tasks([task])
    a=u.load_asset(path+"/"+name);assert a,(file,name,G(task,"imported_object_paths"))
    assets.append(a)
    return a

textures={};materials={}
# Preserve stone/paving texel size on SplineMesh deformation. Local UVs remain for
# sculpted dressings/metal whose UV islands follow the authored geometry.
WORLD_SIZES={"Ashlar":(610,610,400),"Foot":(610,610,400),"Paving":(610,648,400)}
for family in MAT_NAMES:
    if family not in used:continue
    for kind in ("BaseColor","NormalDX","ORM"):
        t=import_asset(ART/"Maps"/(family+"_"+kind+".png"),BASE+"/Textures","T_Fortress_"+family+"_"+kind)
        assert isinstance(t,u.Texture2D)
        if kind=="NormalDX":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP)
            S(t,"srgb",False);S(t,"flip_green_channel",False)
        elif kind=="ORM":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS);S(t,"srgb",False)
        else:S(t,"srgb",True)
        textures[family,kind]=t
    m=tools.create_asset("M_Fortress_"+family,BASE+"/Materials",u.Material,u.MaterialFactoryNew())
    assert m;assets.append(m)
    def node(kind,x,y):return ml.create_material_expression(m,getattr(u,"MaterialExpression"+kind),x,y)
    def prop(a,out,p):assert ml.connect_material_property(a,out,getattr(u.MaterialProperty,p)),(family,p)
    def link(a,out,b,inp):assert ml.connect_material_expressions(a,out,b,inp),(family,a.get_name(),out,b.get_name(),inp)
    if family in WORLD_SIZES:
        dims=WORLD_SIZES[family];size=node("Constant3Vector",-1400,-500)
        S(size,"constant",u.LinearColor(*dims,1))
        def sample(k,y,sampler,normal=False):
            t=node("TextureObject",-1400,y);S(t,"texture",textures[family,k])
            S(t,"sampler_type",getattr(u.MaterialSamplerType,sampler))
            f=node("MaterialFunctionCall",-1000,y);name="WorldAlignedNormal" if normal else "WorldAlignedTexture"
            func=u.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/"+name+"."+name);assert func
            if hasattr(f,"set_material_function"):f.set_material_function(func)
            else:S(f,"material_function",func)
            if hasattr(f,"update_from_function_resource"):f.update_from_function_resource()
            link(t,"",f,"TextureObject");link(size,"",f,"TextureSize")
            return f
        color=sample("BaseColor",-350,"SAMPLERTYPE_COLOR")
        norm=sample("NormalDX",50,"SAMPLERTYPE_NORMAL",True)
        orm=sample("ORM",450,"SAMPLERTYPE_MASKS")
        prop(color,"XYZ Texture","MP_BASE_COLOR");prop(norm,"XYZ Texture","MP_NORMAL")
        for i,pname in enumerate(("MP_AMBIENT_OCCLUSION","MP_ROUGHNESS","MP_METALLIC")):
            ch=node("ComponentMask",-450,400+i*160)
            for j,c in enumerate(("r","g","b","a")):S(ch,c,i==j)
            link(orm,"XYZ Texture",ch,"");prop(ch,"",pname)
    else:
        def sample(k,x,y,sampler):
            t=node("TextureSample",x,y);S(t,"texture",textures[family,k]);S(t,"sampler_type",getattr(u.MaterialSamplerType,sampler));return t
        prop(sample("BaseColor",-700,-300,"SAMPLERTYPE_COLOR"),"RGB","MP_BASE_COLOR")
        prop(sample("NormalDX",-700,-50,"SAMPLERTYPE_NORMAL"),"RGB","MP_NORMAL")
        orm=sample("ORM",-700,250,"SAMPLERTYPE_MASKS")
        prop(orm,"R","MP_AMBIENT_OCCLUSION");prop(orm,"G","MP_ROUGHNESS");prop(orm,"B","MP_METALLIC")
    S(m,"used_with_instanced_static_meshes",True);S(m,"used_with_spline_meshes",True)
    ml.recompile_material(m);materials[family]=m

meshes={}
xyz=lambda v:(v.x,v.y,v.z)
for key in keys:
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),
                ("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene_unit",True),
                ("auto_generate_collision",False),("vertex_color_import_option",u.VertexColorImportOption.REPLACE)):S(d,k,v)
    # No Nanite during first compatibility/collision pass of deforming modules.
    try:S(d,"build_nanite",False)
    except Exception:pass
    mesh=import_asset(source_files[key],BASE+"/Meshes","SM_Fortress_"+key,ui)
    bounds=mesh.get_bounding_box();expected=tuple(float(q)*100 for q in manifest[key]["size_m"])
    assert max(abs(a-b) for a,b in zip(xyz(bounds.max-bounds.min),expected))<.25,(key,bounds,expected)
    if key.startswith("Core610"):lo=(-305,-384,-300);hi=(305,384,2340)
    elif key.startswith("Parapet610"):lo=(-305,-384,0);hi=(305,384,160)
    elif key=="Foundation610":lo=(-305,-384,-1800);hi=(305,384,0)
    else:lo=hi=None
    if lo is not None:
        assert max(abs(a-b) for a,b in zip(xyz(bounds.min)+xyz(bounds.max),lo+hi))<.25,(key,bounds,lo,hi)
    mat_slots=G(mesh,"static_materials");matched=[]
    assert len(mat_slots)==len(manifest[key]["materials"]),(key,mat_slots,manifest[key]["materials"])
    for i,slot in enumerate(mat_slots):
        names=[str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name"))]
        family=next((x for x in names if x in materials),None)
        assert family is not None,(key,i,names)
        mesh.set_material(i,materials[family]);matched.append(family)
    assert set(matched)==set(manifest[key]["materials"]),(key,matched)
    # Retain exact, low-poly authored collision shape in editor/cooked-data
    # creation (USplineMeshComponent deforms this mesh's triangle vertices).
    # Cooked runtime regeneration is not claimed by editor/SIE validation.
    old_names={
        "Core610_Straight":"SM_HOE_Wall_Core610_Proto",
        "Core610_Curve":"SM_HOE_Wall_Core610_CurveProto",
        "Parapet610_StraightA":"SM_HOE_Wall_Parapet610_Proto",
        "Parapet610_StraightB":"SM_HOE_Wall_Parapet610_Proto",
        "Parapet610_CurveA":"SM_HOE_Wall_Parapet610_CurveProto",
        "Parapet610_CurveB":"SM_HOE_Wall_Parapet610_CurveProto"}
    if key in old_names:
        proto=u.load_asset("/Game/HOE/Editor/Tools/TowerPrototype/"+old_names[key]);assert proto
        b0=proto.get_bounding_box()
        assert max(abs(a-b) for a,b in zip(xyz(bounds.min)+xyz(bounds.max),xyz(b0.min)+xyz(b0.max)))<.25
        S(mesh,"complex_collision_mesh",proto)
        assert G(mesh,"complex_collision_mesh")==proto
        print("HOE FORTRESS PROXY COLLISION",key,"visual triangles",mesh.get_num_triangles(0),"proxy triangles",proto.get_num_triangles(0))
    body=G(mesh,"body_setup");assert body,key
    S(body,"collision_trace_flag",u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    ns=smes.get_nanite_settings(mesh)
    if G(ns,"enabled"):S(ns,"enabled",False);smes.set_nanite_settings(mesh,ns,True)
    assert not G(smes.get_nanite_settings(mesh),"enabled")
    meshes[key]=mesh
    print("HOE FORTRESS IMPORT",key,xyz(bounds.min),xyz(bounds.max),matched)
for asset in assets:assert eal.save_loaded_asset(asset,False),asset
assert level.save_current_level()

variant=eal.duplicate_asset(SOURCE,VARIANT)
assert variant and variant.get_path_name()==VARIANT+".BP_HOE_FortressWallSpline_Detailed"
if hasattr(u,"BlueprintEditorLibrary"):u.BlueprintEditorLibrary.compile_blueprint(variant)
api=u.HOEForgeboxFortressWallAuthoring
art=tuple(meshes[k] for k in PRIMARY)
def ok(r):return isinstance(r,str) or r is True or (isinstance(r,tuple) and len(r)>0 and r[0] is True)
def check(r):assert ok(r),r;return r[-1] if isinstance(r,tuple) else r

check(api.inspect_wall_variant(variant,*art,False))
check(api.configure_wall_variant(variant,*art,False))
check(api.inspect_wall_variant(variant,*art,True))
assert eal.save_loaded_asset(variant,False)
print("HOE FORTRESS IMPORT AND OPT-IN VARIANT PASS",len(meshes),len(materials),len(textures))
