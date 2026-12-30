"""Import exact steam_pipe independent art modules. New assets only."""
import unreal as u,json
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and "Forgebox_StairArtTest" in w.get_path_name()
src=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\steam_pipe\02_Final")
manifest=json.loads((src/"manifest.json").read_text(encoding="utf-8"))
parts=("PipeBody","Flange","Elbow90","Valve","Stem","Handwheel","Bracket","Stand");families=("Copper","Seal","Steel","Bright","Brass")
assert set(manifest)==set(parts)
base="/Game/HOE/Art/Infrastructure/Forgebox/SteamPipe"
assert not eal.does_directory_exist(base) or not eal.list_assets(base,recursive=True),"Refuse replacing existing kit; inspect partial result first"
assets=[]
def import_asset(file,path,name,ui=None):
    task=u.AssetImportTask()
    for k,v in (("filename",str(file)),("destination_path",path),("destination_name",name),("automated",True),("replace_existing",False),("save",False)):S(task,k,v)
    if ui:S(task,"options",ui);S(task,"factory",u.FbxFactory())
    tools.import_asset_tasks([task]);a=u.load_asset(path+"/"+name);assert a,(file,path,name,G(task,"imported_object_paths"))
    assets.append(a);return a
tex={};materials={}
for family in families:
    for kind in ("BaseColor","NormalDX","ORM"):
        name="T_SteamPipe_"+family+"_"+kind
        t=import_asset(src/"Maps"/(family+"_"+kind+".png"),base+"/Textures",name);assert isinstance(t,u.Texture2D)
        if kind=="NormalDX":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(t,"srgb",False);S(t,"flip_green_channel",False)
        elif kind=="ORM":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS);S(t,"srgb",False)
        else:S(t,"srgb",True)
        tex[family,kind]=t
    m=tools.create_asset("M_SteamPipe_"+family,base+"/Materials",u.Material,u.MaterialFactoryNew());assert m;assets.append(m)
    def sample(k,x,y,sampler):
        n=ml.create_material_expression(m,u.MaterialExpressionTextureSample,x,y);S(n,"texture",tex[family,k]);S(n,"sampler_type",getattr(u.MaterialSamplerType,sampler));return n
    def prop(a,out,p):assert ml.connect_material_property(a,out,getattr(u.MaterialProperty,p)),p
    prop(sample("BaseColor",-700,-300,"SAMPLERTYPE_COLOR"),"RGB","MP_BASE_COLOR")
    prop(sample("NormalDX",-700,-50,"SAMPLERTYPE_NORMAL"),"RGB","MP_NORMAL")
    orm=sample("ORM",-700,250,"SAMPLERTYPE_MASKS")
    prop(orm,"R","MP_AMBIENT_OCCLUSION");prop(orm,"G","MP_ROUGHNESS");prop(orm,"B","MP_METALLIC")
    S(m,"used_with_instanced_static_meshes",True)
    if family=="Copper":S(m,"used_with_spline_meshes",True)
    ml.recompile_material(m);materials[family]=m
meshes={}
for key in parts:
    entry=manifest[key];path=src/entry["fbx"]
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene_unit",True),("auto_generate_collision",key=="PipeBody"),("vertex_color_import_option",u.VertexColorImportOption.REPLACE)):S(d,k,v)
    mesh=import_asset(path,base+"/Meshes","SM_SteamPipe_"+key,ui)
    bounds=mesh.get_bounding_box();size=bounds.max-bounds.min
    expected=[q*100 for q in entry["size_m"]]
    err=max(abs(v-e) for v,e in zip((size.x,size.y,size.z),expected));assert err<.2,(key,size,expected)
    lo,hi=entry["bounds_local_m"]
    # Blender Y reflected by Unreal FBX; these modules have symmetric Y.
    want=(-100*hi[1],-100*lo[1]);assert max(abs(bounds.min.x-lo[0]*100),abs(bounds.max.x-hi[0]*100),abs(bounds.min.z-lo[2]*100),abs(bounds.max.z-hi[2]*100),abs(bounds.min.y-want[0]),abs(bounds.max.y-want[1]))<.2,(key,bounds,lo,hi)
    used=[];slots=G(mesh,"static_materials");assert len(slots)==len(entry["materials"])
    for i,slot in enumerate(slots):
        names=[str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name"))]
        match=next((x for x in names if x in materials),None);assert match,(key,i,names)
        mesh.set_material(i,materials[match]);used.append(match)
    assert set(used)==set(entry["materials"]);meshes[key]=mesh
    print("HOE STEAMPIPE KIT MESH",key,size,err,"bounds",bounds.min,bounds.max)
for a in assets:assert eal.save_loaded_asset(a,False),a
print("HOE STEAMPIPE KIT IMPORT PASS",len(meshes),len(materials),len(tex))
