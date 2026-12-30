"""Read narrow-gauge asset dimensions and export copy for real wheel-rail gauge measurement."""
import unreal
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not test map")
mesh=unreal.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_NarrowGauge")
if not mesh:raise RuntimeError("Missing existing narrow gauge mesh")
box=mesh.get_bounding_box()
print("HOE RAIL BOUNDS CM",box.min,box.max,box.max-box.min)
e=unreal.AssetExportTask()
e.set_editor_property("object",mesh)
e.set_editor_property("filename",r"E:\HOE_5\HOE_U\tools\art\forgebox\measure_export\ExistingNarrowGauge.fbx")
e.set_editor_property("automated",True)
e.set_editor_property("prompt",False)
e.set_editor_property("replace_identical",True)
e.set_editor_property("exporter",unreal.StaticMeshExporterFBX())
result=unreal.Exporter.run_asset_export_task(e)
print("HOE RAIL EXPORT",result)

