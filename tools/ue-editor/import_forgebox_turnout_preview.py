"""Import measurement-only authored turnout components and reuse existing preview palette."""
import json,unreal
from pathlib import Path
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not authorized test map")
manifest=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\turnout_preview_export\manifest.json").read_text(encoding="utf-8"))
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/"
dest=base+"TurnoutPreview"
assets={}
for key,m in manifest.items():
    path=Path(m["file"]);name=path.stem
    asset=dest+"/"+name
    mesh=unreal.load_asset(asset) if unreal.EditorAssetLibrary.does_asset_exist(asset) else None
    if not mesh:
        task=unreal.AssetImportTask()
        task.set_editor_property("filename",str(path))
        task.set_editor_property("destination_path",dest)
        task.set_editor_property("destination_name",name)
        task.set_editor_property("automated",True)
        task.set_editor_property("replace_existing",False)
        task.set_editor_property("save",False)
        ui=unreal.FbxImportUI()
        ui.set_editor_property("import_mesh",True)
        ui.set_editor_property("import_as_skeletal",False)
        ui.set_editor_property("import_materials",False)
        ui.set_editor_property("import_textures",False)
        ui.set_editor_property("automated_import_should_detect_type",False)
        ui.set_editor_property("mesh_type_to_import",unreal.FBXImportType.FBXIT_STATIC_MESH)
        data=ui.get_editor_property("static_mesh_import_data")
        data.set_editor_property("combine_meshes",True)
        data.set_editor_property("import_uniform_scale",100.)
        data.set_editor_property("auto_generate_collision",False)
        data.set_editor_property("vertex_color_import_option",unreal.VertexColorImportOption.REPLACE)
        task.set_editor_property("options",ui)
        task.set_editor_property("factory",unreal.FbxFactory())
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh=unreal.load_asset(asset)
    assert mesh,key
    box=mesh.get_bounding_box()
    size=box.max-box.min
    expected=[100*(lohi[1]-lohi[0]) for lohi in m["bounds_m"]]
    err=max(abs(v-e) for v,e in zip((size.x,size.y,size.z),expected))
    assert err<1,(key,size,expected)
    for i,slot in enumerate(mesh.get_editor_property("static_materials")):
        slotname=str(slot.get_editor_property("material_slot_name"))
        original=m["materials"][i] if i<len(m["materials"]) else ""
        matname=slotname if unreal.EditorAssetLibrary.does_asset_exist(base+slotname) else original
        if not matname or not unreal.EditorAssetLibrary.does_asset_exist(base+matname):matname="dark"
        mat=unreal.load_asset(base+matname); assert mat
        mesh.set_material(i,mat)
        print("HOE TURNOUT PREVIEW SLOT",key,i,slotname,matname)
    if key in ("Fixed","BladeStraight","BladeBranch","Crossing"):
        body=mesh.get_editor_property("body_setup")
        if body:body.set_editor_property("collision_trace_flag",unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert unreal.EditorAssetLibrary.save_loaded_asset(mesh,False)
    assets[key]=mesh
    print("HOE TURNOUT PREVIEW UE PART",key,size,box.min,box.max,"err",err)
print("HOE TURNOUT PREVIEW IMPORT PASS",len(assets))


