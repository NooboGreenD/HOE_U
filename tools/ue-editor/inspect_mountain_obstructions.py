"""Read-only measurements of retained terrace walls crossing the new mountain routes."""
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
import build_cradle_sketch as cradle
import cradle_sketch as cs

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split(".")[0] != east.MAP or u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Open Province_West without PIE")
source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
rows = {p["code"]: p for p in source["plans"]}
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
result = {"routes": [], "nearby_walls": [], "landscape": {}}
for code in ("EF_E01B", "EF_E02B", "EF_E03B"):
    p = east.restore(rows[code])
    route = p.engineering["approach"]
    points = [p.to_ue(*q[:2]) for q in route["points"]]
    for a in actors:
        label = a.get_actor_label()
        if not label.startswith(code + "_Retaining_"):
            continue
        loc = a.get_actor_location()
        bounds = a.get_actor_bounds(False, False)
        origin, extent = bounds if isinstance(bounds, tuple) else (bounds[0], bounds[1])
        nearest = min(math.dist((loc.x, loc.y), q) for q in points)
        distance = min(math.dist((loc.x, loc.y), q) for q in points)
        for a0, b0 in zip(points, points[1:]):
            dx, dy = b0[0] - a0[0], b0[1] - a0[1]
            t = max(0.0, min(1.0, ((loc.x - a0[0]) * dx + (loc.y - a0[1]) * dy) / max(1.0, dx * dx + dy * dy)))
            distance = min(distance, math.dist((loc.x, loc.y), (a0[0] + t * dx, a0[1] + t * dy)))
        if distance < 1000.0:
            result["nearby_walls"].append({"actor": label, "distance_cm": distance, "location": [loc.x, loc.y, loc.z],
                "extent": [extent.x, extent.y, extent.z], "rotation": str(a.get_actor_rotation()),
                "owned": a.actor_has_tag(east.TAG), "path": a.get_path_name()})
    result["routes"].append({"code": code, "tunnels": sum(s["mode"] == "tunnel" for s in route["segments"]),
                            "points": len(points), "landings": route["landings"], "chambers": route["chambers"]})
land = east.find_land()
grid = cradle.grid(cs.Sketch(), production=True)
result["landscape"] = {"location": str(land.get_actor_location()), "scale": str(land.get_actor_scale3d()),
                      "grid_quad_cm": grid.quad_cm, "grid_origin": str(grid.origin)}
(SAVED / "HoeMountainObstructions.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
