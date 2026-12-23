"""Keep the existing PCG species, masks, densities and original map intact."""
from pathlib import Path
import sys
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_forest import dest,eal
b=dest+'/BM_WestRanges'
g=dest+'/PCG_West_Ranges'
existed=eal.does_asset_exist(b)
new=u.load_asset(b) if existed else eal.duplicate_asset(dest+'/BM_W05Summits',b)
assert new
if not existed:assert eal.save_loaded_asset(new,False)
if not eal.does_asset_exist(g):
    graph=eal.duplicate_asset(dest+'/PCG_West_W05Summits',g)
    changed=0
    for node in graph.get_editor_property('nodes'):
        label=str(node.get_editor_property('node_title'))
        settings=node.get_settings()
        if not isinstance(settings,u.HoePlantingSettings):continue
        assert settings.get_editor_property('map').get_name() in ('BM_W05Summits','BM_West')
        print('WEST_PLANT_LAYER',label)
        settings.set_editor_property('map',new)
        changed+=1
    assert changed==25
    graph.force_notification_for_editor()
    assert eal.save_loaded_asset(graph,False)
    print('WEST_RANGES_MAP',changed,len(graph.get_editor_property('nodes')))
