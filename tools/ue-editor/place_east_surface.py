"""Run in the Province_West editor. Only save the new eastern surface packages."""
import json
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assert world.get_path_name() == '/Game/HOE/Maps/Province_West.Province_West'
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()

rows = json.loads((ROOT/'HOE/Saved/EastSurface/surface.json').read_text())
assert [r['code'] for r in rows] == ['E%02d' % i for i in range(1,16)]
tag = 'HOE_East_Surface'
meshes = {}
for r in rows:
    k = r['code']
    meshes[k] = u.load_asset('/Game/HOE/World/East/Surface/SM_' + k + '_Terrain')
    assert meshes[k] and meshes[k].get_material(0).get_name() == 'M_EastTerrain', k
before = {p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
before.update(p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
cur = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
targets = []
for r in rows:
    code = r['code']
    label = code + '_Terrain'
    loc = u.Vector(r['x'], r['y'], 0)
    a = cur.get(label)
    if a is not None:
        assert a.actor_has_tag(tag) and a.get_package().get_path_name() not in before
    else:
        a = actors.spawn_actor_from_class(u.StaticMeshActor, loc)
        a.set_actor_label(label)
        a.set_editor_property('tags', [tag, code])
        a.set_editor_property('is_spatially_loaded', False)
        a.set_folder_path('East/Surface')
    a.modify()
    a.set_actor_location(loc, False, True)
    comp = a.static_mesh_component
    comp.set_static_mesh(meshes[code])
    comp.set_collision_profile_name('BlockAll')
    assert comp.static_mesh == meshes[code]
    targets.append(a)
packages = {a.get_package().get_path_name(): a.get_package() for a in targets}
assert len(packages) == 15
assert all(k.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/') and k not in before for k in packages)
for p in list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages()) + list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages()):
    k = p.get_path_name()
    if k.startswith('/Game/__ExternalObjects__/HOE/Maps/Province_West/') and k not in before:
        packages[k] = p
assert u.EditorLoadingAndSavingUtils.save_packages(list(packages.values()), False)
actors.set_selected_level_actors([])
u.get_editor_subsystem(u.UnrealEditorSubsystem).set_level_viewport_camera_info(
    u.Vector(7050000,3500000,6200000), u.Rotator(roll=0,pitch=-54,yaw=-90))
print('EAST_PLACED', len(targets), len(packages))

