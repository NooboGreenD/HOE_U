#!/usr/bin/env python3
"""Find nearby above-water review points from the saved Cradle biome heights."""
import json
import math
import sys
from pathlib import Path
import unreal as u

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "world")]
import cradle_sketch as cs
import west_terrain as wt

code = sys.argv[1] if len(sys.argv) > 1 else "E04"
x0 = float(sys.argv[2]) if len(sys.argv) > 2 else 7920479.1479
y0 = float(sys.argv[3]) if len(sys.argv) > 3 else -3204357.3816
biome = u.load_object(None, "/Game/HOE/World/Cradle/BM_Cradle_Nature.BM_Cradle_Nature")
sketch = cs.Sketch()
rows = []
for radius in (0, 10000, 20000, 40000, 80000):
    for angle in range(0, 360, 45):
        x = x0 + radius * math.cos(math.radians(angle))
        y = y0 + radius * math.sin(math.radians(angle))
        z = biome.get_ground_z(x, y)
        if sketch.province_at(*sketch.to_canvas(x, y)) == code and z > wt.SEA + 100:
            rows.append({"xy_cm": [x, y], "ground_cm": z, "distance_cm": radius, "angle": angle})
rows.sort(key=lambda row: (row["distance_cm"], abs(row["ground_cm"] - wt.SEA - 500)))
report = {"status": "passed" if rows else "no_dry_point", "code": code, "sea_cm": wt.SEA, "candidates": rows}
path = Path(u.Paths.project_saved_dir()) / ("HoeCradleReviewCandidates_%s.json" % code)
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"code": code, "best": rows[:8]}, ensure_ascii=False, indent=2))
