"""Independently validate the aligned rail plan; no Unreal calls or writes to the plan."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
old = json.loads((ROOT / "HOE/Saved/HoeEastFillReady.json").read_text(encoding="utf-8"))
new = json.loads((ROOT / "HOE/Saved/HoeEastStationAlignedPlan.json").read_text(encoding="utf-8"))
report = json.loads((ROOT / "HOE/Saved/HoeStationAlignmentPlan.json").read_text(encoding="utf-8"))
issues = []
if len(new["lines"]) != 122:
    issues.append("line count")
changed = [i for i, (a, b) in enumerate(zip(old["lines"], new["lines"])) if a["points"] != b["points"]]
if len(changed) != 12:
    issues.append("changed count %d" % len(changed))
for i, (a, b) in enumerate(zip(old["lines"], new["lines"])):
    for key in ("title", "section", "next_section", "role"):
        if a[key] != b[key]:
            issues.append("metadata %d %s" % (i, key))
    if math.dist(a["points"][0], b["points"][0]) > 0.01 or math.dist(a["points"][-1], b["points"][-1]) > 0.01:
        issues.append("shared endpoint %d" % i)
for i in changed:
    line = new["lines"][i]
    other = next((r for r in new["lines"] if r["role"] == ("reverse" if line["role"] == "platform" else "platform") and
                  r["section"] != line["section"] and math.dist(r["points"][0], line["points"][-1]) < 0.01 and
                  math.dist(r["points"][-1], line["points"][0]) < 0.01), None)
    if other is None or len(other["points"]) != len(line["points"]) or any(math.dist(a, b) > 0.01 for a, b in zip(other["points"], reversed(line["points"]))):
        issues.append("reverse %d" % i)
max_grade = 0.0
for line in new["lines"]:
    for a, b in zip(line["points"], line["points"][1:]):
        max_grade = max(max_grade, abs(b[2]-a[2]) / max(0.01, math.dist(a[:2], b[:2])))
if max_grade > 0.0250001:
    issues.append("grade %.8f" % max_grade)
stations = {s["name"]: s for s in new["stations"]}
for row in report["results"]:
    station = stations[row["station"]]
    line = next(l for l in new["lines"] if l["role"] == "platform" and l["section"] == station["section"])
    h = station["heading"]
    normal = (-h[1], h[0])
    dock = station["dock"]
    half = station["platform_length_m"] * 50.0
    lateral = []
    for p in line["points"]:
        x = (p[0]-dock[0])*h[0] + (p[1]-dock[1])*h[1]
        y = (p[0]-dock[0])*normal[0] + (p[1]-dock[1])*normal[1]
        if abs(x) <= half:
            lateral.append(abs(y))
    if not lateral or max(lateral) > 0.01:
        issues.append("platform lateral " + station["name"])
summary = {"status": "passed" if not issues else "failed", "line_records": len(new["lines"]),
           "changed_directed_records": len(changed), "unchanged_directed_records": 122-len(changed),
           "stations": len(report["results"]), "max_grade": max_grade, "issues": issues}
(ROOT / "HOE/Saved/HoeStationAlignmentValidation.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
if issues:
    raise SystemExit(1)
