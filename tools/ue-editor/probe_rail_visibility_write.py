"""Transient one-point mask test. Restores the original value; never saves."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Stop PIE before mask probe")
land = east.find_land()
grid = cradle.grid(cs.Sketch(), production=True)
x, y = 6363740.736026746, -3738503.8421867127
stroke = u.HoeTrackStroke()
stroke.set_editor_property("points", [u.Vector2D(x, y)])
stroke.set_editor_property("half_width_cm", 650.0)
stroke.set_editor_property("strength", 1.0)
points = [u.Vector2D(x + dx, y + dy) for dx, dy in ((0, 0), (-50, 0), (50, 0), (0, -50), (0, 50))]

def masks():
    return list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, points))

def floor():
    z = u.HoeWorldBuilderLibrary.sample_saved_landscape(land, [points[0]])[0]
    result = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, z + 200), u.Vector(x, y, z - 200),
        u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, True)
    hit = result[1] if isinstance(result, tuple) else result
    if hit is None:
        return None
    return next((a.get_actor_label() for a in hit.to_tuple() if isinstance(a, u.Actor)), None)

before = masks()
before_floor = floor()
changed = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, [stroke], False)
after = masks()
after_floor = floor()
restored = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, [stroke], True)
final = masks()
final_floor = floor()
report = {"before": before, "before_floor": before_floor, "changed": changed, "after": after,
          "after_floor": after_floor, "restored": restored, "final": final, "final_floor": final_floor,
          "saved": False}
(SAVED / "HoeRailVisibilityWriteProbe.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report))
