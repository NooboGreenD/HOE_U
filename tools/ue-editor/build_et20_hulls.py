"""Only the visible cladding changes. Keep the saved walking surfaces."""
import sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_et20_districts import materials,body,publish,s,report
from et20_interiors import district,roles,shell
materials()
for role in ['HL01','Tender',*roles]:
    m,c=body(role) if role=='HL01' else district(role)
    publish(shell(role)+'_Hull',m)
assert len(report)==20
(s/'hulls.json').write_text(json.dumps(report,indent=2))
