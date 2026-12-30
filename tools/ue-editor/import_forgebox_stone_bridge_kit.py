"""Import one exact, independently instanced stone bridge kit from verified authored FBX/PBR. New assets only."""
import unreal as u,json,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and "Forgebox_StairTest" in w.get_path_name()
src=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\stone_bridge\03_Final")
manifest=json.loads((src/"manifest.json").read_text(encoding="utf-8"))
matspec=json.loads((src/"materials.json").read_text(encoding="utf-8"))
parts=("Deck","ArchSpan","Parapet","LampPedestal","PierBase","PierShaft","PierCap","Cutwater","Abutment","Wing","WingReturn","LampCorbel")
assert all(k in manifest and "fbx" in manifest[k] and (src/manifest[k]["fbx"]).exists() for k in parts)
base="/Game/HOE/Art/Infrastructure/Forgebox/StoneBridge6m"
assert not eal.does_directory_exist(base) or not eal.list_assets(base,recursive=True), "Refuse replacing existing kit; inspect partial result first"
assets=[]
def import_asset(file,path,name,ui=None):
    task=u.AssetImportTask()
    for k,v in (("filename",str(file)),("destination_path",path),("destination_name",name),("automated",True),("replace_existing",False),("save",False)):S(task,k,v)
    if ui:
        S(task,"options",ui);S(task,"factory",u.FbxFactory())
    tools.import_asset_tasks([task]);a=u.load_asset(path+"/"+name);assert a,(file,path,name,G(task,"imported_object_paths"))
    assets.append(a);return a
tex={}
for family in ("Masonry","Road"):
    for kind in ("BaseColor","NormalDX","ORM"):
        name="T_StoneBridge_"+family+"_"+kind
        t=import_asset(src/"Maps"/(family+"_"+kind+".png"),base+"/Textures",name);assert isinstance(t,u.Texture2D)
        if kind=="NormalDX":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(t,"srgb",False);S(t,"flip_green_channel",False)
        elif kind=="ORM":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS);S(t,"srgb",False)
        else:S(t,"srgb",True)
        tex[family,kind]=t
        print("HOE STONE KIT TEXTURE",name,t.blueprint_get_size_x(),t.blueprint_get_size_y(),G(t,"srgb"),G(t,"compression_settings"))
masters={}
for family in ("Masonry","Road"):
    name="M_StoneBridge_"+family
    m=tools.create_asset(name,base+"/Materials",u.Material,u.MaterialFactoryNew());assert m;assets.append(m)
    def node(kind,x,y):return ml.create_material_expression(m,getattr(u,"MaterialExpression"+kind),x,y)
    def link(a,out,b,inp):assert ml.connect_material_expressions(a,out,b,inp),(a,out,b,inp)
    def prop(a,out,p):assert ml.connect_material_property(a,out,getattr(u.MaterialProperty,p)),p
    def sample(k,x,y,sampler):
        n=node("TextureSample",x,y);S(n,"texture",tex[family,k]);S(n,"sampler_type",getattr(u.MaterialSamplerType,sampler));return n
    color=sample("BaseColor",-900,-300,"SAMPLERTYPE_COLOR")
    normal=sample("NormalDX",-900,200,"SAMPLERTYPE_NORMAL")
    orm=sample("ORM",-900,500,"SAMPLERTYPE_MASKS")
    tint=node("VectorParameter",-900,-550);S(tint,"parameter_name","StoneTint");S(tint,"default_value",u.LinearColor(1,1,1,1))
    mult=node("Multiply",-400,-350);link(color,"RGB",mult,"A");link(tint,"RGB",mult,"B")
    shaded=node("Multiply",-180,-350);link(mult,"",shaded,"A");link(orm,"R",shaded,"B");prop(shaded,"","MP_BASE_COLOR");prop(normal,"RGB","MP_NORMAL")
    prop(orm,"G","MP_ROUGHNESS");prop(orm,"B","MP_METALLIC")
    ml.recompile_material(m);masters[family]=m
materials={}
for key,entry in matspec.items():
    name="MI_StoneBridge_"+key
    m=tools.create_asset(name,base+"/Materials",u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());assert m;assets.append(m)
    ml.set_material_instance_parent(m,masters[entry["maps"]])
    tint=u.LinearColor(*entry["linear_rgb_multiplier"],1.)
    ml.update_material_instance(m)
    result=ml.set_material_instance_vector_parameter_value(m,"StoneTint",tint)
    ml.update_material_instance(m)
    def matches():
        v=ml.get_material_instance_vector_parameter_value(m,"StoneTint")
        return max(abs(a-b) for a,b in zip((v.r,v.g,v.b),entry["linear_rgb_multiplier"]))<.001
    if not matches():
        value=u.VectorParameterValue()
        info=u.MaterialParameterInfo()
        S(info,"name","StoneTint");S(value,"parameter_info",info);S(value,"parameter_value",tint)
        S(m,"vector_parameter_values",[value]);ml.update_material_instance(m)
    assert matches(),(key,result,ml.get_material_instance_vector_parameter_value(m,"StoneTint"))
    ml.update_material_instance(m);materials[key]=m
