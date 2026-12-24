from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_w06_relief import *
init()
ws.dest=dest
for row in read('talus'):
    if not eal.does_asset_exist(dest+'/SM_'+row['name']):ws.bake(row,u.load_asset(ash+'M_W05_Road'))
    print('VIOLET_SLOPE',row['name'])
plants('PCG_W06_RailTalus','talusplants','.talus')
print('VIOLET_FILL_READY')
