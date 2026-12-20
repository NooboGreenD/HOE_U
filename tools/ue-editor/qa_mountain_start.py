#!/usr/bin/env python3
"""Prepare a rendered PIE spawn transform for a saved mountain walking route."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
code = sys.argv[1]
row = next(r for r in json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))["plans"] if r["code"] == code)
reverse = len(sys.argv) > 2 and sys.argv[2].lower() == "reverse"
points = row["engineering"]["approach"]["points"]
a, b = (points[-1], points[-2]) if reverse else (points[0], points[1])
c, s = math.cos(row["angle"]), math.sin(row["angle"])

def world(q):
    u, v = q[:2]
    v *= row["flip"]
    return (row["origin"][0] + 100 * (u * c - v * s), row["origin"][1] + 100 * (u * s + v * c), q[2])

pa, pb = world(a), world(b)
args = {"options": {"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 15,
                    "startTransform": {"location": {"x": pa[0], "y": pa[1], "z": pa[2] + 180.0},
                                       "rotation": {"pitch": 0.0, "roll": 0.0,
                                                    "yaw": math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))},
                                       "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}}}
path = SAVED / ("HoeMountainPIE_" + code + ("_reverse" if reverse else "") + ".json")
path.write_text(json.dumps(args, indent=2), encoding="utf-8")
print(path)
