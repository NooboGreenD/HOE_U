"""Transient hole visual probe. Requires probe_rail_visual_end.py afterwards; never saves."""
import json
import math
import sys
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(ROOT / "tools/world"), str(ROOT / "tools/ue-editor")]
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
land = east.find_land()
grid = cradle.grid(cs.Sketch(), production=True)
x = 6240652.4
y = -3657137.4
stroke = u.HoeTrackStroke()
stroke.set_editor_property("points", [u.Vector2D(x, y)])
stroke.set_editor_property("half_width_cm", 2400.0)
stroke.set_editor_property("strength", 1.0)
z = u.HoeWorldBuilderLibrary.sample_saved_landscape(land, [u.Vector2D(x, y)])[0]
report = {"status": "transient_cut_requires_restore", "xy": [x, y], "z": z,
          "mask_before": list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, [u.Vector2D(x, y)])),
          "camera": {"location": [x - 3500, y - 3500, z + 5000], "rotation": [-48.0, 45.0, 0.0]}}
# Persist the recovery coordinates before the write: no optional diagnostics may leave
# an undocumented hole in the editor if an API changes.
(SAVED / "HoeRailVisualProbe.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
report["changed"] = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, [stroke], False)
report["mask"] = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, [u.Vector2D(x, y)]))
result = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, z + 200), u.Vector(x, y, z - 200),
    u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, True)
hit = result[1] if isinstance(result, tuple) else result
report["floor_actor"] = next((a.get_actor_label() for a in hit.to_tuple() if isinstance(a, u.Actor)), None) if hit else None
report["floor_hit"] = bool(hit)
(SAVED / "HoeRailVisualProbe.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report))
