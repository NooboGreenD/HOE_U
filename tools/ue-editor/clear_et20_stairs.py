"""Move audience seating off the open stair, on both visible and walking geometry."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from build_et20_districts import materials,publish,s,report
from et20_interiors import district
materials()
for role in ('Auction','Exchange','Commons'):
    m,c=district(role)
    publish('D_'+role+'R_Hull',m)
    publish('D_'+role+'R_Walk',c,True)
(s/'seating.json').write_text(json.dumps(report,indent=2))
