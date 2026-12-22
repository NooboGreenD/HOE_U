"""Install the E09 harbour dressing and hide only the debug outlines of eastern PCG volumes."""
import unreal as u
from pathlib import Path
import json

src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
known=json.loads((src/'port_actors.json').read_text())
save=u.EditorLoadingAndSavingUtils
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
wp=u.WorldPartitionBlueprintLibrary
raw=wp.get_actor_descs()
ds=raw[1] if isinstance(raw,tuple) else raw
wp.load_actors([d.get_editor_property('guid') for d in ds if str(d.get_editor_property('label')).startswith('P0_') and str(d.get_editor_property('label')) in known])
cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
ground=cur['E09_HarbourGround']
assert ground.get_package().get_path_name()==known['E09_HarbourGround']['package']
assert ground.static_mesh_component.static_mesh.get_name()=='SM_harbour_Terrain'
center=ground.get_actor_location()
assert abs(center.z+4500)<.1
def dirty():
    return {p.get_path_name():p for p in list(save.get_dirty_content_packages())+list(save.get_dirty_map_packages())}
before=dirty()
prefix='/Game/HOE/World/East/Landmarks/SM_E09_'
meshes={n:u.load_asset(prefix+n) for n in ('Cargo','Works','Market','Clock','Wharf')}
assert all(meshes.values())
targets=[]
for n,m in meshes.items():
    label='E09_Docks_'+n
    a=cur.get(label)
    if a:
        assert a.actor_has_tag('HOE_East_Docks') and a.get_package().get_path_name() not in before
    else:
        a=actors.spawn_actor_from_class(u.StaticMeshActor,center)
        a.set_actor_label(label)
        a.set_editor_property('tags',['HOE_East_Docks','E09'])
        a.set_editor_property('is_spatially_loaded',False)
        a.set_folder_path('East/E09 Harbour')
    a.modify()
    a.set_actor_location_and_rotation(center,u.Rotator(),False,True)
    a.static_mesh_component.set_static_mesh(m)
    a.static_mesh_component.set_collision_profile_name('NoCollision' if n=='Cargo' else 'BlockAll')
    targets.append(a)
packages={a.get_package().get_path_name():a.get_package() for a in targets}
assert len(packages)==5 and all(k.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/') and k not in before for k in packages)
for k,p in dirty().items():
    if k.startswith('/Game/__ExternalObjects__/HOE/Maps/Province_West/') and k not in before:
        packages[k]=p
assert save.save_packages(list(packages.values()),False)
actors.set_selected_level_actors([])
print('EAST_DOCKS_SAVED',len(targets),len(packages),'OTHER',len(dirty()))
vols=[cur['E%02d_PCG_Vegetation'%k] for k in range(1,16)]
assert all(a.actor_has_tag('HOE_East_PCG') and a.get_package().get_path_name() not in before for a in vols)
for a in vols:
    brush,=a.get_components_by_class(u.BrushComponent)
    a.modify()
    brush.modify()
    brush.set_visibility(False,False)
    assert all(c.is_visible() for c in a.get_components_by_class(u.InstancedStaticMeshComponent))
assert save.save_packages([a.get_package() for a in vols],False)
print('EAST_PCG_OUTLINES',len(vols),'OTHER',len(dirty()))
