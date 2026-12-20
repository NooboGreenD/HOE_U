#!/usr/bin/env python3
"""Read-only heightfield and transform inspection around the E01B shed."""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_cradle_sketch as cradle
import cradle_sketch as cs
import build_east_settlements as east

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
land = east.find_land()
sketch = cs.Sketch()
grid = cradle.grid(sketch, production=True)
source = json.loads((ROOT / "HOE/Saved/HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
row = next(r for r in source["plans"] if r["code"] == "EF_E01B")
p = east.restore(row)
x, y = p.to_ue(-3, 32)
points = [(x + dx * 100, y + dy * 100) for dy in range(-10, 11) for dx in range(-10, 11)]
heights = east.Heights(land).sample(points)
origin = land.get_actor_location()
scale = land.get_actor_scale3d()
result = {
    "shed_xy": [x, y], "land_location": [origin.x, origin.y, origin.z],
    "land_scale": [scale.x, scale.y, scale.z], "grid": str(grid),
    "samples": [{"dx": i % 21 - 10, "dy": i // 21 - 10, "z": z} for i, z in enumerate(heights)],
}
(ROOT / "HOE/Saved/HoeMountainLandscapeProbe.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_MOUNTAIN_LANDSCAPE_PROBE " + json.dumps({k: result[k] for k in ("land_location", "land_scale")}, ensure_ascii=False))
