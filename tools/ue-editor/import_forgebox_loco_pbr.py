"""Transfer verified local-UV PBRs to a separate R479 visual kit, never modify preview assets."""
import unreal as u,json
from pathlib import Path
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();assert w and "Forgebox_IntegratedRailTest" in w.get_path_name()
root=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox")
src=root/"loco_pbr_transfer";mapping=json.loads((src/"mapping.json").read_text(encoding="utf-8"));parts=mapping["parts"];spec=mapping["slots"]
oldbase="/Game/HOE/Editor/Tools/ForgeboxMeasurements/RigidPreview/SM_Forgebox_Loco07_Preview_"
base="/Game/HOE/Art/Transportation/Forgebox/VeinLocomotiveR479";mp=base+"/Materials";assets=[]
assert not eal.does_directory_exist(base) or not eal.list_assets(base,recursive=True),"Already used; inspect partial result rather than overwrite"
def imp(file,folder,name,ui=None):
    t=u.AssetImportTask()
    for k,v in (("filename",str(file.resolve())),("destination_path",folder),("destination_name",name),("automated",True),("replace_existing",False),("save",False)):S(t,k,v)
    if ui:S(t,"options",ui);S(t,"factory",u.FbxFactory())
    tools.import_asset_tasks([t]);a=u.load_asset(folder+"/"+name);assert a,(file,name,G(t,"imported_object_paths"));assets.append(a);return a
def create(name,cls,factory):
    a=tools.create_asset(name,mp,cls,factory);assert a;assets.append(a);return a
def node(m,k,x,y):return ml.create_material_expression(m,getattr(u,"MaterialExpression"+k),x,y)
def link(a,out,b,inp):assert ml.connect_material_expressions(a,out,b,inp),(a,out,b,inp)
def prop(a,out,p):assert ml.connect_material_property(a,out,getattr(u.MaterialProperty,p)),p
def scalar(m,n,v,x,y):
    a=node(m,"ScalarParameter",x,y);S(a,"parameter_name",n);S(a,"default_value",v);return a
def vector(m,n,v,x,y):
    a=node(m,"VectorParameter",x,y);S(a,"parameter_name",n);S(a,"default_value",u.LinearColor(*v,1.));return a
tex={};masters={}
for family,files in mapping["families"].items():
    for k,file in files.items():
        t=imp(src/file,base+"/Textures","T_Loco07_"+family+"_"+k);assert isinstance(t,u.Texture2D)
        if k=="NormalDX":S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(t,"srgb",False);S(t,"flip_green_channel",False)
        elif k=="ORM":S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS);S(t,"srgb",False)
        else:S(t,"srgb",True)
        tex[family,k]=t
    m=create("M_Loco07_"+family,u.Material,u.MaterialFactoryNew());masters[family]=m
    uv=node(m,"TextureCoordinate",-1250,-600);scale=scalar(m,"UVScale",1.,-1250,-400);uvmul=node(m,"Multiply",-1050,-500);link(uv,"",uvmul,"A");link(scale,"",uvmul,"B")
    def sample(k,x,y,sampler):
        n=node(m,"TextureSample",x,y);S(n,"texture",tex[family,k]);S(n,"sampler_type",getattr(u.MaterialSamplerType,sampler));link(uvmul,"",n,"UVs");return n
    bc=sample("BaseColor",-820,-300,"SAMPLERTYPE_COLOR");normal=sample("NormalDX",-820,100,"SAMPLERTYPE_NORMAL");orm=sample("ORM",-820,400,"SAMPLERTYPE_MASKS")
    tint=vector(m,"Tint",(1.,1.,1.),-820,-550);c=node(m,"Multiply",-450,-350);link(bc,"RGB",c,"A");link(tint,"RGB",c,"B");prop(c,"","MP_BASE_COLOR");prop(normal,"RGB","MP_NORMAL");prop(orm,"R","MP_AMBIENT_OCCLUSION")
    r=scalar(m,"RoughnessAdd",0.,-820,650);add=node(m,"Add",-450,450);link(orm,"G",add,"A");link(r,"",add,"B");sat=node(m,"Saturate",-220,450);link(add,"",sat,"");prop(sat,"","MP_ROUGHNESS")
    multiplier=scalar(m,"MetallicMultiplier",1.,-820,850);mul=node(m,"Multiply",-450,750);link(orm,"B",mul,"A");link(multiplier,"",mul,"B");sat=node(m,"Saturate",-220,750);link(mul,"",sat,"");prop(sat,"","MP_METALLIC")
    ml.recompile_material(m);print("HOE LOCO PBR MASTER",family,ml.get_num_material_expressions(m))
