"""Apply coarse-grid-safe, real visibility/collision holes to the saved mountain tunnels."""
import json
from pathlib import Path
import sys
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east
import build_mountain_spline as mountain
import build_cradle_sketch as cradle
import cradle_sketch as cs

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split(".")[0] != east.MAP or u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Open Province_West without PIE")
land = east.find_land()
source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
grid = cradle.grid(cs.Sketch(), production=True)
rows = [p for p in source["plans"] if p["code"] in mountain.CODES]
all_before, all_after = {}, {}
for row in rows:
    p = east.restore(row)
    route = p.engineering["approach"]
    points = [u.Vector2D(*p.to_ue(*s["a"][:2])) for s in route["segments"] if s["mode"] == "tunnel"]
    all_before[p.code] = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, points))
if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
    raise RuntimeError("Could not save hole-repair recovery point")
changed = {}
for row in rows:
    p = east.restore(row)
    route = p.engineering["approach"]
    result = mountain.cut_tunnels(p, route, grid)
    changed[p.code] = result
for row in rows:
    p = east.restore(row)
    route = p.engineering["approach"]
    points = [u.Vector2D(*p.to_ue(*s["a"][:2])) for s in route["segments"] if s["mode"] == "tunnel"]
    all_after[p.code] = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, points))
    if any(value != 255 for value in all_after[p.code]):
        raise RuntimeError("Tunnel centre still meets intact Landscape in " + p.code)
if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
    raise RuntimeError("Could not save repaired landscape holes")
report = {"status": "saved_all_tunnel_axes_cut", "radius_cm": grid.quad_cm * 0.95,
          "changes": changed, "before": all_before, "after": all_after}
(SAVED / "HoeMountainHoleRepair.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"status": report["status"], "radius_cm": report["radius_cm"], "changes": changed,
                 "cut_axes": {k: sum(v == 255 for v in values) for k, values in all_after.items()}}, ensure_ascii=False))
