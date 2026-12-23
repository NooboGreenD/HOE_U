"""Refresh only the five new lane meshes and the planting map in the loaded west."""
import unreal as u
import sys,json,traceback,importlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,current,commit,read,dirty,actors,out
from place_w05_detail import world,west
from sculpt_w05_basin import install
import place_west_ranges,place_west_forecourts,build_west_forecourts as baker
for mod in (place_west_ranges,place_west_forecourts,baker):importlib.reload(mod)
def work():
    before=dirty()
    place_west_ranges.check_relief()
    rows=read(west/'courts.json')
    names=set(read(west/'court_actors.json'))
    cur=current(names)
    assert len(names.intersection(cur))==10
    pending=[]
    for i,k in enumerate(baker.districts):
        name=baker.districts[k]+'_'+k.title()+'_Lanes'
        row=rows[k]
        asset=row['assets'][name]
        assert asset not in before and asset not in dirty()
        a=cur[name]
        assert a.actor_has_tag('HOE_BranchApproach') and a.static_mesh_component.static_mesh==u.load_asset(asset)
        _,lane,_,routes=baker.forecourt(k,i)
        assert a.get_package().get_path_name()==read(west/'court_actors.json')[name]
        assert (a.get_actor_location()-u.Vector(*row['pos'])).length()<1
        assert abs(a.get_actor_rotation().yaw-row['angle'])<.01
        pending.append(a)
        if row['routes']==routes:continue
        assert baker.bake(name,lane,True)==asset
        row['routes']=routes
        yield
    (west/'courts.json').write_text(json.dumps(rows))
    # Rebuilding a mesh updates its world partition bounds. Only save the five
    # freshly created actors after checking their tags, meshes and placement.
    touched=[a for a in pending if a.get_package().get_path_name() in dirty()]
    commit(touched,before-{a.get_package().get_path_name() for a in touched})
    yield from place_west_forecourts.make()
    for _ in range(90):yield
    place_west_forecourts.verify_slope()
    print('WEST_APPROACHES_DONE',list(dirty())[:9])
if __name__=='__main__':install(work)
