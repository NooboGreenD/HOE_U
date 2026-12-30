"""Import one measurement-only locomotive onto the approved test level."""
import unreal
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():
    raise RuntimeError("Not the authorized test level")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
dest="/Game/HOE/Editor/Tools/ForgeboxMeasurements"
asset=dest+"/SM_Forgebox_VeinLocomotive_Measure07_cm"
mesh=unreal.load_asset(asset)
if not mesh:
    task=unreal.AssetImportTask()
    task.set_editor_property("filename",r"E:\HOE_5\HOE_U\tools\art\forgebox\measure_export\SM_Forgebox_VeinLocomotive_Measure07.fbx")
    task.set_editor_property("destination_path",dest)
    task.set_editor_property("destination_name","SM_Forgebox_VeinLocomotive_Measure07_cm")
    task.set_editor_property("automated",True)
    task.set_editor_property("replace_existing",False)
    task.set_editor_property("save",True)
    ui=unreal.FbxImportUI()
    ui.set_editor_property("import_mesh",True)
    ui.set_editor_property("import_as_skeletal",False)
    ui.set_editor_property("import_materials",True)
    ui.set_editor_property("import_textures",False)
    ui.set_editor_property("automated_import_should_detect_type",False)
    ui.set_editor_property("mesh_type_to_import",unreal.FBXImportType.FBXIT_STATIC_MESH)
    data=ui.get_editor_property("static_mesh_import_data")
    data.set_editor_property("combine_meshes",True)
    data.set_editor_property("import_uniform_scale",100.0)
    data.set_editor_property("auto_generate_collision",False)
    task.set_editor_property("options",ui)
    task.set_editor_property("factory",unreal.FbxFactory())
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    print("HOE LOCO IMPORT PATHS",task.get_editor_property("imported_object_paths"))
    mesh=unreal.load_asset(asset)
if not mesh:
    raise RuntimeError("Measurement mesh wasn't found")
box=mesh.get_bounding_box()
size=box.max-box.min
print("HOE LOCO UE BOUNDS CM",size,box.min,box.max)
if not (440<size.x<470 and 170<size.y<205 and 260<size.z<300):
    raise RuntimeError("Unexpected axis/scale; no actor placed")
actors=sub.get_all_level_actors()
land=[a for a in actors if "Landscape" in a.get_class().get_name()]
name="Forgebox_04_Locomotive_Measure07"
a=next((a for a in actors if a.get_actor_label()==name),None)
if not a:
    x,y=-2177280,-902000
    hit=unreal.SystemLibrary.line_trace_single(world,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[a for a in actors if a not in land],unreal.DrawDebugTrace.NONE,True)
    if isinstance(hit,tuple):hit=hit[1]
    result=hit.to_tuple()
    if not result[0]:raise RuntimeError("Ground trace failed")
    a=sub.spawn_actor_from_object(mesh,unreal.Vector(x,y,result[5].z+15),unreal.Rotator())
    a.set_actor_label(name); a.set_folder_path("HOE_Forgebox_Testbed")
    a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
sub.set_selected_level_actors([a])
print("HOE LOCO MEASURE READY",a.get_actor_label(),a.get_actor_location())
unreal.EditorLevelLibrary.save_current_level()


