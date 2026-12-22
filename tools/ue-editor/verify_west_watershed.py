"""Read back the Western assets and PCG counts from disk, including all 92 original actors."""
from pathlib import Path
from collections import Counter
import json
import unreal as u
src=Path(__file__).resolve().parents[2]/'HOE/Saved/WestSurface'
dest='/Game/HOE/World/West/Watershed/'
def read(n):return json.loads((src/(n+'.json')).read_text())
rivers=read('rivers')
rows=read('water')+read('relief')
generated=read('generated')
assert len(generated)==7
detail=src.parent/'W05Detail/detail_result.json'
basin=(detail.parent/'connected.json').is_file()
edge=json.loads((detail.parent/'edge_result.json').read_text()) if (detail.parent/'edge_result.json').is_file() else {}
if detail.is_file():
    latest=json.loads(detail.read_text())
    for k in ('W05','W05_Sites'):
        generated[k]=latest[k+'_PCG_Riverbanks']
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
wp=u.WorldPartitionBlueprintLibrary
value=wp.get_actor_descs()
ds=value[1] if isinstance(value,tuple) else value
names=[str(d.get_editor_property('label')) for d in ds]
sites=read('w05')
for k in ('LogWharf','Rigging','LogBoom','VeinFan','WatchShrine'):
    river=k in ('LogWharf','Rigging','LogBoom')
    rows.append(dict(name='W05_'+k,kind='Site',center=sites['s4']+[-740] if river else sites['shard']+[0]))
wanted={r['name'] for r in rows}|{k+'_PCG_Riverbanks' for k in generated}
assert len(wanted)==122
assert all(names.count(k)==1 for k in wanted)
wp.load_actors([d.get_editor_property('guid') for n,d in zip(names,ds) if n in wanted])
cur={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
report=dict(components={},instances=0,river_actors=0,terrain_actors=0,sites=[],graph_count=0,triangles=0)
for r in rows:
    name=r['name']
    a=cur[name]
    c=a.static_mesh_component
    if name=='W05_Shoals' and (detail.parent/'bank_result.json').is_file():
        assert c.static_mesh.get_name()=='SM_W05_Shoals_Open'
    elif basin and name in rivers and int(name.split('_')[-1])<37:
        asset='SM_W05_Drain_'+name[-2:]
        if name in edge:asset='SM_'+edge[name]
        assert c.static_mesh.get_path_name()=='/Game/HOE/World/West/Ashwood/'+asset+'.'+asset,name
        r['triangles']=json.loads((detail.parent/'basin.json').read_text())['rows'][int(name[-2:])]['triangles']
    else:
        assert c.static_mesh.get_path_name()==dest+'SM_'+name+'.SM_'+name,name
    p=a.get_actor_location()
    assert max(abs(x-y) for x,y in zip(r['center'],[p.x,p.y,p.z]))<.3,name
    if name in rivers:
        assert a.get_package().get_path_name()==rivers[name][1]
        local=detail.is_file() and int(name.split('_')[-1])<37
        expected_mat='M_W05_Basin' if (detail.parent/'shores.json').is_file() else 'M_W05_River'
        assert c.get_material(0).get_name()==(expected_mat if local else 'M_WestFlow')
        report['river_actors']+=1
    else:
        assert a.actor_has_tag('HOE_West_Watershed')
        if r['kind']=='Site':
            report['sites'].append(name)
            assert abs(a.get_actor_rotation().yaw-(18 if r['center'][2] else 0))<.1
        else:
            assert c.get_material(0).get_name()=='M_WestRelief'
            report['terrain_actors']+=1
    report['triangles']+=r.get('triangles',0)
for k,expected in generated.items():
    a=cur[k+'_PCG_Riverbanks']
    assert a.actor_has_tag('HOE_West_Watershed')
    comp=a.get_editor_property('pcg_component')
    assert comp.get_graph().get_name()==('PCG_W05_Flood_Riverbanks' if basin and k=='W05' else 'PCG_'+k+'_Riverbanks')
    assert len(comp.get_graph().get_editor_property('nodes'))==16
    groups=a.get_components_by_class(u.InstancedStaticMeshComponent)
    # Several PCG layers can use the same mesh at different culling distances.
    actual=Counter()
    for c in groups:
        if c.static_mesh:
            actual[c.static_mesh.get_name()]+=c.get_instance_count()
    assert actual==expected,(k,actual)
    report['graph_count']+=1
    report['instances']+=sum(actual.values())
    report['components'][k]=dict(groups=len(groups),instances=sum(actual.values()))
assert report['river_actors']==92 and report['terrain_actors']==18 and len(report['sites'])==5
(src/'verified.json').write_text(json.dumps(report,indent=2))
print('WEST_VERIFIED',report)
