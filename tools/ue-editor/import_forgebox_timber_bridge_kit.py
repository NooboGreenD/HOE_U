"""Import exact timber bridge kit; two DataAssets (flat deck or optional stair at start). New assets only."""
import unreal as u,json
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and "Forgebox_ExactBridgeTest" in w.get_path_name()
src=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\timber_bridge\02_Final")
manifest=json.loads((src/"manifest.json").read_text(encoding="utf-8"))
parts=("Span","Panels","MidPost","JointPost","Trestle","Bank","Steps");families=("Wood","Oak","End","Stone","Moss","Iron")
assert set(manifest)==set(parts)
base="/Game/HOE/Art/Infrastructure/Forgebox/TimberBridge4m"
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
        name="T_TimberBridge_"+family+"_"+kind
        t=import_asset(src/"Maps"/(family+"_"+kind+".png"),base+"/Textures",name);assert isinstance(t,u.Texture2D)
        if kind=="NormalDX":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(t,"srgb",False);S(t,"flip_green_channel",False)
        elif kind=="ORM":
            S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS);S(t,"srgb",False)
        else:S(t,"srgb",True)
        tex[family,kind]=t
    m=tools.create_asset("M_TimberBridge_"+family,base+"/Materials",u.Material,u.MaterialFactoryNew());assert m;assets.append(m)
    def sample(k,x,y,sampler):
        n=ml.create_material_expression(m,u.MaterialExpressionTextureSample,x,y);S(n,"texture",tex[family,k]);S(n,"sampler_type",getattr(u.MaterialSamplerType,sampler));return n
    def prop(a,out,p):assert ml.connect_material_property(a,out,getattr(u.MaterialProperty,p)),p
    prop(sample("BaseColor",-700,-300,"SAMPLERTYPE_COLOR"),"RGB","MP_BASE_COLOR")
    prop(sample("NormalDX",-700,-50,"SAMPLERTYPE_NORMAL"),"RGB","MP_NORMAL")
    orm=sample("ORM",-700,250,"SAMPLERTYPE_MASKS")
    prop(orm,"R","MP_AMBIENT_OCCLUSION");prop(orm,"G","MP_ROUGHNESS");prop(orm,"B","MP_METALLIC")
    ml.recompile_material(m);materials[family]=m
meshes={}
for key in parts:
    entry=manifest[key];path=src/entry["fbx"]
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene_unit",True),("auto_generate_collision",False),("vertex_color_import_option",u.VertexColorImportOption.REPLACE)):S(d,k,v)
    mesh=import_asset(path,base+"/Meshes","SM_TimberBridge_"+key,ui)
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
    print("HOE TIMBER KIT MESH",key,size,err,"bounds",bounds.min,bounds.max)
roles=u.HOEBridgeKitAnchor
def tf(loc,yaw=0):return u.Transform(V(*loc),u.Rotator(yaw=yaw),V(1,1,1))
def visual(key,role,yaw=0):
    v=u.HOEBridgeKitVisual()
    S(v,"anchor",role);S(v,"mesh",meshes[key]);S(v,"local_transform",tf((0,0,0),yaw));return v
basevisual=[visual(k,roles.SPAN_CENTER) for k in ("Span","Panels","MidPost")]
basevisual += [visual("JointPost",roles.ALL_BOUNDARIES),visual("Trestle",roles.INTERIOR_BOUNDARY),visual("Bank",roles.START),visual("Bank",roles.END,180)]
stairvisual=[visual("Steps",roles.START)]
def box(role,loc,size,yaw=0):
    c=u.HOEBridgeKitCollision();S(c,"anchor",role);S(c,"size_cm",V(*size));S(c,"local_transform",tf(loc,yaw));return c
coll=[box(roles.SPAN_CENTER,(0,0,-7.5),(400.1,240,15))]
for sign in (-1,1):
    coll.append(box(roles.SPAN_CENTER,(0,sign*110,55),(400.1,20,110)))
    coll.append(box(roles.INTERIOR_BOUNDARY,(0,sign*90,-204),(90,90,72)))
    coll.append(box(roles.INTERIOR_BOUNDARY,(0,sign*90,-130.5),(37,37,111)))
coll.append(box(roles.INTERIOR_BOUNDARY,(0,0,-63),(43,236,24)))
coll.extend((box(roles.START,(32,0,-145.5),(64,260,189)),box(roles.END,(-32,0,-145.5),(64,260,189))))
staircoll=[]
for i in range(6):
    x=-165+i*30;top=-85+i*17
    staircoll.append(box(roles.START,(x,0,top-4.5),(30.05,200,9)))
    for sign in (-1,1):staircoll.append(box(roles.START,(x,sign*110,top+45),(30.05,20,90)))
# Independently usable meshes and materials first.
for a in assets:assert eal.save_loaded_asset(a,False),a
factory=u.DataAssetFactory();S(factory,"data_asset_class",u.HOEBridgeModuleKit)
cube=u.load_asset("/Engine/BasicShapes/Cube")
for name,vs,cs in (("DA_HOE_TimberBridge4m",basevisual,coll),("DA_HOE_TimberBridge4m_StairStart",basevisual+stairvisual,coll+staircoll)):
    kit=tools.create_asset(name,base,u.HOEBridgeModuleKit,factory);assert kit
    for k,v in (("span_length_cm",400.),("clear_width_cm",200.),("foundation_depth_cm",240.),("visual_parts",vs),("collision_parts",cs),("collision_box_mesh",cube)):S(kit,k,v)
    r=kit.validate_kit();assert (r[0] if isinstance(r,tuple) else (r is True or r=="")),repr(r)
    assert eal.save_loaded_asset(kit,False)
    print("HOE TIMBER KIT ASSET PASS",name,len(vs),len(cs))
print("HOE TIMBER KIT IMPORT PASS",len(meshes),len(materials),len(tex))