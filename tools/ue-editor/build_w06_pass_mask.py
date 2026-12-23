"""Only mask W06 route, station, gated pass and civic lots. Preserve preexisting W06 clearings."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import *
import unreal as u
eal=u.EditorAssetLibrary
folder=dest+'/Pass'
if not eal.does_directory_exist(folder):eal.make_directory(folder)
path=folder+'/BM_WestRanges'
if not eal.does_asset_exist(path):
    bm=eal.duplicate_asset(dest+'/BM_WestRanges',path)
    points=json.loads((src/'alignment.json').read_text())['clear']
    for i,(x,y,r) in enumerate(points):
        assert bm.clear_around(u.Vector2D(x,y),r)
        if i%10==0:print('VIOLET_CORRIDOR',i,len(points))
    assert eal.save_loaded_asset(bm,False)
bm=u.load_asset(path)
if not eal.does_asset_exist(folder+'/PCG_West_Pass'):
    g=eal.duplicate_asset(dest+'/PCG_West_Violet',folder+'/PCG_West_Pass')
    labels=[]
    for node in g.get_editor_property('nodes'):
        s=node.get_settings()
        if isinstance(s,u.HoePlantingSettings) and s.get_editor_property('biomes') & 6:
            s.set_editor_property('map',bm)
            labels.append(str(node.get_editor_property('node_title')))
    print('VIOLET_CORRIDOR_LAYERS',labels)
    assert 'Mushrooms' in labels and 'Oaks' in labels
    g.force_notification_for_editor()
    assert eal.save_loaded_asset(g,False)
print('VIOLET_CORRIDOR_READY')
