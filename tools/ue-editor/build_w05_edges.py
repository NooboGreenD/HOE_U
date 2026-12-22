from pathlib import Path
import sys,json
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import build_west_watershed as ws
from build_w05_floor import dest,src,eal
m=u.load_asset(dest+'/M_W05_Basin')
assert m
ws.dest=dest
for r in json.loads((src/'wet_edges.json').read_text()):
    if not eal.does_asset_exist(dest+'/SM_'+r['name']):ws.bake(r,m)
print('W05_EDGES_READY')
