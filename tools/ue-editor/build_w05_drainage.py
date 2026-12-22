"""Clear the new channels only in the regional W05 biome map."""
from pathlib import Path
import sys,json
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_forest import dest,eal,src
target=dest+'/BM_W05Drainage'
graph=dest+'/PCG_West_W05Drainage'
if not eal.does_asset_exist(graph):
    b=u.load_asset(target) if eal.does_asset_exist(target) else eal.duplicate_asset(dest+'/BM_W05Walk',target)
    assert b and b.get_path_name().startswith(target)
    assert eal.save_loaded_asset(b,False)
    assert 20<b.get_ground_z(9780,-2410)<160
    points=json.loads((src/'drainage.json').read_text())['mask']
    for i,(x,y,r) in enumerate(points):
        assert b.clear_around(u.Vector2D(x,y),r)
        if i%10==0:print('W05_DRAINAGE_CLEAR',i,len(points))
    assert eal.save_loaded_asset(b,False)
    g=eal.duplicate_asset(dest+'/PCG_West_W05Walk',graph)
    count=0
    for n in g.get_editor_property('nodes'):
        label=str(n.get_editor_property('node_title'))
        if label not in ('Trees','Trunks','MidForest','FarForest','Edge','Undergrowth','Grass'):continue
        s=n.get_settings()
        assert s.get_editor_property('map').get_path_name().split('.')[0]==dest+'/BM_W05Walk'
        s.set_editor_property('map',b)
        count+=1
    assert count==7
    g.force_notification_for_editor()
    assert eal.save_loaded_asset(g,False)
    print('W05_DRAINAGE_DONE',count)
