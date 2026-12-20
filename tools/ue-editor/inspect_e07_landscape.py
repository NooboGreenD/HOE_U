import json, math
from pathlib import Path
import unreal as u
ROOT=Path(__file__).resolve().parents[2]
plan=json.loads((ROOT/'HOE/Saved/HoeEastSettlementPlan.json').read_text(encoding='utf-8'))
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
current=actors.get_all_level_actors()
land=next(a for a in current if a.get_actor_label()=='Landscape_Cradle_Unified')
rows=[]
for code in ('EF_E07A','EF_E07B'):
 p=next(p for p in plan['plans'] if p['code']==code)
 c,s=math.cos(p['angle']),math.sin(p['angle'])
 def xy(u0,v0):
  v0*=p['flip']
  return p['origin'][0]+100*(u0*c-v0*s),p['origin'][1]+100*(u0*s+v0*c)
 coords=[(u0,v0) for u0 in (-72,-35,0,28) for v0 in (-20,-5.45,0,24,48,62,94)]
 pts=[u.Vector2D(*xy(*q)) for q in coords]
 zs=u.HoeWorldBuilderLibrary.sample_saved_landscape(land,pts)
 rows.append({'code':code,'samples':[{'uv':list(q),'z':float(z)} for q,z in zip(coords,zs)]})
(ROOT/'HOE/Saved/HoeEastTerrainDiagnostic_E07.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(rows,ensure_ascii=False))
