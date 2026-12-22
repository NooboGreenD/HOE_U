"""Read-only validation of the on-disk Eastern PCG actors, port and rock batches."""
import json
from pathlib import Path
import unreal as u
src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
results=json.loads((src/'pcg_result.json').read_text())
known=json.loads((src/'port_actors.json').read_text())
original=json.loads((src/'groves.json').read_text())
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
wp=u.WorldPartitionBlueprintLibrary
raw=wp.get_actor_descs()
ds=raw[1] if isinstance(raw,tuple) else raw
names=[str(d.get_editor_property('label')) for d in ds]
tracked=set(known)|{c+'_PCG_Vegetation' for c in results}
tracked.update(n for n in names if n.startswith('E09_Docks_'))
assert tracked.issubset(names)
wp.load_actors([d.get_editor_property('guid') for n,d in zip(names,ds) if n in tracked])
live={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
assert tracked.issubset(live)
report=dict(regions={},port_actors=0,instances=0,rocks=0,groups=0,world=len(names),docks=[])
for code,expected in results.items():
    v=live[code+'_PCG_Vegetation']
    comp=v.get_editor_property('pcg_component')
    assert v.actor_has_tag('HOE_East_PCG') and comp.get_graph().get_name()=='PCG_'+code+'_Vegetation'
    assert len(comp.get_graph().get_editor_property('nodes'))==24
    groups=v.get_components_by_class(u.InstancedStaticMeshComponent)
    actual={c.static_mesh.get_name():c.get_instance_count() for c in groups if c.static_mesh}
    print('PCG_ON_DISK',code,comp.get_editor_property('generated'),len(groups),sum(actual.values()))
    assert actual==expected,(code,actual)
    report['regions'][code]=sum(actual.values())
    report['instances']+=sum(actual.values())
    report['groups']+=len(groups)
    rocks=live[code+'_Groves'].get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
    for c in rocks:
        if c.static_mesh.get_name()=='SM_Ashwood_Rock_A':
            assert c.get_instance_count()==original[code+'_2']
            report['rocks']+=c.get_instance_count()
        else: assert c.get_instance_count()==0
for n,p in known.items():
    if not n.startswith('P0_'):continue
    a=live[n]
    loc=a.get_actor_location()
    assert a.get_package().get_path_name()==p['package']
    assert max(abs(x-y) for x,y in zip(p['xyz'],(loc.x,loc.y,loc.z)))<.5,n
    report['port_actors']+=1
for n in sorted(tracked):
    if n.startswith('E09_Docks_'):
        a=live[n]
        assert a.static_mesh_component.static_mesh and a.actor_has_tag('HOE_East_Docks')
        report['docks'].append(n)
ground=live['E09_HarbourGround'].static_mesh_component.static_mesh
assert ground.get_name()=='SM_harbour_Terrain' and ground.get_material(0).get_name()=='M_EastTerrain'
assert report['port_actors']==511 and len(results)==15
(src/'verified_pcg.json').write_text(json.dumps(report,indent=2))
print('EAST_PCG_VERIFIED',report)
