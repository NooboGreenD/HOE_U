"""Read-only visibility/height probe around reported railway tunnel mask failures."""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east

POINTS = [(6283068.220645411, -3687631.3450240456),
          (6363740.736026746, -3738503.8421867127),
          (6472036.3322371375, -3778790.5970357675),
          (6479981.588379718, -3780147.820676055),
          (6528592.931254255, -3786402.1581567843),
          (6544771.397519005, -3788042.8516658484),
          (6560724.241973698, -3789614.5773814204),
          (7075415.716666754, -4008822.55000005)]

actors = u.get_editor_subsystem(u.EditorActorSubsystem)
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
                                             if str(d.get_editor_property("label")).startswith("EastFill_Tunnel_")])
tubes = [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith("EastFill_Tunnel_")]
land = east.find_land()
queries = []
for x, y in POINTS:
    for dx, dy in ((0, 0), (-50, 0), (50, 0), (0, -50), (0, 50), (-100, 0), (100, 0)):
        queries.append(u.Vector2D(x + dx, y + dy))
visibility = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, queries))
heights = list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land, queries))
rows = []
for i, point in enumerate(POINTS):
    nearest = sorted(tubes, key=lambda a: math.hypot(a.get_actor_location().x - point[0],
                                                     a.get_actor_location().y - point[1]))[:3]
    rows.append({"point": list(point), "neighbors": [{"offset": offset, "mask": mask, "height": z}
                 for offset, mask, z in zip(((0, 0), (-50, 0), (50, 0), (0, -50), (0, 50), (-100, 0), (100, 0)),
                                            visibility[i * 7:(i + 1) * 7], heights[i * 7:(i + 1) * 7])],
                 "nearest_tubes": [{"label": a.get_actor_label(), "location": [a.get_actor_location().x,
                                    a.get_actor_location().y, a.get_actor_location().z]} for a in nearest]})
report = {"status": "read_only", "landscape": land.get_path_name(), "rows": rows}
(SAVED / "HoeRailVisibilityProbe.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps([{"point": r["point"], "masks": [n["mask"] for n in r["neighbors"]],
                   "nearest": r["nearest_tubes"][0]} for r in rows], ensure_ascii=False))
