"""Apply the second PCG pass. Run one province per editor update, with generation checks."""
import sys,json,time,traceback
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import build_east_pcg as b
src=b.src
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'
assert not editor.is_in_play_in_editor()
save=u.EditorLoadingAndSavingUtils
def dirty():
    return {p.get_path_name() for p in list(save.get_dirty_content_packages())+list(save.get_dirty_map_packages())}


def run():
    cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
    codes=[6,9]+[i for i in range(1,16) if i not in (9,6)]
    results={}
    for k in codes:
        code='E%02d'%k
        v=cur[code+'_PCG_Vegetation']
        comp=v.get_editor_property('pcg_component')
        graph=comp.get_graph()
        assert graph.get_name()=='PCG_'+code+'_Vegetation' and v.actor_has_tag('HOE_East_PCG')
        assert graph.get_package().get_path_name() not in dirty()
        assert v.get_package().get_path_name() not in dirty() or k==6
        existing={c.static_mesh.get_name():c.get_instance_count() for c in v.get_components_by_class(u.InstancedStaticMeshComponent) if c.static_mesh}
        if 'SM_East_PineRidge' in existing and len(existing)==18 and v.get_package().get_path_name() not in dirty():
            results[code]=existing
            continue
        nodes={str(n.get_editor_property('node_title')):n for n in graph.get_editor_property('nodes')}
        assert 'Canopy - Meshes' in nodes,list(nodes)
        spawner=nodes['Canopy - Meshes'].get_settings()
        selector=spawner.get_editor_property('mesh_selector_parameters')
        entries=[b.put(u.PCGMeshSelectorWeightedEntry(),descriptor=b.descriptor(path,7300,True),weight=weight)
                 for path,weight in b.canopy(k)]
        changed=[]
        if k in (6,9):
            for i,layer in enumerate(b.layers):
                node=nodes[layer[0]+' - Terrain samples'].get_settings()
                assert isinstance(node,u.PCGCreatePointsSettings)
                changed.append((node,b.samples_for(k,i)))
        graph.modify()
        spawner.modify()
        selector.modify()
        selector.set_editor_property('mesh_entries',entries)
        spawner.set_editor_property('seed',38401+k)
        for node,vals in changed:
            node.modify()
            node.set_editor_property('points_to_create',vals)
        graph.force_notification_for_editor()
        assert u.EditorAssetLibrary.save_loaded_asset(graph,False)
        print('EAST_REGEN',code)
        for _ in range(10):yield
        # A change in the selector alone can reuse components for unchanged points.
        comp.cleanup_local(True)
        deadline=time.monotonic()+15
        while comp.get_editor_property('generated'):
            assert time.monotonic()<deadline,code
            yield
        yield
        comp.generate(True)
        deadline=time.monotonic()+15
        expected=sum(v for key,v in b.manifest.items() if key.startswith(code+'_'))
        while True:
            yield
            groups=v.get_components_by_class(u.InstancedStaticMeshComponent)
            stats={c.static_mesh.get_name():c.get_instance_count() for c in groups if c.static_mesh and c.get_instance_count()}
            ready=comp.get_editor_property('generated') and 'SM_East_PineRidge' in stats and not any('Mid_' in key for key in stats)
            if ready and .80*expected<sum(stats.values())<=expected:break
            assert time.monotonic()<deadline,(code,stats)
        for _ in range(5):yield
        stats={c.static_mesh.get_name():c.get_instance_count() for c in v.get_components_by_class(u.InstancedStaticMeshComponent) if c.static_mesh}
        assert len(stats)==18 and .80*expected<sum(stats.values())<=expected,(code,stats)
        assert not any('Mid_' in key for key in stats)
        assert save.save_packages([v.get_package()],False)
        results[code]=stats
        print('EAST_CANOPY_RESULT',code,sum(stats.values()),len(stats))
        yield
    (src/'pcg_result.json').write_text(json.dumps(results,indent=2))
    print('EAST_CANOPY_DONE',len(results),sum(sum(g.values()) for g in results.values()),'UNSAVED',len(dirty()))


def install():
    it=run()
    def tick(dt):
        if it.gi_running or editor.is_in_play_in_editor():return
        try:next(it)
        except StopIteration:u.unregister_slate_post_tick_callback(handle)
        except Exception:
            u.unregister_slate_post_tick_callback(handle)
            u.log_error(traceback.format_exc())
    handle=u.register_slate_post_tick_callback(tick)


install()
