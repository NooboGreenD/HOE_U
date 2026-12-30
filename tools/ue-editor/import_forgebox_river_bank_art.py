"""Import the original artist's river-bank meshes and separate PBR texture set. New asset folder only."""
import unreal as u,json
from pathlib import Path
BASE="/Game/HOE/Art/Environment/Forgebox/RiverBankArt"
SRC=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\river_bank_art")
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
assert not eal.does_directory_exist(BASE) or not eal.list_assets(BASE,recursive=True),"Refusing existing art assets"
manifest=json.loads((SRC/"manifest.json").read_text());assert manifest["units"]=="m" and manifest["pivot"]=="bottom XY center"
new=[];materials={};meshes={}
def imp(file,folder,name,options=None):
    assert file.is_file() and not eal.does_asset_exist(folder+"/"+name)
    t=u.AssetImportTask()
    for k,v in (("filename",str(file)),("destination_path",folder),("destination_name",name),("automated",True),("replace_existing",False),("save",False)):S(t,k,v)
    if options:S(t,"options",options)
    assets.import_asset_tasks([t]);a=u.load_asset(folder+"/"+name);assert a,(file,G(t,"imported_object_paths"));new.append(a);return a
for slot in ("Slate","Granite","Silt","Drift"):
    m=assets.create_asset("M_RiverBankArt_"+slot,BASE+"/Materials",u.Material,u.MaterialFactoryNew());assert m;new.append(m);nodes={}
    for i,k in enumerate(("BaseColor","NormalDX","ORM")):
        t=imp(SRC/(slot+"_"+k+".png"),BASE+"/Textures","T_RiverBankArt_"+slot+"_"+k);assert isinstance(t,u.Texture2D)
        S(t,"srgb",k=="BaseColor")
        if k=="NormalDX":S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(t,"flip_green_channel",False)
        if k=="ORM":S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS)
        n=ml.create_material_expression(m,u.MaterialExpressionTextureSample,-500,i*190-200);assert n;S(n,"texture",t);S(n,"sampler_type",getattr(u.MaterialSamplerType,{"BaseColor":"SAMPLERTYPE_COLOR","NormalDX":"SAMPLERTYPE_NORMAL","ORM":"SAMPLERTYPE_MASKS"}[k]));nodes[k]=n
    for k,o,p in (("BaseColor","RGB","MP_BASE_COLOR"),("NormalDX","RGB","MP_NORMAL"),("ORM","R","MP_AMBIENT_OCCLUSION"),("ORM","G","MP_ROUGHNESS"),("ORM","B","MP_METALLIC")):
        assert ml.connect_material_property(nodes[k],o,getattr(u.MaterialProperty,p))
    S(m,"used_with_instanced_static_meshes",True);ml.recompile_material(m);materials[slot]=m
    print("HOE RIVER BANK ART PBR",slot,len(nodes))
for key,data in manifest["modules"].items():
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene",True),("convert_scene_unit",True),("auto_generate_collision",False),("normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):S(d,k,v)
    try:S(d,"build_nanite",False)
    except Exception:pass
    m=imp(SRC/(key+".fbx"),BASE+"/Meshes","SM_RiverBankArt_"+key,ui);assert isinstance(m,u.StaticMesh)
    b=m.get_bounding_box();size=b.max-b.min;original=[v*100. for v in data["size_m"]]
    actual=sorted((size.x,size.y))+[size.z];expected=sorted(original[:2])+[original[2]]
    err=max(abs(p-q) for p,q in zip(actual,expected));assert err<.65,(key,actual,expected,err)
    assert abs(b.min.z)<.25 and abs(b.min.x+b.max.x)<.65 and abs(b.min.y+b.max.y)<.65,(key,b)
    assert m.get_num_triangles(0)==data["tris"],(key,m.get_num_triangles(0),data["tris"])
    used=[]
    for i,slot in enumerate(G(m,"static_materials")):
        names=(str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name")))
        family=next((x for x in names if x in materials),None);assert family,(key,names)
        m.set_material(i,materials[family]);used.append(family)
    assert set(used)==set(data["slots"]),(key,used,data["slots"])
    meshes[key]=m;print("HOE RIVER BANK ART MESH",key,"cm",actual,"pivot error",b.min.z,"max dimension error cm",err,"tris",m.get_num_triangles(0),"materials",used)
assert len(meshes)==6 and len(new)==22
for a in new:assert eal.save_loaded_asset(a,False),a
print("HOE RIVER BANK ART IMPORT PASS",len(meshes),len(materials),len(new)-len(meshes)-len(materials),"textures")

