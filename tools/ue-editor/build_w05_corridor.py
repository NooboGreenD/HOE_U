"""Remove forest and its matching collision only around the W05 access lane."""
import unreal as u
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_forest import dest,eal,src
out=dest+'/PCG_West_W05Walk'
target=dest+'/BM_W05Walk'
if not eal.does_asset_exist(out):
    original='/Game/HOE/World/West/BM_West'
    if eal.does_asset_exist(target):b=u.load_asset(target)
    else:
        b=eal.duplicate_asset(original,target)
        assert b and b.get_path_name().startswith(dest+'/')
        # A duplicated object has to unpack its serialized biome arrays first.
        if abs(b.get_ground_z(9780,-2410))<1:b.post_load() if hasattr(b,'post_load') else None
        print('W05_CLEAR_MAP',b.get_ground_z(9780,-2410))
        assert eal.save_loaded_asset(b,False)
    assert 20<b.get_ground_z(9780,-2410)<160
    for i,(x,y,r) in enumerate(json.loads((src/'travel.json').read_text())['clear']):
        assert b.clear_around(u.Vector2D(x,y),r)
        print('W05_CLEARED',i)
    assert eal.save_loaded_asset(b,False)
    g=eal.duplicate_asset(dest+'/PCG_West_W05Canopy',out)
    count=0
    for n in g.get_editor_property('nodes'):
        label=str(n.get_editor_property('node_title'))
        if label not in ('Trees','Trunks','MidForest','FarForest','Edge','Undergrowth','Grass'):continue
        s=n.get_settings()
        assert s.get_editor_property('map').get_path_name().split('.')[0]==original
        s.set_editor_property('map',b)
        count+=1
    assert count==7
    g.force_notification_for_editor()
    assert eal.save_loaded_asset(g,False)
    print('W05_LANE_CLEARED',count)
