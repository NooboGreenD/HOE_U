"""Run in the open level. Only retire overlapping tree batches after PCG has generated them."""
import json,traceback,time
from pathlib import Path
import unreal as u
src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
manifest=json.loads((src/'pcg.json').read_text())
known=json.loads((src/'port_actors.json').read_text())
old_counts=json.loads((src/'groves.json').read_text())
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'
assert not editor.is_in_play_in_editor()
save=u.EditorLoadingAndSavingUtils
tag='HOE_East_PCG'
def dirty():
    return {p.get_path_name():p for p in list(save.get_dirty_content_packages())+list(save.get_dirty_map_packages())}


def run():
    cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
    codes=['E09']+['E%02d'%k for k in range(1,16) if k!=9]
    before=dirty()
    graphs={}
    old={}
    for code in codes:
        graphs[code]=u.load_asset('/Game/HOE/World/East/PCG/PCG_'+code+'_Vegetation')
        assert graphs[code] and len(graphs[code].get_editor_property('nodes'))==24
        label=code+'_Groves'
        a=cur[label]
        assert a.actor_has_tag('HOE_East_Details') and a.get_package().get_path_name()==known[label]['package']
        assert a.get_package().get_path_name() not in before
        old[code]={c.static_mesh.get_name():c for c in a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)}
        assert old[code]['SM_Ashwood_Rock_A'].get_instance_count()==old_counts[code+'_2']
        for i,k in enumerate(['SM_West_SpruceMid_A','SM_West_OakMid_B']):
            assert old[code][k].get_instance_count() in (0,old_counts[code+'_'+str(i)])
        prev=cur.get(code+'_PCG_Vegetation')
        if prev:assert prev.actor_has_tag(tag)
    results={}
    for code in codes:
        label=code+'_PCG_Vegetation'
        v=cur.get(label)
        if not v:
            center,r=cur[code+'_Terrain'].get_actor_bounds(False)
            v=actors.spawn_actor_from_class(u.PCGVolume,center)
            v.set_actor_label(label)
            v.set_editor_property('tags',[tag,code])
            v.set_editor_property('is_spatially_loaded',False)
            v.set_folder_path('East/PCG')
            comp=v.get_editor_property('pcg_component')
            comp.set_editor_property('generation_trigger',u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
            comp.set_editor_property('is_component_partitioned',False)
            v.set_actor_scale3d(u.Vector(1,1,1))
            _,e=v.get_actor_bounds(False)
            assert min(e.x,e.y,e.z)>0
            v.set_actor_scale3d(u.Vector((r.x+5000)/e.x,(r.y+5000)/e.y,(r.z+6000)/e.z))
            comp.set_editor_property('seed',6240+int(code[1:]))
            comp.set_graph(graphs[code])
        comp=v.get_editor_property('pcg_component')
        assert comp.get_graph()==graphs[code] and not comp.get_editor_property('is_component_partitioned')
        if not comp.get_editor_property('generated'):
            comp.generate(True)
        print('EAST_PCG_START',code)
        deadline=time.monotonic()+80
        while not comp.get_editor_property('generated'):
            assert time.monotonic()<deadline,code
            yield
        yield
        components=v.get_components_by_class(u.InstancedStaticMeshComponent)
        counts={c.static_mesh.get_name():c.get_instance_count() for c in components if c.static_mesh}
        total=sum(counts.values())
        eligible=sum(n for k,n in manifest.items() if k.startswith(code+'_'))
        print('EAST_PCG_RESULT',code,total,eligible,len(components))
        assert eligible*.74<total<=eligible and 'SM_East_Meadow' in counts and len(components)>=12,(code,counts)
        for c in components:
            if c.get_instance_count():
                t=c.get_instance_transform(0,True).translation
                assert 3900000<t.x<10450000 and -4800000<t.y<2460000,(code,t)
        packages=[v.get_package()]
        if v.get_package().get_path_name() not in before:
            assert packages[0].get_path_name().startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/')
            for k,p in dirty().items():
                if k.startswith('/Game/__ExternalObjects__/HOE/Maps/Province_West/') and k not in before:
                    packages.append(p)
            assert save.save_packages(packages,False)
        results[code]=counts
        yield
    # Keep the pre-existing non-vegetation rocks and their original transforms.
    packages=[]
    for code in codes:
        a=cur[code+'_Groves']
        for k in ['SM_West_SpruceMid_A','SM_West_OakMid_B']:
            c=old[code][k]
            if c.get_instance_count():
                a.modify()
                c.modify()
                c.clear_instances()
                if a.get_package() not in packages:packages.append(a.get_package())
    if packages: assert save.save_packages(packages,False)
    actors.set_selected_level_actors([])
    (src/'pcg_result.json').write_text(json.dumps(results,indent=2))
    print('EAST_PCG_DONE',len(results),sum(sum(g.values()) for g in results.values()),'UNSAVED',len(dirty()))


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
