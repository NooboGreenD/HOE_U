"""Apply viaduct superstructures, populate W05 banks, display the measured parked consist.
Only the preview group is editor-only. Never use these actors for movement or collision.
"""
import json,sys,math,time
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,current,read,dirty,commit,actors
from place_w05_detail import groups,out,world
from sculpt_w05_basin import install
s=src.parent/'ET40'
path='/Game/HOE/Art/ET20/'
def display(cur,before,selected):
    rows=read(s/'preview.json')
    assets={name:u.load_asset(path+name) for name,*_ in rows}
    assert all(assets.values())
    created=[]
    try:
        for i,(name,p,yaw,sx) in enumerate(rows):
            key='ET20_Preview_%03d_%s'%(i,name[8:])
            if key in cur:
                a=cur[key]
                assert a.actor_has_tag('ET20_Preview') and a.get_editor_property('is_editor_only_actor')
                assert a.static_mesh_component.static_mesh==assets[name]
                continue
            a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*p),u.Rotator(yaw=yaw))
            assert a
            created.append(a)
            a.set_actor_label(key)
            a.set_editor_property('tags',['ET20_Preview'])
            a.set_editor_property('is_editor_only_actor',True)
            a.set_actor_hidden_in_game(True)
            a.set_editor_property('is_spatially_loaded',False)
            a.set_folder_path('West/EternalTrain/Preview')
            c=a.static_mesh_component
            c.set_static_mesh(assets[name])
            c.set_collision_profile_name('NoCollision')
            a.set_actor_scale3d(u.Vector(sx,1,1))
            assert a.get_editor_property('is_editor_only_actor') and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        commit(created,before)
    finally:actors.set_selected_level_actors(selected)
    print('ET20_PREVIEW',len(rows),len(created))
def waterline(cur,before,selected):
    n='W05_PCG_Waterline'
    layout=read(src/'bank20.json')
    g=u.load_asset(out+'PCG_W05_Waterline')
    assert g and len(g.get_editor_property('nodes'))==4*len(layout)
    v=cur.get(n)
    if v:
        assert v.actor_has_tag('HOE_W05_Detail')
    else:
        lo=[min(q['lo'][i] for q in layout.values())-2200 for i in range(3)]
        hi=[max(q['hi'][i] for q in layout.values())+2200 for i in range(3)]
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
        comp.set_editor_property('seed',53082)
        brush,=v.get_components_by_class(u.BrushComponent)
        brush.set_visibility(False,False)
        actors.set_selected_level_actors(selected)
        comp.set_graph(g)
        comp.generate(True)
    comp=v.get_editor_property('pcg_component')
    assert comp.get_graph()==g
    end=time.monotonic()+80
    count=sum(x['count'] for x in layout.values())
    while not comp.get_editor_property('generated') or sum(groups(v).values())<count*.72:
        assert time.monotonic()<end
        yield
    for _ in range(3):yield
    data=groups(v)
    assert count*.72<sum(data.values())<=count
    if n not in cur:commit([v],before)
    (src/'bank20_result.json').write_text(json.dumps(data))
    print('ET20_WATERLINE',sum(data.values()),data)
def run():
    before=dirty()
    selected=actors.get_selected_level_actors()
    sources={n:x for n,x in read(s/'supports.json').items() if n.startswith('Trestle_') and x[2] in ('SM_Kit_Trestle','SM_ET20_Viaduct')}
    assert len(sources)==501
    cur=current(set(sources)|{'W05_PCG_Waterline'})
    display(cur,before,selected)
    yield
    yield from waterline(cur,before,selected)
    viaduct=u.load_asset(path+'SM_ET20_Viaduct')
    assert viaduct
    changes=[]
    for n,(p,yaw,old) in sources.items():
        a=cur[n]
        v=a.get_actor_location()
        assert math.dist((v.x,v.y,v.z),p)<1 and abs(a.get_actor_rotation().yaw-yaw)<.1
        if a.static_mesh_component.static_mesh==viaduct:continue
        assert a.static_mesh_component.static_mesh.get_name()=='SM_Kit_Trestle' and a.get_package().get_path_name() not in before
        changes.append(a)
    for i in range(0,len(changes),60):
        subset=changes[i:i+60]
        for a in subset:
            a.modify()
            c=a.static_mesh_component
            c.modify()
            c.set_static_mesh(viaduct)
            assert c.static_mesh==viaduct
        commit(subset,before)
        yield
    print('ET20_SCENE_DONE',len(changes),'dirty',list(dirty()-before)[:5])
if __name__=='__main__':install(run)
