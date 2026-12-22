"""Only additive visual details for W05. Retain spatial streaming of the original houses."""
from pathlib import Path
import sys,json,math
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_detail import read,src,actors,commit,out,dirty,world
rows=read(src/'yards.json')
assert len(rows)==8
wp=u.WorldPartitionBlueprintLibrary
raw=wp.get_actor_descs()
ds=raw[1] if isinstance(raw,tuple) else raw
wp.load_actors([d.get_editor_property('guid') for d in ds if str(d.get_editor_property('label')) in ['W05_'+n for n in rows]])
cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
prior=dirty()
sel=actors.get_selected_level_actors()
tag='HOE_W05_Detail'
models={}
for n,(pos,yaw) in rows.items():
    label='W05_'+n
    if label in cur:
        assert cur[label].actor_has_tag(tag)
        assert cur[label].get_package().get_path_name() not in prior
    m=u.load_asset(out+'SM_'+label)
    assert m and m.get_material(0) and m.get_bounds().box_extent.z>300,n
    models[n]=m
manifest={}
targets=[]
for n,(pos,yaw) in rows.items():
    label='W05_'+n
    a=cur.get(label)
    if a:
        assert a.static_mesh_component.static_mesh==models[n]
    else:
        a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*pos),u.Rotator(yaw=yaw))
        a.set_actor_label(label)
        a.set_editor_property('tags',[tag,'W05'])
        a.set_editor_property('is_spatially_loaded',n!='S4_Tug')
        a.set_folder_path('West/Watershed/W05')
        c=a.static_mesh_component
        c.set_static_mesh(models[n])
        c.set_collision_profile_name('NoCollision')
        targets.append(a)
    manifest[label]=a.get_package().get_path_name()
    p=a.get_actor_location()
    assert abs(p.x-pos[0])+abs(p.y-pos[1])+abs(p.z-pos[2])<.2
    assert abs(a.get_actor_rotation().yaw-yaw)<.01
    assert a.static_mesh_component.static_mesh==models[n]
commit(targets,prior)
actors.set_selected_level_actors(sel)
(src/'yard_result.json').write_text(json.dumps(manifest,indent=2))
print('W05_YARDS_SAVED',len(targets),len(manifest),'UNSAVED',list(dirty()-prior))