meshes={}
for key in parts:
    entry=manifest[key];path=src/entry["fbx"]
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene_unit",True),("auto_generate_collision",False),("vertex_color_import_option",u.VertexColorImportOption.REPLACE)):S(d,k,v)
    mesh=import_asset(path,base+"/Meshes","SM_StoneBridge_"+key,ui)
    bounds=mesh.get_bounding_box();size=bounds.max-bounds.min
    expected=entry.get("evaluated_size_m",entry["size_m"]);expected=[q*100 for q in expected]
    err=max(abs(v-e) for v,e in zip((size.x,size.y,size.z),expected));print("HOE STONE KIT MESH",key,size,expected,"error_cm",err)
    assert err<(0.2 if key in ("Deck","ArchSpan","Parapet") else 1.5),(key,size,expected)
    used=[]
    slots=G(mesh,"static_materials");assert len(slots)==len(entry["materials"]),(key,len(slots),entry["materials"])
    for i,slot in enumerate(slots):
        slotnames=[str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name"))]
        match=next((x for x in slotnames if x in materials),None)
        assert match,(key,i,slotnames,entry["materials"])
        mesh.set_material(i,materials[match]);used.append(match)
    assert set(used)==set(entry["materials"]),(key,used,entry["materials"])
    meshes[key]=mesh
roles=u.HOEBridgeKitAnchor
visual=[]
def tf(loc,yaw=0):
    return u.Transform(V(*loc),u.Rotator(yaw=yaw),V(1,1,1))
def add_part(key,role,anchor,entry):
    xyz=entry["xyz_m"];loc=[100*(xyz[0]-anchor),-100*xyz[1],100*xyz[2]];yaw=-entry["yaw_deg"]
    v=u.HOEBridgeKitVisual()
    S(v,"anchor",role);S(v,"mesh",meshes[key]);S(v,"local_transform",tf(loc,yaw));visual.append(v)
for key in ("Deck","ArchSpan","Parapet"):
    for item in manifest[key]["instances"]:
        if abs(item["xyz_m"][0]+6.)<.1:add_part(key,roles.SPAN_CENTER,-6.,item)
for key in ("PierBase","PierShaft","PierCap","Cutwater"):
    for item in manifest[key]["instances"]:
        if abs(item["xyz_m"][0]+3.)<1.6:add_part(key,roles.INTERIOR_BOUNDARY,-3.,item)
for key in ("LampPedestal","LampCorbel"):
    for item in manifest[key]["instances"]:
        if abs(item["xyz_m"][0]+9.)<.2:add_part(key,roles.ALL_BOUNDARIES,-9.,item)
for key in ("Abutment","Wing","WingReturn"):
    for item in manifest[key]["instances"]:
        x=item["xyz_m"][0]
        add_part(key,roles.START if x<0 else roles.END,-9. if x<0 else 9.,item)
# Reconstruct the reference assembly exactly from recipes; compare all local transforms.
def enum_anchors(role,n):
    if role==roles.SPAN_CENTER:return [(i+.5)*600 for i in range(n)]
    if role==roles.INTERIOR_BOUNDARY:return [i*600 for i in range(1,n)]
    if role==roles.ALL_BOUNDARIES:return [i*600 for i in range(n+1)]
    if role==roles.START:return [0]
    return [n*600]
def rounded(x):return round(float(x),2)
expected=sorted((key,rounded(100*(item["xyz_m"][0]+9.)),rounded(-100*item["xyz_m"][1]),rounded(100*item["xyz_m"][2])) for key in parts for item in manifest[key]["instances"])
reverse={m.get_path_name():key for key,m in meshes.items()}
actual=[]
for part in visual:
    key=reverse[G(part,"mesh").get_path_name()];loc=G(part,"local_transform").translation
    for x in enum_anchors(G(part,"anchor"),3):actual.append((key,rounded(loc.x+x),rounded(loc.y),rounded(loc.z)))
assert sorted(actual)==expected,(sorted(actual),expected)
collision=[]
def box(role,loc,size,yaw=0):
    c=u.HOEBridgeKitCollision();S(c,"anchor",role);S(c,"size_cm",V(*size));S(c,"local_transform",tf(loc,yaw));collision.append(c)
box(roles.SPAN_CENTER,(0,0,-12.5),(600.1,640,25))
for sign in (-1,1):box(roles.SPAN_CENTER,(0,sign*310,55),(600.1,20,110))
# Conservative independent support boxes only; arch openings stay clear.
for key in ("PierBase","PierShaft","PierCap","Abutment"):
    for item in manifest[key]["instances"]:
        x=item["xyz_m"][0]
        if key=="Abutment":role=roles.START if x<0 else roles.END;anchor=-9. if x<0 else 9.
        elif abs(x+3.)<1.6:role=roles.INTERIOR_BOUNDARY;anchor=-3.
        else:continue
        pos=item["xyz_m"]
        box(role,(100*(x-anchor),-100*pos[1],100*pos[2]),tuple(q*100 for q in manifest[key]["size_m"]),-item["yaw_deg"])
# At this point all material parameters, mesh dimensions, slots and reference placements
# have been verified. Preserve these independently useful new assets before the kit asset.
for asset in assets:assert eal.save_loaded_asset(asset,False),asset
print("HOE STONE KIT VERIFIED SOURCE ASSETS SAVED",len(assets))
factory=u.DataAssetFactory();S(factory,"data_asset_class",u.HOEBridgeModuleKit)
kit=tools.create_asset("DA_HOE_StoneBridge6m",base,u.HOEBridgeModuleKit,factory);assert kit;assets.append(kit)
for name,value in (("span_length_cm",600.),("clear_width_cm",600.),("foundation_depth_cm",602.),("visual_parts",visual),("collision_parts",collision),("collision_box_mesh",u.load_asset("/Engine/BasicShapes/Cube"))):S(kit,name,value)
valid=kit.validate_kit();print("HOE STONE KIT VALIDATION RESULT",repr(valid));assert (valid[0] if isinstance(valid,tuple) else (valid is True or valid=="")),repr(valid)
for asset in assets:assert eal.save_loaded_asset(asset,False),asset
print("HOE STONE KIT IMPORT PASS",len(meshes),"mesh roles",len(materials),"material instances",len(tex),"textures",len(visual),"visual recipes",len(collision),"collision recipes","3-span placements",len(actual))