"""Capture each rebuilt mountain halt, its approach and its inhabited terrace."""
import json
from pathlib import Path
import capture_mountain_spline_reviews as review

ROOT = Path(__file__).resolve().parents[2]
report = {}
for code in ('EF_E01B', 'EF_E02B', 'EF_E03B'):
    p = review.PLANS[code]
    route = p['engineering']['approach']
    level = float(p['engineering']['village_level_cm'])
    jobs = [
        ('overview', (-15, 135, level), 10000, (30, 35, level), 0),
        ('village', (30, 68, level), 350, (60, 40, level), 120),
        ('approach', tuple(route['top']), 165, tuple(route['points'][len(route['points'])//2]), 165),
    ]
    for suffix, cam, eye, target, target_eye in jobs:
        name = code + '_terrace_' + suffix
        report[name] = review.capture(name, review.world(p, cam, eye), review.world(p, target, target_eye))
out = ROOT / 'HOE/Saved/HoeMountainVillageVisualCapture.json'
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
raise SystemExit(0 if all(r['ok'] for r in report.values()) else 1)
