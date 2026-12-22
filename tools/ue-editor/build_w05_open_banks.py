from pathlib import Path
import sys,json
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import build_west_watershed as ws
from build_w05_floor import dest,src,eal
relief=u.load_asset(ws.dest+'/M_WestRelief')
sand=u.load_asset(dest+'/M_W05_Road')
assert relief and sand
ws.dest=dest
for r in json.loads((src/'open_banks.json').read_text()):
    if not eal.does_asset_exist(dest+'/SM_'+r['name']):ws.bake(r,relief if r['actor']=='W05_Shoals' else sand)
print('W05_BANKS_READY')
