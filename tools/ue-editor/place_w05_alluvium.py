"""Final shallow bank shelves and world-space ripples, plus a native interaction smoke test."""
import sys,json,importlib
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,actors,read,dirty,commit,current,out,spawn,tag
import test_w05_interiors as interaction
def apply():
    before=dirty()
    selection=actors.get_selected_level_actors()
    water=read(src/'basin.json')
    edge=read(src/'edge_result.json') if (src/'edge_result.json').is_file() else {}
    rows=read(src/'silt.json')
    names=['West_River_%02d'%i for i in range(37)]
    cur=current(set(names)|set(r['name'] for r in rows)|set(read(src/'towns.json')))
    m=u.load_asset(out+'M_W05_Basin')
    assert m
    meshes={r['name']:u.load_asset(out+'SM_'+r['name']) for r in rows}
    assert all(meshes.values())
    for i,n in enumerate(names):
        c=cur[n].static_mesh_component
        assert c.static_mesh.get_name()=='SM_'+edge.get(n,water['rows'][i]['name'])
        assert c.get_material(0).get_name() in ('M_W05_River','M_W05_Basin')
        assert cur[n].get_package().get_path_name() not in before
    added=[]
    for r in rows:
        n=r['name']
        if n in cur:
            assert cur[n].actor_has_tag(tag)
            continue
        a=spawn(u.StaticMeshActor,n,r['center'],0,False)
        c=a.static_mesh_component
        c.set_static_mesh(meshes[n])
        c.set_collision_profile_name('NoCollision')
        c.set_cast_shadow(False)
        added.append(a)
    for n in names:
        a=cur[n]
        c=a.static_mesh_component
        if c.get_material(0)!=m:
            a.modify()
            c.modify()
            c.set_material(0,m)
            added.append(a)
    commit(added,before)
    actors.set_selected_level_actors(selection)
    (src/'shores.json').write_text(json.dumps([r['name'] for r in rows]))
    print('W05_ALLUVIUM_SAVED',len(added),list(dirty()-before)[:5])
    importlib.reload(interaction)
    interaction.check()
if __name__=='__main__':apply()
