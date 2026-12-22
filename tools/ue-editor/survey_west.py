"""Only read the saved Western landscape and actor bounds in an isolated commandlet."""
from pathlib import Path
import array,json,struct
import unreal as u
src=Path(__file__).resolve().parents[2]/'HOE/Saved/WestSurface'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
wp=u.WorldPartitionBlueprintLibrary
value=wp.get_actor_descs()
ds=value[1] if isinstance(value,tuple) else value
bounds=[]
guid=[]
for d in ds:
    b=d.get_editor_property('bounds')
    p,q=b.get_editor_property('min'),b.get_editor_property('max')
    if p.x>2100000:continue
    label=str(d.get_editor_property('label'))
    cls=d.get_editor_property('native_class').get_name()
    bounds.append([label,cls,p.x,p.y,p.z,q.x,q.y,q.z,str(d.get_editor_property('actor_package'))])
    if cls in ['Landscape','LandscapeStreamingProxy']:guid.append(d.get_editor_property('guid'))
(src/'bounds.json').write_text(json.dumps(bounds))
wp.load_actors(guid)
actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
lands=[a for a in actors if isinstance(a,u.Landscape)]
for land in lands:print('WEST_LAND',land.get_actor_label(),land.get_actor_location(),land.get_actor_scale3d())
land,=[a for a in lands if abs(a.get_actor_scale3d().x-800)<.1 and a.get_actor_location().x<2100000]
rivers={}
for a in actors:
    name=a.get_actor_label()
    if name.startswith('West_River_'):
        pos=a.get_actor_location()
        rivers[name]=[a.static_mesh_component.static_mesh.get_path_name(),a.get_package().get_path_name(),pos.x,pos.y,pos.z]
(src/'rivers.json').write_text(json.dumps(rivers,indent=2))
print('WEST_SURVEY',len(bounds),len(guid),len(rivers))
assert len(rivers)==92
xy=(src/'xy.bin').read_bytes()
step=400000*8
with (src/'z.bin').open('wb') as f:
    for off in range(0,len(xy),step):
        q=[u.Vector2D(x,y) for x,y in struct.iter_unpack('<ii',xy[off:off+step])]
        h=u.HoeWorldBuilderLibrary.sample_saved_landscape(land,q)
        assert len(h)==len(q)
        array.array('f',h).tofile(f)
        print('WEST_HEIGHTS',off//8+len(q))
print('WEST_SURVEY_COMPLETE',len(xy)//8)
