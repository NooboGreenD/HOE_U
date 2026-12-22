"""Update the 37 W05 river surfaces and local PCG volumes in the running editor."""
import json,shutil,stat,time,traceback
from collections import Counter
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[2]/'HOE'
src=root/'Saved/W05Detail'
west=root/'Saved/WestSurface'
out='/Game/HOE/World/West/Ashwood/'
old='/Game/HOE/World/West/Watershed/'
def read(p):return json.loads(p.read_text())
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower() or not editor.is_in_play_in_editor()
save=u.EditorLoadingAndSavingUtils
def dirty():return {p.get_path_name() for p in list(save.get_dirty_map_packages())+list(save.get_dirty_content_packages())}
def commit(items,before):
    packs={a.get_package().get_path_name():a.get_package() for a in items}
    assert len(items)==len(packs)
    assert all(n.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/') and n not in before for n in packs)
    if not items:return
    backup=src/'Before'
    backup.mkdir(exist_ok=True)
    restore=[]
    try:
        for n in packs:
            p=root/'Content'/(n[6:]+'.uasset')
            if not p.exists():continue
            if not (backup/p.name).exists():shutil.copy2(p,backup/p.name)
            if not p.stat().st_mode & stat.S_IWRITE:
                restore.append(p)
                p.chmod(stat.S_IREAD|stat.S_IWRITE)
        assert save.save_packages(list(packs.values()),False)
        assert not dirty().intersection(packs)
    finally:
        for p in restore:
            if p.exists():p.chmod(stat.S_IREAD)
        if restore:
            with (src/'read_only.jsonl').open('a') as f:f.write(json.dumps([p.name for p in restore])+'\n')
def groups(v):
    cnt=Counter()
    for c in v.get_components_by_class(u.InstancedStaticMeshComponent):
        if c.static_mesh and c.get_instance_count():
            assert c.is_visible()
            cnt[c.static_mesh.get_name()]+=c.get_instance_count()
    return cnt
def run():
    cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
    selected=actors.get_selected_level_actors()
    before=dirty()
    material=u.load_asset(out+'M_W05_River')
    assert material
    banks=read(west/'banks.json')['W05']
    sites=read(west/'w05_plants.json')
    floor=read(src/'floor.json')
    rivers=read(west/'rivers.json')
    jobs=[('W05_PCG_Riverbanks','PCG_W05_Riverbanks',sum(x['n'] for x in banks)),
          ('W05_Sites_PCG_Riverbanks','PCG_W05_Sites_Riverbanks',sum(x['n'] for x in sites)),
          ('W05_PCG_Clearings','PCG_W05_Clearings',sum(x['count'] for x in floor.values()))]
    layouts={'W05_PCG_Clearings':floor}
    if (src/'court.json').is_file():
        court=read(src/'court.json')
        layouts['W05_PCG_Dooryards']=court
        jobs.append(('W05_PCG_Dooryards','PCG_W05_Dooryards',sum(x['count'] for x in court.values())))
    graphs={}
    for n,key,_ in jobs:
        g=u.load_asset(out+key)
        assert g and len(g.get_editor_property('nodes'))==(4*len(layouts[n]) if n in layouts else 16)
        graphs[n]=g
        if n in cur:
            a=cur[n]
            assert a.actor_has_tag('HOE_West_Watershed') or a.actor_has_tag('HOE_W05_Detail')
            assert a.get_package().get_path_name() not in before,n
        else:assert n in layouts
    pending=[]
    for i in range(37):
        n='West_River_%02d'%i
        a=cur[n]
        package=rivers[n][1]
        assert a.get_package().get_path_name()==package and package not in before,n
        c=a.static_mesh_component
        assert c.static_mesh.get_path_name()==old+'SM_'+n+'.SM_'+n,n
        if c.get_material(0)!=material:
            assert c.get_material(0).get_name()=='M_WestFlow',n
            pending.append(a)
    for a in pending:
        a.modify()
        c=a.static_mesh_component
        c.modify()
        c.set_material(0,material)
        assert c.get_material(0)==material
    commit(pending,before)
    print('W05_RIVERS_SAVED',len(pending))
    yield
    report={}
    for n,key,count in jobs:
        g=graphs[n]
        v=cur.get(n)
        if not v:
            lo=[min(q['lo'][i] for q in layouts[n].values())-2200 for i in range(3)]
            hi=[max(q['hi'][i] for q in layouts[n].values())+2200 for i in range(3)]
            v=actors.spawn_actor_from_class(u.PCGVolume,u.Vector(*[(a+b)/2 for a,b in zip(lo,hi)]))
            v.set_actor_label(n)
            v.set_editor_property('tags',['HOE_W05_Detail','W05'])
            v.set_editor_property('is_spatially_loaded',False)
            v.set_folder_path('West/Watershed/W05')
            v.set_actor_scale3d(u.Vector(1,1,1))
            _,e=v.get_actor_bounds(False)
            v.set_actor_scale3d(u.Vector(*[(a-b)*.5/d for a,b,d in zip(hi,lo,[e.x,e.y,e.z])]))
            comp=v.get_editor_property('pcg_component')
            comp.set_editor_property('generation_trigger',u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
            comp.set_editor_property('is_component_partitioned',False)
            comp.set_editor_property('seed',53058)
            brush,=v.get_components_by_class(u.BrushComponent)
            brush.set_visibility(False,False)
            actors.set_selected_level_actors(selected)
        comp=v.get_editor_property('pcg_component')
        assert not comp.get_editor_property('is_component_partitioned')
        changed=comp.get_graph()!=g or not comp.get_editor_property('generated')
        if changed:
            if n in cur and comp.get_graph()!=g:assert comp.get_graph().get_path_name()==old+key+'.'+key
            v.modify()
            comp.modify()
            if comp.get_editor_property('generated'):
                comp.cleanup_local(True)
                end=time.monotonic()+45
                while comp.get_editor_property('generated'):
                    assert time.monotonic()<end,n
                    yield
                yield
            comp.set_graph(g)
            comp.generate(True)
        end=time.monotonic()+75
        while True:
            yield
            actual=groups(v)
            if comp.get_editor_property('generated') and sum(actual.values())>.74*count:break
            assert time.monotonic()<end,(n,count,actual)
        for _ in range(3):yield
        actual=groups(v)
        assert .74*count<sum(actual.values())<=count and all(x.startswith('SM_W05_') for x in actual),(n,actual)
        assert comp.get_graph()==g
        if changed:commit([v],before)
        report[n]=dict(actual)
        print('W05_PCG_SAVED',n,sum(actual.values()),dict(actual))
    (src/'detail_result.json').write_text(json.dumps(report,indent=2))
    print('W05_DETAIL_COMPLETE',sum(sum(c.values()) for c in report.values()),'UNSAVED',list(dirty()-before))
def install():
    it=run()
    def step(dt):
        if it.gi_running or editor.is_in_play_in_editor():return
        try:next(it)
        except StopIteration:u.unregister_slate_post_tick_callback(handle)
        except Exception:
            u.unregister_slate_post_tick_callback(handle)
            u.log_error(traceback.format_exc())
    handle=u.register_slate_post_tick_callback(step)
if __name__=='__main__':install()