# Glass independent legacy translucent surface, not baked into opaque material or vein. No refraction until visual check.
for name in ("face","glass"):
    s=spec[name];m=create("M_Loco07_"+name,u.Material,u.MaterialFactoryNew());masters[name]=m
    tint=vector(m,"Tint",s.get("color_linear",s.get("tint_linear")),-650,-250);prop(tint,"RGB","MP_BASE_COLOR")
    prop(scalar(m,"Roughness",s["roughness"],-650,0),"","MP_ROUGHNESS");prop(scalar(m,"Metallic",s["metallic"],-650,150),"","MP_METALLIC")
    if name=="glass":
        S(m,"blend_mode",u.BlendMode.BLEND_TRANSLUCENT)
        S(m,"translucency_lighting_mode",u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        prop(scalar(m,"Opacity",s["opacity"],-650,300),"","MP_OPACITY")
    ml.recompile_material(m)
materials={}
for part in ("Body","WheelFront","WheelRear","RodLeft","RodRight"):
    for e in parts[part]["per_slot"]:
        name=e["slot"];s=spec[name];scale=e["UV0_scale"]
        key=(name,scale)
        if key in materials:continue
        if scale is None:materials[key]=masters[name];continue
        suffix="_Rod" if part.startswith("Rod") else ""
        mi=create("MI_Loco07_"+name+suffix,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        ml.set_material_instance_parent(mi,masters[s["family"]]);ml.update_material_instance(mi)
        values={"UVScale":scale,"RoughnessAdd":s["roughness_add"],"MetallicMultiplier":s["metallic_multiplier"]}
        sv=[]
        for n,val in values.items():
            v=u.ScalarParameterValue();i=u.MaterialParameterInfo();S(i,"name",n);S(v,"parameter_info",i);S(v,"parameter_value",val);sv.append(v)
        S(mi,"scalar_parameter_values",sv)
        vv=u.VectorParameterValue();i=u.MaterialParameterInfo();S(i,"name","Tint");S(vv,"parameter_info",i);S(vv,"parameter_value",u.LinearColor(*s["tint_linear"],1.));S(mi,"vector_parameter_values",[vv]);ml.update_material_instance(mi)
        for n,val in values.items():assert abs(ml.get_material_instance_scalar_parameter_value(mi,n)-val)<.001,(key,n,val)
        a=ml.get_material_instance_vector_parameter_value(mi,"Tint");assert max(abs(x-y) for x,y in zip((a.r,a.g,a.b),s["tint_linear"]))<.001,key
        materials[key]=mi
meshes={}
for key in ("Body","WheelFront","WheelRear","RodLeft","RodRight"):
    entry=parts[key];old=u.load_asset(oldbase+key);assert old
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",100.),("auto_generate_collision",False),("vertex_color_import_option",u.VertexColorImportOption.REPLACE),("normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):S(d,k,v)
    mesh=imp(src/entry["path"],base+"/Meshes","SM_Loco07_PBR_"+key,ui);b=mesh.get_bounding_box();a=old.get_bounding_box()
    err=max(abs(x-y) for p,q in ((a.min,b.min),(a.max,b.max)) for x,y in zip((p.x,p.y,p.z),(q.x,q.y,q.z)))
    assert err<.1,(key,a,b,err)
    actual=[];slots=G(mesh,"static_materials");by_name={e["slot"]:e for e in entry["per_slot"]}
    for i,slot in enumerate(slots):
        names=[str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name"))];n=next((x for x in names if x in by_name),None)
        assert n,(key,i,names);m=materials[n,by_name[n]["UV0_scale"]];mesh.set_material(i,m);actual.append(n)
    assert set(actual)==set(entry["slots"]),(key,actual,entry["slots"]);meshes[key]=mesh
    print("HOE LOCO PBR PART",key,err,b.min,b.max,actual)
# Existing vein, with its tested MID and vertex colors, deliberately unchanged.
vein=u.load_asset(oldbase+"Vein");assert vein
for a in assets:assert eal.save_loaded_asset(a,False),a
print("HOE LOCO PBR IMPORT PASS",len(meshes),len(tex),len(masters),len(materials),vein.get_path_name())
