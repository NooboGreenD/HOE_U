"""Read the original W06 planning surface without changing the level."""
from pathlib import Path
import sys,array
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import *
import unreal as u
bm=u.load_asset(dest+'/BM_WestRanges')
assert bm
p=array.array('f')
for y in range(-2310,511,5):
    p.extend(bm.get_ground_z(-496877+x*100,995104+y*100) for x in range(-1750,1611,5))
(src/'pass.f32').write_bytes(p.tobytes())
print('VIOLET_PASS',len(p),min(p),max(p))
