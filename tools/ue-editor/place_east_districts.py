"""Place only the generated rural actors on the shared map. Safe to rerun after saving."""
import json
from pathlib import Path
import unreal as u

src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
sites=json.loads((src/'districts.json').read_text())
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
save=u.EditorLoadingAndSavingUtils
def dirty():
    return {p.get_path_name():p for p in list(save.get_dirty_content_packages())+list(save.get_dirty_map_packages())}

tag='HOE_East_Rural'
before=dirty()
codes={'E%02d'%i for i in range(1,16) if i not in (6,9,10)}
assert {s['name'][:3] for s in sites}==codes and len({s['name'] for s in sites})==len(sites)
assert all(cur[c+'_Terrain'].actor_has_tag('HOE_East_Surface') for c in codes)
dest='/Game/HOE/World/East/Landmarks/SM_East_'
assets={k:u.load_asset(dest+k) for k in {p['kind'] for p in sites}}
assert len(assets)==10 and all(assets.values())
for p in sites:
    a=cur.get(p['name'])
    assert not a or (a.actor_has_tag(tag) and a.get_package().get_path_name() not in before)
    assert 4000000<p['x']<10400000 and p['max_drop']<990
packages={}
for p in sites:
    label=p['name']
    pos=u.Vector(p['x'],p['y'],p['z'])
    rot=u.Rotator(roll=0,pitch=0,yaw=p['yaw'])
    a=cur.get(label)
    if not a:
        a=actors.spawn_actor_from_class(u.StaticMeshActor,pos,rot)
        a.set_actor_label(label)
        a.set_editor_property('tags',[tag,label[:3]])
        a.set_editor_property('is_spatially_loaded',False)
        a.set_folder_path('East/Rural/'+label[:3])
    a.modify()
    a.set_actor_location_and_rotation(pos,rot,False,True)
    a.static_mesh_component.set_static_mesh(assets[p['kind']])
    a.static_mesh_component.set_collision_profile_name('BlockAll')
    package=a.get_package()
    packages[package.get_path_name()]=package
assert len(packages)==len(sites) and all(k.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/') and k not in before for k in packages)
for k,p in dirty().items():
    if k.startswith('/Game/__ExternalObjects__/HOE/Maps/Province_West/') and k not in before:
        packages[k]=p
assert save.save_packages(list(packages.values()),False)
actors.set_selected_level_actors([])
print('EAST_RURAL_SAVED',len(sites),len(packages),'OTHER',len(dirty()))
