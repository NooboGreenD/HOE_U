#!/usr/bin/env python3
"""Legacy East helpers. The old production writer has been retired."""
import json
import math
import sys
from pathlib import Path

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_cradle_sketch as cradle  # noqa: E402
import build_east_settlements as east  # noqa: E402
import build_west_nature as nature  # noqa: E402
import cradle_sketch as cs  # noqa: E402

CODES = ("EF_E01A", "EF_E01B", "EF_E02A", "EF_E02B", "EF_E03A", "EF_E03B")


def carve(points, z, half, slope):
    line = u.HoeCarveLine()
    nature.put(line, points=[u.Vector(x, y, h) for (x, y), h in zip(points, z)] if isinstance(z, list)
               else [u.Vector(x, y, z) for x, y in points], half_width_cm=half, slope_cm=slope)
    return line


def line_middle(points):
    if len(points) == 1:
        return points[0]
    return tuple((a + b) * 0.5 for a, b in zip(points[0], points[-1]))


def broad_slope(sampler, line, target, half, original):
    """Use the measured local relief, capped to avoid continent-scale regrading."""
    cx, cy = line_middle(line)
    radius = half + max(original, 5000.0)
    ring = [(cx + radius * math.cos(k * math.tau / 12), cy + radius * math.sin(k * math.tau / 12)) for k in range(12)]
    heights = sampler.sample(ring)
    delta = max(abs(h - target) for h in heights)
    return min(45000.0, max(original, 9000.0, delta * 2.2)), delta


def main():
    raise RuntimeError("Legacy East generation retired. Do not reapply soften_east_settlement_terrain to Province_West.")


if __name__ == "__main__":
    main()
