"""Restore the transient visual probe and verify the original mask; never saves."""
import json
import sys
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(ROOT / "tools/world"), str(ROOT / "tools/ue-editor")]
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs

probe_path = SAVED / "HoeRailVisualProbe.json"
# The earlier probe failed before writing its report, but left this one known cut active.
# Fallback is limited to those exact coordinates and must restore, never cut.
if probe_path.is_file():
    report = json.loads(probe_path.read_text(encoding="utf-8"))
else:
    report = {"status": "transient_cut_requires_restore",
              "xy": [6364103.75, -3737739.166666666], "recovery": "known_failed_probe"}
if report.get("status") not in ("transient_cut_requires_restore", "captured_requires_restore"):
    raise RuntimeError("Unexpected visual probe state")
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
grid = cradle.grid(cs.Sketch(), production=True)
x, y = report["xy"]
stroke = u.HoeTrackStroke()
stroke.set_editor_property("points", [u.Vector2D(x, y)])
stroke.set_editor_property("half_width_cm", 2400.0)
stroke.set_editor_property("strength", 1.0)
restored = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, [stroke], True)
land = east.find_land()
mask = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, [u.Vector2D(x, y)]))
report.update({"status": "restored_no_save", "restored": restored, "final_mask": mask})
(SAVED / "HoeRailVisualProbe.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report))
