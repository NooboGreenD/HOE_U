"""Import the original artist road PBR tiles and exact mini-fence modules in a separate new content folder only."""
import unreal as u,json
from pathlib import Path
BASE="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles";SRC=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\road_profiles_art")
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
assert not eal.does_directory_exist(BASE) or not eal.list_assets(BASE,recursive=True),"Refusing existing road profile art"
meta=json.loads((SRC/"manifest.json").read_text());assert meta["units"]=="m" and meta["tile_m"]==2 and meta["profile_format"]=="default deck width, single shoulder width. No baked wheel tracks."
new=[];materials={};meshes={}

def imp(file,folder,name,options=None):
    assert file.is_file() and not eal.does_asset_exist(folder+"/"+name)
    t=u.AssetImportTask()
    for k,v in (("filename",str(file)),("destination_path",folder),("destination_name",name),("automated",True),("replace_existing",False),("save",False)):S(t,k,v)
    if options:S(t,"options",options)
    assets.import_asset_tasks([t]);a=u.load_asset(folder+"/"+name);assert a,(file,G(t,"imported_object_paths"));new.append(a);return a
for key,source in (("Cobble","Paving"),("Gravel","Gravel"),("Dirt","Ruts"),("Footpath","Path"),("Shoulder","Shoulder")):
    m=assets.create_asset("M_RoadProfile_"+key,BASE+"/Materials",u.Material,u.MaterialFactoryNew());assert m;new.append(m);nodes={}
    for i,k in enumerate(("BaseColor","NormalDX","ORM")):
        t=imp(SRC/(source+"_"+k+".png"),BASE+"/Textures","T_RoadProfile_"+key+"_"+k);assert isinstance(t,u.Texture2D)
        S(t,"srgb",k=="BaseColor")
        if k=="NormalDX":S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(t,"flip_green_channel",False)
        if k=="ORM":S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS)
        n=ml.create_material_expression(m,u.MaterialExpressionTextureSample,-500,i*190-200);assert n;S(n,"texture",t);S(n,"sampler_type",getattr(u.MaterialSamplerType,{"BaseColor":"SAMPLERTYPE_COLOR","NormalDX":"SAMPLERTYPE_NORMAL","ORM":"SAMPLERTYPE_MASKS"}[k]));nodes[k]=n
    for k,o,p in (("BaseColor","RGB","MP_BASE_COLOR"),("NormalDX","RGB","MP_NORMAL"),("ORM","R","MP_AMBIENT_OCCLUSION"),("ORM","G","MP_ROUGHNESS"),("ORM","B","MP_METALLIC")):
        assert ml.connect_material_property(nodes[k],o,getattr(u.MaterialProperty,p))
    ml.recompile_material(m);materials[key]=m;print("HOE ROAD ART PBR",key,"2m physical repeat",len(nodes))
# Artist's fence Blender material was procedural preview only; reuse the already verified original wood PBR read-only.
wood=u.load_asset("/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Materials/M_RiverBankArt_Drift");assert wood
for key,data in meta["parts"].items():
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    # Actual first import measured yaw90 produced +Y, so this artist pack uses force front X with yaw0; strict bounds below verify.
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene",True),("convert_scene_unit",True),("force_front_x_axis",True),("import_rotation",u.Rotator(yaw=0.)),("auto_generate_collision",False),("normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):S(d,k,v)
    try:S(d,"build_nanite",False)
    except Exception:pass
    m=imp(SRC/(key+".fbx"),BASE+"/Meshes","SM_RoadProfile_Fence_"+key,ui);assert isinstance(m,u.StaticMesh)
    b=m.get_bounding_box();actual=[b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z];expected=[v*100. for pair in data["bounds"] for v in pair];err=max(abs(x-y) for x,y in zip(actual,expected))
    assert err<.08,(key,actual,expected,err,"reject incorrect orientation/pivot")
    assert m.get_num_triangles(0)==data["tris"],(key,m.get_num_triangles(0),data["tris"])
    slots=G(m,"static_materials");assert len(slots)==1;oldslot=str(G(slots[0],"imported_material_slot_name"));assert oldslot in ("Upright","Beam"),oldslot
    m.set_material(0,wood);meshes[key]=m;print("HOE ROAD ART FENCE MESH",key,"bounds cm",actual,"max error cm",err,"tris",m.get_num_triangles(0),"material",wood.get_name())
assert len(new)==23 and len(materials)==5 and len(meshes)==3
for a in new:assert eal.save_loaded_asset(a,False),a
print("HOE ROAD ART IMPORT PASS",len(meshes),len(materials),15,"textures, exact X rail and ground datum")

