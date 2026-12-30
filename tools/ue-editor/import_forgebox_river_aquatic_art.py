"""Staged, unexecuted. 3 original aquatic mesh FBX; separate materials, measured root pivot and bounds."""
import unreal as u,json,pathlib
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RiverNatural" in w.get_path_name() and not level.is_in_play_in_editor()
src=pathlib.Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\RiverAquaticPlants");man=json.loads((src/"manifest.json").read_text(encoding="utf-8-sig"))
BASE="/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/AquaticPlants"
mats={key:u.load_asset(BASE+"/Materials/M_RiverAquatic_"+key) for key in ("Olive","Deep","Rust")}
if not any(mats.values()):
    p=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor\build_forgebox_river_aquatic_materials.py");scope={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
    mats={key:u.load_asset(BASE+"/Materials/M_RiverAquatic_"+key) for key in ("Olive","Deep","Rust")}
assert all(mats.values())
for name,m in man.items():
    path=BASE+"/Meshes/"+name;assert not eal.does_asset_exist(path),"No replacement of candidate art"
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene",True),("convert_scene_unit",True),("force_front_x_axis",True),("import_rotation",u.Rotator(yaw=90.)),("auto_generate_collision",False),("normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):S(d,k,v)
    task=u.AssetImportTask()
    for k,v in (("filename",str(src/m["file"])),("destination_path",BASE+"/Meshes"),("destination_name",name),("automated",True),("replace_existing",False),("save",False),("options",ui),("factory",u.FbxFactory())):S(task,k,v)
    assets.import_asset_tasks([task]);mesh=u.load_asset(path);assert mesh
    b=mesh.get_bounding_box();lo,hi=m["bounds_source_m"];dims=sorted([100*(hi[i]-lo[i]) for i in range(2)]);actual=sorted([b.max.x-b.min.x,b.max.y-b.min.y]);assert max(abs(x-y) for x,y in zip(dims,actual))<.6 and abs(b.min.z)<.1 and abs(b.max.z-100*hi[2])<.6
    used=[]
    for i,slot in enumerate(G(mesh,"static_materials")):
        values=(str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name")))
        key=next((x.removeprefix("RiverPlant_") for x in values if x.startswith("RiverPlant_") and x.removeprefix("RiverPlant_") in mats),None);assert key,values
        mesh.set_material(i,mats[key]);used.append("RiverPlant_"+key)
    assert set(used)==set(m["slots"])
    assert eal.save_loaded_asset(mesh,False);print("HOE AQUATIC FBX ACTUAL PASS",name,b,used)
print("HOE AQUATIC THREE SPECIES IMPORT PASS")
