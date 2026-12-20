"""Capture the saved, doubled E03B exterior corridor from its cleared surface."""
import json
from pathlib import Path
import capture_mountain_spline_reviews as review

p = review.PLANS["EF_E03B"]
points = p["engineering"]["approach"]["points"]
name = "E03B_doubled_corridor"
result = review.capture(
    name,
    review.world(p, points[10], 185),
    review.world(p, points[18], 165),
)
out = review.ROOT / "HOE/Saved/HoeE03BCorridorCapture.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
raise SystemExit(0 if result["ok"] else 1)
