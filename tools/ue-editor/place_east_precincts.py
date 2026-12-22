"""Place the approaches at their corresponding landmark origins in the open level."""
import json
from pathlib import Path
import unreal as u

src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
places=json.loads((src/'places.json').read_text())
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
save=u.EditorLoadingAndSavingUtils
def dirty():
    return {p.get_path_name():p for p in list(save.get_dirty_content_packages())+list(save.get_dirty_map_packages())}

tag='HOE_East_Precincts'
before=dirty()
pending=[]
for i,p in enumerate(places):
    origin=cur[p['name']]
    assert origin.actor_has_tag('HOE_East_Details')
    label='E06_Pier_%02d'%i if i else 'E10_Valt_Streets'
    name='SM_Oko_Pier_%02d'%i if i else 'SM_Valt_Streets'
    mesh=u.load_asset('/Game/HOE/World/East/Landmarks/'+name)
    assert mesh,name
    delta=origin.get_actor_location()-u.Vector(p['x'],p['y'],p['z'])
    assert max(abs(delta.x),abs(delta.y),abs(delta.z))<1
    assert abs(origin.get_actor_rotation().yaw-p['yaw'])<.1
    a=cur.get(label)
    assert not a or (a.actor_has_tag(tag) and a.get_package().get_path_name() not in before)
    pending.append((origin,label,mesh,a))

assert len(pending)==17
packages={}
for origin,label,mesh,a in pending:
    pos,rot=origin.get_actor_location(),origin.get_actor_rotation()
    if not a:
        a=actors.spawn_actor_from_class(u.StaticMeshActor,pos,rot)
        a.set_actor_label(label)
        a.set_editor_property('tags',[tag,label[:3]])
        a.set_editor_property('is_spatially_loaded',False)
        a.set_folder_path('East/Landmarks')
    a.modify()
    a.set_actor_location_and_rotation(pos,rot,False,True)
    a.static_mesh_component.set_static_mesh(mesh)
    a.static_mesh_component.set_collision_profile_name('BlockAll')
    package=a.get_package()
    packages[package.get_path_name()]=package
assert len(packages)==17 and all(k.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/') and k not in before for k in packages)
assert save.save_packages(list(packages.values()),False)
actors.set_selected_level_actors([])
print('EAST_PRECINCTS_SAVED',len(packages),'OTHER',len(dirty()))
