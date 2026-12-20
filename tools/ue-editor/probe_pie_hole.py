"""Read-only line traces against the active hole in the running PIE world."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[2]
probe = json.loads((root / "HOE/Saved/HoeRailVisualProbe.json").read_text(encoding="utf-8"))
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
if world is None:
    raise RuntimeError("Start PIE before this read-only probe")
x, y = probe["xy"]
z = probe["z"]
rows = []
for dx, dy in ((0, 0), (-400, 0), (400, 0), (0, -400), (0, 400), (-400, -400), (400, -400), (-400, 400), (400, 400)):
    result = u.SystemLibrary.line_trace_single(world, u.Vector(x + dx, y + dy, z + 200),
        u.Vector(x + dx, y + dy, z - 200), u.TraceTypeQuery.ECC_VISIBILITY,
        False, [], u.DrawDebugTrace.NONE, True)
    hit = result[1] if isinstance(result, tuple) else result
    rows.append({"xy": [x + dx, y + dy], "hit": bool(hit), "trace": repr(hit.to_tuple()) if hit else None})
report = {"status": "pie_trace_read_only", "changed_mask_cells": probe.get("changed"), "rows": rows}
(root / "HOE/Saved/HoeRailPIETrace.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
