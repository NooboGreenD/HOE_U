"""Capture one restored mountain district without modifying the scene."""
from pathlib import Path
import capture_mountain_spline_reviews as review
ROOT = Path(__file__).resolve().parents[2]
p = review.PLANS['EF_E01B']
points = p['engineering']['approach']['points']
cam = review.world(p, (-78, 214, points[0][2]), 16000)
target = review.world(p, (-12, 70, points[len(points)//2][2]))
result = review.capture('Recovery_E01B', cam, target)
(ROOT / 'HOE/Saved/HoeRecoveryCapture.json').write_text(__import__('json').dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
raise SystemExit(0 if result['ok'] else 1)
