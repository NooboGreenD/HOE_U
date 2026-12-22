"""Apply the east landmarks and instanced grove pass in the open editor."""
import json
import struct
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
src = ROOT/'HOE/Saved/EastSurface'
places = json.loads((src/'places.json').read_text())
groves = json.loads((src/'groves.json').read_text())
rows = {r['code']:r for r in json.loads((src/'surface.json').read_text())}
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
cur = {a.get_actor_label():a for a in actors.get_all_level_actors()}
assert all(c+'_Terrain' in cur and cur[c+'_Terrain'].actor_has_tag('HOE_East_Surface') for c in rows)
tag='HOE_East_Details'
sds=u.get_engine_subsystem(u.SubobjectDataSubsystem)
HISM=u.HierarchicalInstancedStaticMeshComponent
save=u.EditorLoadingAndSavingUtils
def dirty():
    return {p.get_path_name():p for p in list(save.get_dirty_content_packages())+list(save.get_dirty_map_packages())}
before=dirty()
print('EAST_UNSAVED_BEFORE',list(before))
targets=[]
folder='/Game/HOE/World/East/Landmarks/'
chapel=u.load_asset(folder+'SM_Oko_Chapel')
valt=u.load_asset(folder+'SM_Valt_Rings')
assets=[u.load_asset('/Game/HOE/Art/Environment/'+name) for name in [
    'West/Meshes/SM_West_SpruceMid_A','West/Meshes/SM_West_OakMid_B','Ashwood/Meshes/SM_Ashwood_Rock_A']]
assert all([chapel,valt]+assets)
assert len(places)==17 and len(groves)==45
assert all((src/(k+'.inst')).stat().st_size==20*n for k,n in groves.items())


def item(label,cls,loc,heading,group):
    a=cur.get(label)
    if a:
        assert a.actor_has_tag(tag) and a.get_package().get_path_name() not in before
        a.modify()
    else:
        a=actors.spawn_actor_from_class(cls,loc,u.Rotator(roll=0,pitch=0,yaw=heading))
        a.set_actor_label(label)
        a.set_editor_property('tags',[tag,label[:3]])
        a.set_editor_property('is_spatially_loaded',False)
        a.set_folder_path('East/'+group)
    targets.append(a)
    return a


def commit():
    packages={a.get_package().get_path_name():a.get_package() for a in targets}
    assert len(packages)==len(targets)
    assert all(p.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/') and p not in before for p in packages)
    for k,p in dirty().items():
        if k.startswith('/Game/__ExternalObjects__/HOE/Maps/Province_West/') and k not in before:
            packages[k]=p
    assert save.save_packages(list(packages.values()),False)
    targets.clear()


for site in places:
    name=site['name']
    loc=u.Vector(site['x'],site['y'],site['z'])
    a=item(name,u.StaticMeshActor,loc,site['yaw'],'Landmarks')
    a.set_actor_location_and_rotation(loc,u.Rotator(roll=0,pitch=0,yaw=site['yaw']),False,True)
    comp=a.static_mesh_component
    comp.set_static_mesh(valt if name=='E10_Valt' else chapel)
    comp.set_collision_profile_name('BlockAll')
commit()
print('EAST_LANDMARKS_PLACED',len(places))

for code,r in rows.items():
    label=code+'_Groves'
    a=item(label,u.Actor,u.Vector(r['x'],r['y'],0),0,'Groves')
    for num,mesh in enumerate(assets):
        if num<2 and code+'_PCG_Vegetation' in cur:
            continue
        key=code+'_'+str(num)
        existing=a.get_components_by_class(HISM)
        comps=[c for c in existing if c.static_mesh==mesh]
        if comps:
            comp,=comps
            comp.clear_instances()
        else:
            root=sds.k2_gather_subobject_data_for_instance(a)[0]
            sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=root,new_class=HISM,blueprint_context=None))
            comp,=[c for c in a.get_components_by_class(HISM) if c not in existing]
            comp.set_editor_property('mobility',u.ComponentMobility.STATIC)
            comp.set_static_mesh(mesh)
        comp.set_collision_profile_name('NoCollision')
        for flag in ('can_ever_affect_navigation','affect_dynamic_indirect_lighting','affect_distance_field_lighting','visible_in_ray_tracing'):
            comp.set_editor_property(flag,False)
        comp.set_cull_distances(125000,195000 if num==2 else 300000)
        data=(src/(key+'.inst')).read_bytes()
        transforms=[u.Transform(u.Vector(x,y,z),u.Rotator(roll=0,pitch=0,yaw=yaw),u.Vector(s,s,s))
                    for x,y,z,yaw,s in struct.iter_unpack('<5f',data)]
        comp.add_instances(transforms,False,True)
        assert comp.get_instance_count()==groves[key]
    print('EAST_GROVE',code)
commit()
actors.set_selected_level_actors([])
print('EAST_DETAILS',len(places),len(rows),sum(groves.values()))
print('EAST_UNSAVED_AFTER',list(dirty()))

