"""Keep the existing PCG species, masks, densities and original map intact."""
from pathlib import Path
import sys
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_forest import dest,eal
b=dest+'/BM_W05Summits'
g=dest+'/PCG_West_W05Summits'
new=u.load_asset(b) if eal.does_asset_exist(b) else eal.duplicate_asset(dest+'/BM_W05Drainage',b)
assert new and eal.save_loaded_asset(new,False)
if not eal.does_asset_exist(g):
    graph=eal.duplicate_asset(dest+'/PCG_West_W05Drainage',g)
    changed=0
    for node in graph.get_editor_property('nodes'):
        label=str(node.get_editor_property('node_title'))
        if label not in ('Trees','Trunks','MidForest','FarForest','Edge','Undergrowth','Grass'):continue
        settings=node.get_settings()
        assert settings.get_editor_property('map').get_name()=='BM_W05Drainage'
        settings.set_editor_property('map',new)
        changed+=1
    assert changed==7
    graph.force_notification_for_editor()
    assert eal.save_loaded_asset(graph,False)
    print('W05_SUMMIT_MAP',changed,len(graph.get_editor_property('nodes')))
