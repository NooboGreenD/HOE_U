"""Read-only check that every proxy needed by retained tunnels can be loaded."""
import json
import math
import sys
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(ROOT / "tools/ue-editor"), str(ROOT / "tools/world")]
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs

plan = json.loads((SAVED / "HoeStationTunnelRepair.json").read_text(encoding="utf-8"))
if plan.get("status") != "preflight_passed_no_changes":
    raise RuntimeError("Run the station repair preflight first")
grid = cradle.grid(cs.Sketch(), production=True)
component_cm = grid.quad_cm * 126
needed = set()
for group in plan["groups"]:
    for run in group["retained_runs"]:
        for a, b in zip(run, run[1:]):
            mid = [(a[i] + b[i]) * 0.5 for i in range(3)]
            for p in (a, mid, b):
                needed.add("LandscapeStreamingProxy_%d_%d_0" % (
                    math.floor((p[0] - grid.origin.x) / component_cm),
                    math.floor((p[1] - grid.origin.y) / component_cm)))
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
selected = [d for d in descs if str(d.get_editor_property("label")) in needed]
loaded_before = [a.get_actor_label() for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
                 if a.get_actor_label() in needed]
result = u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in selected])
land = east.find_land()
family = list(u.HoeWorldBuilderLibrary.landscape_family(land))
by_label = {a.get_actor_label(): a for a in family}
rows = []
for label in sorted(needed):
    actor = by_label.get(label)
    hole = actor.get_editor_property("landscape_hole_material") if actor else None
    rows.append({"label": label, "loaded": actor is not None,
                 "hole_material": hole.get_path_name() if hole else None})
report = {"status": "read_only", "load_result": str(result), "descriptors_found": len(selected),
          "needed": len(needed), "loaded_before": loaded_before, "family_count": len(family), "components": rows}
(SAVED / "HoeStationLandscapeLoading.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_STATION_LOADING " + json.dumps({"load_result": str(result), "descriptors": len(selected),
      "needed": len(needed), "loaded": sum(r["loaded"] for r in rows), "family": len(family)}, ensure_ascii=False))
print(json.dumps(report, ensure_ascii=False))
