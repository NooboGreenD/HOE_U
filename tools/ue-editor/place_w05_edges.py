"""Only replace the five inland edges. Test the saved assets by the actor identities."""
import sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,actors,read,dirty,commit,current,out
def main():
    before=dirty()
    data=read(src/'wet_edges.json')
    names={'West_River_%02d'%r['index']:r['name'] for r in data}
    cur=current(set(names))
    refs=read(src.parent/'WestSurface/rivers.json')
    queue=[]
    for n,key in names.items():
        a=cur[n]
        assert a.get_package().get_path_name()==refs[n][1] and refs[n][1] not in before
        c=a.static_mesh_component
        assert c.get_material(0).get_name()=='M_W05_Basin'
        mesh=u.load_asset(out+'SM_'+key)
        assert mesh
        if mesh==c.static_mesh:continue
        assert c.static_mesh.get_name()=='SM_'+key[:-5]
        queue.append((a,c,mesh))
    for a,c,mesh in queue:
        a.modify()
        c.modify()
        c.set_static_mesh(mesh)
        assert c.static_mesh==mesh
    commit([a for a,c,m in queue],before)
    (src/'edge_result.json').write_text(json.dumps(names))
    print('W05_EDGES_SAVED',len(queue),list(dirty()-before))
if __name__=='__main__':main()
