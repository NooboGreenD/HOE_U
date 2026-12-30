"""Import authored stair modules, flattened rail adapter and 3 PBR materials, new assets only."""
import unreal as u,json
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and "Forgebox_IndustrialBridgeTest" in w.get_path_name()
src=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\stone_stairs\02_Final")
manifest=json.loads((src/"manifest.json").read_text(encoding="utf-8"))
parts=("Step","StepCurb","Landing","LandingCurb","Riser","Foundation","Post","Terminal","Rail","Transition","Entry","Exit")
assert set(manifest)==set(parts)
adapter=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\stair_rail_adapter_export");manifest["StraightRail"]=json.loads((adapter/"manifest.json").read_text(encoding="utf-8"))
base="/Game/HOE/Art/Infrastructure/Forgebox/StoneStairs"
assert not eal.does_directory_exist(base) or not eal.list_assets(base,recursive=True),"Refuse replacing existing kit; inspect partial result first"
assets=[]
def import_asset(file,path,name,ui=None):
    task=u.AssetImportTask()
    for k,v in (("filename",str(file)),("destination_path",path),("destination_name",name),("automated",True),("replace_existing",False),("save",False)):S(task,k,v)
    if ui:S(task,"options",ui);S(task,"factory",u.FbxFactory())
    tools.import_asset_tasks([task]);a=u.load_asset(path+"/"+name);assert a,(file,path,name,G(task,"imported_object_paths"))
    assets.append(a);return a
tex={};materials={}
for family in ("Stone","Steel","Wall"):
    for kind in ("BaseColor","NormalDX","ORM"):
        name="T_StoneStairs_"+family+"_"+kind
        t=import_asset(src/"Maps"/(family+"_"+kind+".png"),base+"/Textures",name);assert isinstance(t,u.Texture2D)
        if kind=="NormalDX":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(t,"srgb",False);S(t,"flip_green_channel",False)
        elif kind=="ORM":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS);S(t,"srgb",False)
        else:S(t,"srgb",True)
        tex[family,kind]=t
    m=tools.create_asset("M_StoneStairs_"+family,base+"/Materials",u.Material,u.MaterialFactoryNew());assert m;assets.append(m)
    def node(kind,x,y):return ml.create_material_expression(m,getattr(u,"MaterialExpression"+kind),x,y)
    def sample(k,x,y,sampler):
        n=node("TextureSample",x,y);S(n,"texture",tex[family,k]);S(n,"sampler_type",getattr(u.MaterialSamplerType,sampler));return n
    def prop(a,out,p):assert ml.connect_material_property(a,out,getattr(u.MaterialProperty,p)),(family,p)
    def link(a,out,b,inp):
        assert ml.connect_material_expressions(a,out,b,inp),(a.get_name(),out,b.get_name(),inp)
    if family!="Wall":
        prop(sample("BaseColor",-700,-300,"SAMPLERTYPE_COLOR"),"RGB","MP_BASE_COLOR")
        prop(sample("NormalDX",-700,-50,"SAMPLERTYPE_NORMAL"),"RGB","MP_NORMAL")
        orm=sample("ORM",-700,250,"SAMPLERTYPE_MASKS")
        prop(orm,"R","MP_AMBIENT_OCCLUSION");prop(orm,"G","MP_ROUGHNESS");prop(orm,"B","MP_METALLIC")
    else:
        size=node("Constant3Vector",-1400,-500);S(size,"constant",u.LinearColor(100,100,100,1))
        def world_sample(k,y,sampler,normal=False):
            t=node("TextureObject",-1400,y);S(t,"texture",tex[family,k]);S(t,"sampler_type",getattr(u.MaterialSamplerType,sampler))
            f=node("MaterialFunctionCall",-1000,y)
            name="WorldAlignedNormal" if normal else "WorldAlignedTexture"
            func=u.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/"+name+"."+name);assert func
            if hasattr(f,"set_material_function"):f.set_material_function(func)
            else:S(f,"material_function",func)
            if hasattr(f,"update_from_function_resource"):f.update_from_function_resource()
            if hasattr(ml,"get_material_expression_input_names"):
                print("HOE STAIR WORLD ALIGNED PINS",name,ml.get_material_expression_input_names(f))
            link(t,"",f,"TextureObject");link(size,"",f,"TextureSize")
            return f
        color=world_sample("BaseColor",-350,"SAMPLERTYPE_COLOR")
        norm=world_sample("NormalDX",50,"SAMPLERTYPE_NORMAL",True)
        orm=world_sample("ORM",450,"SAMPLERTYPE_MASKS")
        prop(color,"XYZ Texture","MP_BASE_COLOR");prop(norm,"XYZ Texture","MP_NORMAL")
        for i,pname in enumerate(("MP_AMBIENT_OCCLUSION","MP_ROUGHNESS","MP_METALLIC")):
            channel=node("ComponentMask",-450,400+i*160)
            for j,c in enumerate(("r","g","b","a")):S(channel,c,i==j)
            link(orm,"XYZ Texture",channel,"");prop(channel,"",pname)
        print("HOE STAIR WORLD ALIGNED MATERIAL",family,"100cm texture tile")
    S(m,"used_with_instanced_static_meshes",True);ml.recompile_material(m);materials[family]=m
meshes={}
for key in (*parts,"StraightRail"):
    entry=manifest[key];path=(adapter if key=="StraightRail" else src)/entry["fbx"]
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene_unit",True),("auto_generate_collision",False),("vertex_color_import_option",u.VertexColorImportOption.REPLACE)):S(d,k,v)
    mesh=import_asset(path,base+"/Meshes","SM_StoneStairs_"+key,ui)
    bounds=mesh.get_bounding_box();size=bounds.max-bounds.min
    expected=[q*100 for q in entry["size_m"]]
    err=max(abs(v-e) for v,e in zip((size.x,size.y,size.z),expected));assert err<.2,(key,size,expected)
    lo,hi=entry["bounds_local_m"]
    assert max(abs(bounds.min.x-lo[0]*100),abs(bounds.max.x-hi[0]*100),abs(bounds.min.z-lo[2]*100),abs(bounds.max.z-hi[2]*100),abs(bounds.min.y+hi[1]*100),abs(bounds.max.y+lo[1]*100))<.2,(key,bounds,lo,hi)
    used=[];slots=G(mesh,"static_materials");assert len(slots)==len(entry["materials"])
    for i,slot in enumerate(slots):
        names=[str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name"))]
        match=next((x for x in names if x in materials),None);assert match,(key,i,names)
        mesh.set_material(i,materials[match]);used.append(match)
    assert set(used)==set(entry["materials"]);meshes[key]=mesh
    print("HOE STAIR ART MESH",key,size,err,"bounds",bounds.min,bounds.max)
for a in assets:assert eal.save_loaded_asset(a,False),a
print("HOE STAIR ART IMPORT PASS",len(meshes),len(materials),len(tex))