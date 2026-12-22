"""Remove gravel dams from island and tributary mouths without changing the saved bed."""
import sys,json,math
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,actors,read,dirty,commit,current,out,tag
def main():
    before=dirty()
    data=read(src/'open_banks.json')
    names={r['actor'] for r in data}
    assert names==set(read(src/'shores.json'))|{'W05_Shoals'}
    cur=current(names)
    updates=[]
    for r in data:
        n=r['actor']
        a=cur[n]
        assert a.actor_has_tag('HOE_West_Watershed' if n=='W05_Shoals' else tag)
        assert a.get_package().get_path_name() not in before
        q=a.get_actor_location()
        assert math.dist((q.x,q.y,q.z),r['center'])<.2
        mesh=u.load_asset(out+'SM_'+r['name'])
        assert mesh
        c=a.static_mesh_component
        if c.static_mesh==mesh:continue
        assert c.static_mesh.get_name()=='SM_'+n
        updates.append((a,c,mesh))
    for a,c,mesh in updates:
        a.modify()
        c.modify()
        c.set_static_mesh(mesh)
        assert c.static_mesh==mesh
    commit([a for a,c,m in updates],before)
    (src/'bank_result.json').write_text(json.dumps({n:cur[n].static_mesh_component.static_mesh.get_name() for n in sorted(names)}))
    print('W05_BANKS_SAVED',len(updates),list(dirty()-before)[:5])
if __name__=='__main__':main()
