"""Set the harbour surface in the editor without touching gameplay actors."""
from pathlib import Path
import json
import unreal as u
src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
known=json.loads((src/'port_actors.json').read_text())
save=u.EditorLoadingAndSavingUtils
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
ground=cur['E09_HarbourGround']
pkg=ground.get_package()
assert pkg.get_path_name()==known['E09_HarbourGround']['package']
assert pkg not in list(save.get_dirty_content_packages())+list(save.get_dirty_map_packages())
mesh=u.load_asset('/Game/HOE/World/East/Surface/SM_harbour_Terrain')
assert mesh and mesh.get_material(0).get_name()=='M_EastTerrain'
assert ground.static_mesh_component.static_mesh.get_name() in ['SM_E09_HarbourGround','SM_harbour_Terrain']
ground.modify()
ground.static_mesh_component.set_static_mesh(mesh)
ground.static_mesh_component.set_collision_profile_name('BlockAll')
assert ground.static_mesh_component.static_mesh==mesh
assert save.save_packages([pkg],False)
actors.set_selected_level_actors([])
print('HARBOUR_APPLIED',mesh.get_name(),len([k for k in cur if k.startswith('P0_')]))
