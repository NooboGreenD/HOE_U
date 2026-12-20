import json
from pathlib import Path
import unreal as u

actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
rows = []
for actor in actors:
    label = actor.get_actor_label()
    cls = actor.get_class().get_path_name()
    if "HoeBPT" in label or "BP_" in cls or actor.actor_has_tag("HoeSettlementGenerated"):
        rows.append({"label": label, "class": cls, "path": actor.get_path_name(), "location": str(actor.get_actor_location())})
result = {"actor_count": len(actors), "matches": rows}
path = Path(__file__).resolve().parents[2] / "HOE/Saved/HoeBlueprintReloadInspection.json"
path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
