"""Opt-in 03 texture version on copies of the verified 02 geometry."""
import unreal as u
from pathlib import Path
BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
VAR=BASE+"/BP_HOE_FortressWallSpline_Detailed"
PFX=BASE+"/Meshes/SM_Fortress_"
ART=Path(r"D:\HOEForgeboxBuilds\Forgebox_FortressDetail_WeatheredSnapshot_20261229")
keys=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")
MAT_NAMES=("Ashlar","Paving","Dress","Foot","Crown")
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
assert not (eal.does_directory_exist(BASE+"/Weathered") and eal.list_assets(BASE+"/Weathered",recursive=True)),"03 asset set already present; refuse overwrite."
variant=u.load_asset(VAR);assert variant
old=[u.load_asset(PFX+k) for k in keys];assert all(old)
api=u.HOEForgeboxFortressWallAuthoring
def ok(r):return isinstance(r,str) or r is True or (isinstance(r,tuple) and len(r)>0 and r[0] is True)
def check(r):assert ok(r),r;return r[-1] if isinstance(r,tuple) else r
print("HOE FORTRESS WEATHERED BEFORE",check(api.inspect_wall_variant(variant,*old,True)))
# Preserve the actual gameplay-verified 02 Blueprint as an independent checkpoint.
backup=VAR+"_02Verified";assert not eal.does_asset_exist(backup),backup
backup_obj=eal.duplicate_asset(VAR,backup);assert backup_obj and backup_obj!=variant
assert eal.save_loaded_asset(backup_obj,False)
print("HOE FORTRESS 02 VERIFIED BACKUP",backup_obj.get_path_name())
assets=[];textures={};materials={}
WORLD_SIZES={"Ashlar":(610,610,400),"Foot":(610,610,400),"Paving":(610,648,400)}
for family in MAT_NAMES:
    for kind in ("BaseColor","NormalDX","ORM"):
        name="T_Fortress_Weathered_"+family+"_"+kind
        file=ART/(family+"_"+kind+".png");assert file.is_file(),file
        path=BASE+"/Weathered/Textures"
        task=u.AssetImportTask()
        for k,v in (("filename",str(file)),("destination_path",path),("destination_name",name),
                    ("automated",True),("replace_existing",False),("save",False)):S(task,k,v)
        tools.import_asset_tasks([task]);t=u.load_asset(path+"/"+name);assert isinstance(t,u.Texture2D)
        assets.append(t)
        if kind=="NormalDX":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP)
            S(t,"srgb",False);S(t,"flip_green_channel",False)
        elif kind=="ORM":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS);S(t,"srgb",False)
        else:S(t,"srgb",True)
        textures[family,kind]=t
    m=tools.create_asset("M_Fortress_Weathered_"+family,BASE+"/Weathered/Materials",u.Material,u.MaterialFactoryNew())
    assert m;assets.append(m)
    def node(kind,x,y):return ml.create_material_expression(m,getattr(u,"MaterialExpression"+kind),x,y)
    def prop(a,out,p):assert ml.connect_material_property(a,out,getattr(u.MaterialProperty,p)),(family,p)
    def link(a,out,b,inp):assert ml.connect_material_expressions(a,out,b,inp),(family,a.get_name(),out,b.get_name(),inp)
    if family in WORLD_SIZES:
        size=node("Constant3Vector",-1400,-500);S(size,"constant",u.LinearColor(*WORLD_SIZES[family],1))
        def sample(k,y,sampler,normal=False):
            t=node("TextureObject",-1400,y);S(t,"texture",textures[family,k])
            S(t,"sampler_type",getattr(u.MaterialSamplerType,sampler))
            f=node("MaterialFunctionCall",-1000,y);name="WorldAlignedNormal" if normal else "WorldAlignedTexture"
            func=u.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/"+name+"."+name);assert func
            if hasattr(f,"set_material_function"):f.set_material_function(func)
            else:S(f,"material_function",func)
            if hasattr(f,"update_from_function_resource"):f.update_from_function_resource()
            link(t,"",f,"TextureObject");link(size,"",f,"TextureSize");return f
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
candidate=[]
for key,original in zip(keys,old):
    path=PFX+key+"_Weathered";assert not eal.does_asset_exist(path),path
    copy=eal.duplicate_asset(PFX+key,path);assert copy and copy!=original
    assert copy.get_num_triangles(0)==original.get_num_triangles(0)
    assert copy.get_num_vertices(0)==original.get_num_vertices(0)
    a=original.get_bounding_box();b=copy.get_bounding_box()
    assert (a.min.x,a.min.y,a.min.z,a.max.x,a.max.y,a.max.z)==(b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z)
    assert G(copy,"complex_collision_mesh")==G(original,"complex_collision_mesh")
    assert len(G(copy,"static_materials"))==len(G(original,"static_materials"))
    for i,slot in enumerate(G(copy,"static_materials")):
        current=original.get_material(i);n=current.get_name().removeprefix("M_Fortress_")
        assert n in materials,(key,i,n)
        copy.set_material(i,materials[n]);assert original.get_material(i)==current
    candidate.append(copy);assets.append(copy)
    print("HOE FORTRESS WEATHERED COPY",key,original.get_path_name(),copy.get_path_name(),copy.get_num_triangles(0),copy.get_num_vertices(0),"bounds and collision unchanged")
for a in assets:assert eal.save_loaded_asset(a,False),a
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
    rebuild();validate();assert eal.save_loaded_asset(variant,False)
    print("HOE FORTRESS WEATHERED INTEGRATION PASS",len(candidate),len(materials),len(textures))
except Exception:
    if ok(api.inspect_wall_variant(variant,*candidate,True)):check(api.configure_wall_variant(variant,*candidate,True))
    if not ok(api.inspect_wall_variant(variant,*old,True)):check(api.configure_wall_variant(variant,*old,False))
    check(api.inspect_wall_variant(variant,*old,True));rebuild()
    assert level.save_current_level() and eal.save_loaded_asset(variant,False)
    print("HOE FORTRESS WEATHERED REVERTED")
    raise
