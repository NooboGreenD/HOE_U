"""Build only the new port mesh. The old ground is retained as a fallback."""
import sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import build_east_surface as t
row=json.loads((t.SOURCE/'harbour.json').read_text())
row.update(code='harbour',x=4200000,y=-1604000)
t.bake(row,u.load_asset(t.DEST+'/M_EastTerrain'))
for k in ['PCGSelectPointsSettings','PCGCreatePointsSettings','PCGTransformPointsSettings']:
    typ=getattr(u,k,None)
    print('NODEINFO',k,typ,[p for p in dir(typ) if not p.startswith('_') and p not in dir(u.PCGSettings)])
p=u.PCGPoint()
p.transform=u.Transform(u.Vector(123,456,789))
p.density=1.
p.seed=747
print('PCGTEST',p.export_text())
