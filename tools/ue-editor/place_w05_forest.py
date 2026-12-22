"""Install the seasonal graph in the open western level. Only save the Nature_West volume."""
import unreal as u
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_detail import commit
src=Path(__file__).resolve().parents[2]/'HOE/Saved/W05Detail'
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West' and not editor.is_in_play_in_editor()
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
save=u.EditorLoadingAndSavingUtils
def dirty():return {p.get_path_name() for p in list(save.get_dirty_map_packages())+list(save.get_dirty_content_packages())}
a,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='Nature_West']
assert a.get_package().get_path_name()=='/Game/__ExternalActors__/HOE/Maps/Province_West/9/1Q/64ACHXNTU5QN5NR4QZ2I4G'
comp=a.get_editor_property('pcg_component')
graph=u.load_asset('/Game/HOE/World/West/Ashwood/PCG_West_W05Canopy')
assert graph and len(graph.get_editor_property('nodes'))==105
assert comp.get_editor_property('generation_trigger')==u.PCGComponentGenerationTrigger.GENERATE_AT_RUNTIME
assert comp.get_editor_property('seed')==505 and comp.get_editor_property('is_component_partitioned')
before=dirty()
assert a.get_package().get_path_name() not in before
if comp.get_graph()!=graph:
    assert comp.get_graph().get_path_name() in ('/Game/HOE/World/West/PCG_West_Nature.PCG_West_Nature',
        '/Game/HOE/World/West/Ashwood/PCG_West_W05Grove.PCG_West_W05Grove')
    a.modify()
    comp.modify()
    comp.set_graph(graph)
    assert comp.get_graph()==graph
    commit([a],before)
print('W05_RUNTIME_APPLIED',comp.get_graph(),len(before),len(dirty()))
towns=json.loads((src/'towns.json').read_text())
wp=u.WorldPartitionBlueprintLibrary
raw=wp.get_actor_descs()
ds=raw[1] if isinstance(raw,tuple) else raw
selected=[d for d in ds if str(d.get_editor_property('label')) in towns or str(d.get_editor_property('label')).startswith('Shard_00')
          or str(d.get_editor_property('label')).startswith('W05_') and str(d.get_editor_property('label')).endswith('_Yards')]
wp.load_actors([d.get_editor_property('guid') for d in selected])
print('W05_TOWNS_VISIBLE',len(selected),'UNSAVED',len(dirty()))
