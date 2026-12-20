"""Remove only owned retaining walls that physically cross a mountain approach spline."""
import json
import math
from pathlib import Path
import sys
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split(".")[0] != east.MAP:
    raise RuntimeError("Open Province_West")
if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Stop PIE before corridor repair")
source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
rows = {p["code"]: p for p in source["plans"]}
codes = ("EF_E01B", "EF_E02B", "EF_E03B")
labels = {code + "_Retaining_" for code in codes}
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
    if any(str(d.get_editor_property("label")).startswith(prefix) for prefix in labels)])
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
selected = []
for a in actors.get_all_level_actors():
    label = a.get_actor_label()
    code = label[:7]
    if code not in codes or not label.startswith(code + "_Retaining_"):
        continue
    if not a.actor_has_tag(east.TAG):
        raise RuntimeError("Unowned retaining wall " + label)
    p = east.restore(rows[code])
    loc = a.get_actor_location()
    blocked = False
    nearest = float("inf")
    for s in p.engineering["approach"]["segments"]:
        aa, bb = (p.to_ue(*s[k][:2]) for k in ("a", "b"))
        dx, dy = bb[0] - aa[0], bb[1] - aa[1]
        t = max(0.0, min(1.0, ((loc.x - aa[0]) * dx + (loc.y - aa[1]) * dy) / max(1.0, dx * dx + dy * dy)))
        distance = math.dist((loc.x, loc.y), (aa[0] + t * dx, aa[1] + t * dy))
        nearest = min(nearest, distance)
        blocked |= distance < 450.0
    if blocked:
        selected.append((a, label, a.get_path_name(), nearest))
if not selected:
    raise RuntimeError("No measured wall intersections found; no changes made")
if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
    raise RuntimeError("Could not save corridor recovery point")
removed = []
for a, label, path, nearest in selected:
    if a.actor_has_tag(east.TAG) and actors.destroy_actor(a):
        removed.append({"actor": label, "path": path, "route_distance_cm": nearest})
    else:
        raise RuntimeError("Could not remove owned wall " + label)
if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
    raise RuntimeError("Could not save repaired mountain corridors")
report = {"status": "saved_corridor_walls_removed", "count": len(removed), "removed": removed}
(SAVED / "HoeMountainCorridorRepair.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
