"""Read the seven W05 sites from disk with no editor or map changes."""
import unreal as u
from pathlib import Path
import json,array,math
src=Path(__file__).resolve().parents[2]/'HOE/Saved/W05Detail'
src.mkdir(parents=True,exist_ok=True)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
wp=u.WorldPartitionBlueprintLibrary
value=wp.get_actor_descs()
ds=value[1] if isinstance(value,tuple) else value
codes=('BP','S1','S2','S3','S4','S5','S6')
def needed(d):
    n=str(d.get_editor_property('label'))
    cls=d.get_editor_property('native_class').get_name()
    return cls in ('Landscape','LandscapeStreamingProxy') or (n.split('_')[0] in codes and cls in ('StaticMeshActor','Actor'))
wp.load_actors([d.get_editor_property('guid') for d in ds if needed(d)])
actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
land,=[a for a in actors if isinstance(a,u.Landscape) and a.get_actor_location().x<0]
def vec(v):return [v.x,v.y,v.z]
data={}
for a in actors:
    n=a.get_actor_label()
    if n.split('_')[0] not in codes:continue
    center,r=a.get_actor_bounds(False)
    row=dict(label=n,xyz=vec(a.get_actor_location()),yaw=a.get_actor_rotation().yaw,size=vec(r),center=vec(center),package=a.get_package().get_path_name())
    if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh:
        mesh=a.static_mesh_component.static_mesh
        row.update(mesh=mesh.get_path_name(),scale=vec(a.get_actor_scale3d()),extent=vec(mesh.get_bounds().box_extent))
    if a.get_components_by_class(u.InstancedStaticMeshComponent):
        row['batches']={}
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            if not c.static_mesh:continue
            batch=[]
            for i in range(c.get_instance_count()):
                transform=c.get_instance_transform(i,True)
                batch.append(vec(transform.translation)+[transform.rotation.rotator().yaw])
            row['batches'][c.static_mesh.get_name()]=batch
    data[n]=row
(src/'towns.json').write_text(json.dumps(data))
print('W05_ACTORS',len(data))
centers={}
for code in codes:
    x,y,z=data[code+'_Well_01']['xyz']
    centers[code]=[round(x/800)*800,round(y/800)*800]
centers['Egg']=[-1299200,-364800]
for code,(x,y) in centers.items():
    n=121
    points=[u.Vector2D(x+800*i,y+800*j) for j in range(-n,n+1) for i in range(-n,n+1)]
    heights=u.HoeWorldBuilderLibrary.sample_saved_landscape(land,points)
    assert len(heights)==len(points) and all(math.isfinite(z) for z in heights)
    (src/(code+'.height')).write_bytes(array.array('f',heights).tobytes())
    print('W05_SAMPLE',code,min(heights),max(heights))
(src/'centers.json').write_text(json.dumps(centers))
print('W05_SURVEY_COMPLETE')
