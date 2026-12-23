"""Apply verified W06 detail only to Province_West. Run from the active Unreal editor."""
import sys,time,traceback
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_violet import spawn,tag,current,commit,read,dirty,actors,world,groups,out,src,dest,install
from place_w05_detail import editor
from violet_sites import json
key='W06_PCG_TidalMargins'
def banks(cur,before,key=key,manifest='riparian',graph_name='PCG_W06_TidalMargins',nodes=3,report='fringe_saved'):
    layers=read(src/(manifest+'.json'))
    graph=u.load_asset(dest+'/'+graph_name)
    assert graph and len(graph.get_editor_property('nodes'))==nodes*len(layers)
    v=cur.get(key)
    if not v:
        lo=[min(q['lo'][i] for q in layers.values())-1400 for i in range(3)]
        hi=[max(q['hi'][i] for q in layers.values())+1400 for i in range(3)]
        v=spawn(u.PCGVolume,key,[(a+b)/2 for a,b in zip(lo,hi)])
        v.set_actor_scale3d(u.Vector(1,1,1));_,e=v.get_actor_bounds(False)
        v.set_actor_scale3d(u.Vector(*[(a-b)*.5/d for a,b,d in zip(hi,lo,[e.x,e.y,e.z])]))
        c=v.get_editor_property('pcg_component')
        c.set_editor_property('generation_trigger',u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
        c.set_editor_property('is_component_partitioned',False)
        v.get_component_by_class(u.BrushComponent).set_visibility(False,False)
    assert v.actor_has_tag(tag)
    c=v.get_editor_property('pcg_component')
    total=sum(q['count']for q in layers.values())
    if c.get_graph()!=graph or not c.get_editor_property('generated'):
        assert v.get_package().get_path_name() not in before
        v.modify();c.modify();c.set_graph(graph);c.generate(True)
        end=time.monotonic()+80
        while not c.get_editor_property('generated') or sum(groups(v).values())!=total:
            assert time.monotonic()<end,groups(v)
            yield
        for _ in range(5):yield
        commit([v],before)
    counts=groups(v)
    print('VIOLET_FRINGE',sum(counts.values()),dict(counts))
    assert sum(counts.values())==total
    (src/(report+'.json')).write_text(json.dumps(dict(package=v.get_package().get_path_name(),counts=counts),indent=1))
def refresh_old_bank(cur,before):
    v=cur['W06_PCG_Riverbanks']
    c=v.get_editor_property('pcg_component')
    g=u.load_asset(dest+'/PCG_W06_Backwater')
    assert g and not c.get_editor_property('is_component_partitioned')
    if c.get_graph()==g and c.get_editor_property('generated'):return
    assert c.get_graph().get_name() in ('PCG_W06_Riverbanks','PCG_W06_Backwater')
    assert v.get_package().get_path_name() not in before
    v.modify();c.modify()
    if c.get_editor_property('generated'):
        c.cleanup_local(True)
        end=time.monotonic()+70
        while c.get_editor_property('generated'):
            assert time.monotonic()<end
            yield
        yield
    c.set_graph(g);c.generate(True)
    end=time.monotonic()+75
    while not c.get_editor_property('generated') or sum(groups(v).values())<985:
        assert time.monotonic()<end,groups(v)
        yield
    for _ in range(4):yield
    assert not any('ReedPatch' in k for k in groups(v))
    commit([v],before)
    print('VIOLET_BACKWATER_ACTIVE',dict(groups(v)))
def apply_meshes(cur,before,records,name):
    meshes={n:u.load_asset(dest+'/SM_'+n) for n in {v[0]for v in records.values()}}
    assert all(meshes.values()),[n for n,m in meshes.items()if not m]
    created=[];result={}
    for k,(n,p,y,solid) in records.items():
        a=cur.get(k)
        if not a:
            a=spawn(u.StaticMeshActor,k,p,y);c=a.static_mesh_component
            c.set_static_mesh(meshes[n]);c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
            if not solid:c.set_editor_property('ld_max_draw_distance',45000 if 'OldRoof' in k else 99000)
            cur[k]=a
            created.append(a)
        assert a.actor_has_tag(tag) and a.static_mesh_component.static_mesh==meshes[n],k
        assert (a.get_actor_location()-u.Vector(*p)).length()<1,k
        result[k]=a.get_package().get_path_name()
        if len(created)==15:commit(created,before);created=[];yield
    commit(created,before)
    (src/(name+'_actors.json')).write_text(json.dumps(result,indent=1))
    print('VIOLET_DETAIL',name,len(records))
def finish_materials(cur,before,spec):
    palette={k:u.load_asset(v) for k,v in spec['materials'].items()}
    assert all(palette.values())
    touched=[];report={};skip=[]
    for name,row in spec['houses'].items():
        a=cur.get(name)
        if not a or a.get_package().get_path_name() in before:skip.append(name);continue
        c=a.static_mesh_component
        assert c.static_mesh.get_name()==row['mesh'],name
        slots=[str(s) for s in c.get_material_slot_names()]
        rules={k.lower():v for k,v in row['overrides'].items()}
        changes=[]
        for i in range(c.get_num_materials()):
            old=c.get_material(i)
            if not old:continue
            rule=rules.get((slots[i] if row['by_slot'] else old.get_name()).lower())
            if not rule or old==palette[rule]:continue
            if not changes:a.modify();c.modify();touched.append(a)
            changes.append((i,old.get_name(),rule))
            c.set_material(i,palette[rule])
        if changes:report[name]=[a.get_package().get_path_name(),changes]
        if len(touched)==16:commit(touched,before);touched=[];yield
    commit(touched,before)
    if report:
        with (src/'surface_log.jsonl').open('a')as f:f.write(json.dumps(report)+'\n')
    print('VIOLET_MATERIALS',len(report),sum(len(r[1]) for r in report.values()),'skipped',skip[:12])
def run():
    assert not editor.is_in_play_in_editor() and world.get_name()=='Province_West'
    before=dirty();sel=actors.get_selected_level_actors()
    base={r['name']:[r['name'],r['center'],0,True]for r in read(src/'banks.json')}
    spec=read(src/'guild.json') if (src/'guild.json').exists()else dict(houses={},records={},materials={})
    labels={key,'W06_PCG_Riverbanks',*base,*spec['records'],*spec['houses']}
    assert all(n.startswith(('W06_','L1_','West_River_37','West_River_38'))for n in labels)
    cur=current(labels)
    try:
        yield from apply_meshes(cur,before,base,'peat')
        try:yield from banks(cur,before)
        except Exception:u.log_error(traceback.format_exc())
        try:yield from refresh_old_bank(cur,before)
        except Exception:u.log_error(traceback.format_exc())
        if spec['records']:
            yield from apply_meshes(cur,before,spec['records'],'guild')
            yield from finish_materials(cur,before,spec)
            assert all(cur[n].static_mesh_component.get_material(0).get_name()=='M_W05_River' for n in ('West_River_37','West_River_38'))
    finally:
        actors.set_selected_level_actors(sel)
    print('VIOLET_DETAIL_DONE',list(dirty()-before)[:6])
if __name__=='__main__':install(run)
