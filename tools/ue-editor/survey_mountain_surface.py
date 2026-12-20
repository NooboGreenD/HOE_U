"""Read-only measurement of authored path versus saved Landscape and collision."""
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
if not world or u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Surface survey requires the editor world without PIE")
source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
land = east.find_land()
heights = east.Heights(land)
reports = []
for row in source["plans"]:
    if row["code"] not in ("EF_E01B", "EF_E02B", "EF_E03B"):
        continue
    p = east.restore(row)
    points = row["engineering"]["approach"]["points"]
    queries, refs = [], []
    for i, q in enumerate(points):
        a, b = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = max(0.001, math.hypot(dx, dy))
        nx, ny = -dy / length, dx / length
        for side in (-2.0, 0.0, 2.0):
            queries.append(p.to_ue(q[0] + side * nx, q[1] + side * ny))
            refs.append((i, side, q[2]))
    values = heights.sample(queries)
    by_point = {}
    for (i, side, z), (x, y), ground in zip(refs, queries, values):
        by_point.setdefault(i, {"point": i, "route_z": z, "samples": []})["samples"].append(
            {"side_m": side, "ground_z": ground, "cover_cm": ground - z})
    floors = []
    for i, q in enumerate(points):
        x, y = p.to_ue(*q[:2])
        hit = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, q[2] + 700.0),
                u.Vector(x, y, q[2] - 120.0), u.TraceTypeQuery.ECC_VISIBILITY,
                False, [], u.DrawDebugTrace.NONE, True)
        item = {"point": i, "route_z": q[2], "hit": bool(hit)}
        if hit:
            d = hit.to_dict()
            actor = d["hit_actor"]
            item.update(actor=actor.get_actor_label() if actor else None,
                        impact_z=d["impact_point"].z,
                        offset_cm=d["impact_point"].z - q[2])
        floors.append(item)
    reports.append({"code": row["code"], "points": list(by_point.values()), "floors": floors,
                    "max_center_cover_cm": max(v["samples"][1]["cover_cm"] for v in by_point.values()),
                    "max_edge_cover_cm": max(s["cover_cm"] for v in by_point.values() for s in v["samples"])})
result = {"status": "measured_read_only", "plans": reports}
(SAVED / "HoeMountainSurfaceSurvey.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"status": result["status"], "plans": [{k: r[k] for k in ("code", "max_center_cover_cm", "max_edge_cover_cm")} for r in reports]}, ensure_ascii=False))
