"""Import five measurement-only R479 wagon kits; never replace source or production assets."""
import json,unreal
from pathlib import Path
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
manifest=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\wagon_preview_export\manifest.json").read_text(encoding="utf-8"))
assert len(manifest)==5
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/"
dest=base+"WagonPreview"
ml=unreal.MaterialEditingLibrary
for name,color,rough in (("oak",(.25,.105,.038),.68),("teal",(.031,.102,.105),.47)):
    path=dest+"/"+name
    m=unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if not m:
        m=unreal.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,unreal.Material,unreal.MaterialFactoryNew());assert m
        c=ml.create_material_expression(m,unreal.MaterialExpressionConstant3Vector,-450,0)
        c.set_editor_property("constant",unreal.LinearColor(*color,1.));assert ml.connect_material_property(c,"",unreal.MaterialProperty.MP_BASE_COLOR)
        q=ml.create_material_expression(m,unreal.MaterialExpressionConstant,-450,180)
        q.set_editor_property("r",rough);assert ml.connect_material_property(q,"",unreal.MaterialProperty.MP_ROUGHNESS)
        ml.recompile_material(m);assert unreal.EditorAssetLibrary.save_loaded_asset(m,False)
aliases={"oak grain 1":"oak","Upright oak":"oak","wood grain 2":"wood"}
count=0
for kind,kit in manifest.items():
    folder=dest+"/"+kind
    for key,m in kit["parts"].items():
        path=Path(m["file"]);name=path.stem;asset=folder+"/"+name
        mesh=unreal.load_asset(asset) if unreal.EditorAssetLibrary.does_asset_exist(asset) else None
        if not mesh:
            task=unreal.AssetImportTask()
            task.set_editor_property("filename",str(path));task.set_editor_property("destination_path",folder)
            task.set_editor_property("destination_name",name);task.set_editor_property("automated",True)
            task.set_editor_property("replace_existing",False);task.set_editor_property("save",False)
            ui=unreal.FbxImportUI()
            ui.set_editor_property("import_mesh",True);ui.set_editor_property("import_as_skeletal",False)
            ui.set_editor_property("import_materials",False);ui.set_editor_property("import_textures",False)
            ui.set_editor_property("automated_import_should_detect_type",False);ui.set_editor_property("mesh_type_to_import",unreal.FBXImportType.FBXIT_STATIC_MESH)
            data=ui.get_editor_property("static_mesh_import_data");data.set_editor_property("combine_meshes",True)
            data.set_editor_property("import_uniform_scale",100.);data.set_editor_property("auto_generate_collision",False)
            data.set_editor_property("vertex_color_import_option",unreal.VertexColorImportOption.REPLACE)
            task.set_editor_property("options",ui);task.set_editor_property("factory",unreal.FbxFactory())
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);mesh=unreal.load_asset(asset)
        assert mesh,(kind,key)
        box=mesh.get_bounding_box();size=box.max-box.min;want=[100*(v[1]-v[0]) for v in m["bounds_m"]]
        err=max(abs(v-e) for v,e in zip((size.x,size.y,size.z),want));assert err<.1,(kind,key,size,want)
        for i,slot in enumerate(mesh.get_editor_property("static_materials")):
            name=str(slot.get_editor_property("material_slot_name"))
            original=m["materials"][i] if i<len(m["materials"]) else ""
            nm=aliases.get(original,original);nm=aliases.get(name,nm)
            if nm in ("oak","teal"):mp=dest+"/"+nm
            else:
                mp=base+nm
                if not unreal.EditorAssetLibrary.does_asset_exist(mp):mp=base+"dark"
            mat=unreal.load_asset(mp);assert mat;mesh.set_material(i,mat)
        if key in ("Body","WheelFront","WheelRear","EntryBar1","EntryBar2"):
            body=mesh.get_editor_property("body_setup")
            if body:body.set_editor_property("collision_trace_flag",unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert unreal.EditorAssetLibrary.save_loaded_asset(mesh,False)
        count+=1
        print("HOE WAGON UE PART",kind,key,size,err)
    print("HOE WAGON UE KIT",kind,len(kit["parts"]))
print("HOE WAGON FAMILY IMPORT PASS",len(manifest),count)