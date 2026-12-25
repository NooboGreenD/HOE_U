"""Keep the wild PCG meadow out of the paved area in W06 only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import *
import unreal as u
eal=u.EditorAssetLibrary
folder=dest+'/Pass'
bm_path=folder+'/BM_W06_Courts'
g_path=folder+'/PCG_W06_Courts'
if not eal.does_asset_exist(bm_path):
    bm=eal.duplicate_asset(folder+'/BM_WestRanges',bm_path)
    assert bm
    # Cover the half-ring within the curtain wall, leaving the cliffs and landward slopes intact.
    circles=[(*polar(285,a),111) for a in range(10,171,10)]
    circles.extend([(239,12,68),(-239,12,68),(352,-29,43),(-352,-29,43)])
    for i,(x,y,r) in enumerate(circles):
        assert bm.clear_around(u.Vector2D(*xy('harbour',x,y)),r*100)
        print('COURT_MASK',i)
    assert eal.save_loaded_asset(bm,False)
if not eal.does_asset_exist(g_path):
    g=eal.duplicate_asset(folder+'/PCG_West_Pass',g_path)
    assert g
    bm=u.load_asset(bm_path)
    in_use=[]
    for node in g.get_editor_property('nodes'):
        s=node.get_settings()
        if not isinstance(s,u.HoePlantingSettings):continue
        name=str(node.get_editor_property('node_title'))
        if name in ('Heather','HeathPatches','Meadow'):
            assert s.get_editor_property('map').get_path_name().startswith(folder+'/BM_WestRanges')
            s.set_editor_property('map',bm)
            in_use.append(name)
    print('COURT_STRATA',in_use)
    assert len(in_use)==3
    g.force_notification_for_editor();assert eal.save_loaded_asset(g,False)
print('COURT_MASK_READY')
