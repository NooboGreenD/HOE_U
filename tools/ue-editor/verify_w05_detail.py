"""Read back the project on disk via World Partition. Never save the map here."""
import json,stat
from pathlib import Path
from collections import Counter
import unreal as u
root=Path(__file__).resolve().parents[2]/'HOE'
src=root/'Saved/W05Detail'
west=root/'Saved/WestSurface'
out='/Game/HOE/World/West/Ashwood/'
def read(p):return json.loads(p.read_text())
rivers=read(west/'rivers.json')
details=read(src/'detail_result.json')
yards=read(src/'yards.json')
actors=read(src/'yard_result.json')
assert len(rivers)==92 and len(yards)==len(actors)==8 and len(details)==4
assert 'W05_PCG_Dooryards' in details
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
wp=u.WorldPartitionBlueprintLibrary
value=wp.get_actor_descs()
ds=value[1] if isinstance(value,tuple) else value
want=set(rivers)|set(details)|set(actors)|{'Nature_West'}
labels=[str(d.get_editor_property('label')) for d in ds]
assert all(labels.count(k)==1 for k in want)
wp.load_actors([d.get_editor_property('guid') for n,d in zip(labels,ds) if n in want])
cur={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
g=cur['Nature_West'].get_editor_property('pcg_component').get_graph()
basin=(src/'connected.json').is_file()
edge=read(src/'edge_result.json') if (src/'edge_result.json').exists() else {}
key='PCG_West_W05Drainage' if basin else ('PCG_West_W05Walk' if (src/'travel_applied.json').is_file() else 'PCG_West_W05Canopy')
assert g.get_path_name()==out+key+'.'+key
assert len(g.get_editor_property('nodes'))==105 and len(g.get_all_edges())==123
ns={str(n.get_editor_property('node_title')):n for n in g.get_editor_property('nodes')}
for layer in ('Trees','MidForest','FarForest','Edge','Undergrowth','Grass'):
    assert 'W05 '+layer in ns and layer+'Meshes' in ns
assert 'TrunksMeshes' in ns and 'W05 Trunks' not in ns
stats=dict(forest_graph=g.get_name(),rivers=0,other_west_rivers=0,pcg={},actors=[])
for n,(_,p,x,y,z) in rivers.items():
    a=cur[n]
    loc=a.get_actor_location()
    assert a.get_package().get_path_name()==p and max(abs(loc.x-x),abs(loc.y-y),abs(loc.z-z))<.5,n
    c=a.static_mesh_component
    local=int(n.split('_')[-1])<37
    expected='SM_W05_Drain_'+n[-2:] if local and basin else 'SM_'+n
    if n in edge:expected='SM_'+edge[n]
    assert c.static_mesh.get_name()==expected,n
    expected_mat='M_W05_Basin' if (src/'shores.json').is_file() else 'M_W05_River'
    assert c.get_material(0).get_name()==(expected_mat if local else 'M_WestFlow'),n
    stats['rivers' if local else 'other_west_rivers']+=1
for n,expected in details.items():
    a=cur[n]
    comp=a.get_editor_property('pcg_component')
    assert comp.get_graph().get_path_name().startswith(out)
    assert comp.get_editor_property('generated') and not comp.get_editor_property('is_component_partitioned')
    counts=Counter()
    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
        if not c.static_mesh or not c.get_instance_count():continue
        assert c.static_mesh.get_path_name().startswith(out)
        counts[c.static_mesh.get_name()]+=c.get_instance_count()
    assert dict(counts)==expected,(n,counts)
    stats['pcg'][n]=sum(counts.values())
for k,(point,yaw) in yards.items():
    n='W05_'+k
    a=cur[n]
    assert a.get_package().get_path_name()==actors[n]
    assert a.actor_has_tag('HOE_W05_Detail')
    assert a.static_mesh_component.static_mesh.get_path_name()==out+'SM_'+n+'.SM_'+n
    loc=a.get_actor_location()
    assert max(abs(j-l) for j,l in zip(point,[loc.x,loc.y,loc.z]))<.3
    assert abs(a.get_actor_rotation().yaw-yaw)<.01
    assert str(a.static_mesh_component.get_collision_profile_name())=='NoCollision'
    stats['actors'].append(n)
stats['instances']=sum(stats['pcg'].values())
assert stats['rivers']==37 and stats['other_west_rivers']==55
(src/'verified.json').write_text(json.dumps(stats,indent=2))
print('W05_VERIFIED_DISK',stats)
