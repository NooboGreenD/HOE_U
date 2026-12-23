"""Swap the W05 corridor meshes in place and regenerate the river habitats in the current editor."""
from pathlib import Path
import sys,time,json
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,read,actors,commit,out,current,dirty
from place_w05_detail import west,groups,editor
from sculpt_w05_basin import install
def run():
    assert (src/'sculpted.json').is_file()
    before=dirty()
    selected=actors.get_selected_level_actors()
    water=read(src/'basin.json')
    rivers=read(west/'rivers.json')
    names=['West_River_%02d'%i for i in range(37)]
    vol='W05_PCG_Riverbanks'
    cur=current(set(names)|{vol,'Nature_West'})
    edge=read(src/'edge_result.json') if (src/'edge_result.json').is_file() else {}
    meshes=[u.load_asset(out+'SM_'+edge.get(names[i],r['name'])) for i,r in enumerate(water['rows'])]
    assert len(meshes)==37 and all(meshes)
    mat=u.load_asset(out+('M_W05_Basin' if (src/'shores.json').is_file() else 'M_W05_River'))
    graph=u.load_asset(out+'PCG_W05_Flood_Riverbanks')
    assert graph and mat
    for i,n in enumerate(names):
        a=cur[n]
        c=a.static_mesh_component
        assert a.get_package().get_path_name()==rivers[n][1] and rivers[n][1] not in before
        assert c.static_mesh in (meshes[i],) or c.static_mesh.get_name()=='SM_'+n
        assert c.get_material(0)==mat
    changed=[]
    for i,n in enumerate(names):
        a=cur[n]
        c=a.static_mesh_component
        if c.static_mesh==meshes[i]:continue
        a.modify()
        c.modify()
        c.set_static_mesh(meshes[i])
        c.set_material(0,mat)
        c.set_collision_profile_name('NoCollision')
        assert c.static_mesh==meshes[i]
        changed.append(a)
    commit(changed,before)
    print('W05_NEW_WATER_SAVED',len(changed))
    yield
    v=cur[vol]
    comp=v.get_editor_property('pcg_component')
    if comp.get_graph()!=graph or not comp.get_editor_property('generated'):
        assert v.get_package().get_path_name() not in before
        v.modify()
        comp.modify()
        if comp.get_editor_property('generated'):
            comp.cleanup_local(True)
            while comp.get_editor_property('generated'):yield
            yield
        comp.set_graph(graph)
        comp.generate(True)
        deadline=time.monotonic()+180
        while not comp.get_editor_property('generated') or sum(groups(v).values())<.74*sum(p['n'] for p in water['plants']):
            assert time.monotonic()<deadline,groups(v)
            yield
        for _ in range(4):yield
        commit([v],before)
    counts=groups(v)
    saved=read(src/'detail_result.json')
    saved[vol]=dict(counts)
    (src/'detail_result.json').write_text(json.dumps(saved,indent=2))
    print('W05_NEW_BANKS_SAVED',sum(counts.values()))
    yield
    nature=cur['Nature_West']
    runtime=nature.get_editor_property('pcg_component')
    path=out+(runtime.get_graph().get_name() if runtime.get_graph().get_name() in ('PCG_West_W05Summits','PCG_West_Crowns','PCG_West_Ranges','PCG_West_WestRanges') else 'PCG_West_W05Drainage')
    deadline=time.monotonic()+750
    while not u.EditorAssetLibrary.does_asset_exist(path):
        assert time.monotonic()<deadline
        for _ in range(80):yield
    g=u.load_asset(path)
    assert g and len(g.get_editor_property('nodes'))==105
    if runtime.get_graph()!=g:
        assert runtime.get_graph().get_name()=='PCG_West_W05Walk'
        assert nature.get_package().get_path_name() not in before
        nature.modify()
        runtime.modify()
        runtime.set_graph(g)
        assert runtime.get_graph()==g
        commit([nature],before)
    actors.set_selected_level_actors(selected)
    (src/'connected.json').write_text(json.dumps(dict(graph=g.get_name(),pcg=sum(counts.values()),reaches=len(names))))
    print('W05_WATER_COMPLETE',len(names),g.get_name(),list(dirty()-before)[:8])
if __name__=='__main__':install(run)
