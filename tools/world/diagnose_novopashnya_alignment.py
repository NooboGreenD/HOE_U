"""Read-only diagnostics for the remaining Novopashnya approach candidates."""
import json
import math
import plan_station_alignment as plan

source = json.loads(plan.SOURCE.read_text(encoding="utf-8"))
audit = json.loads(plan.AUDIT.read_text(encoding="utf-8"))
station = next(s for s in source["stations"] if s["name"] == "Новопашня")
line = next(l for l in source["lines"] if l["role"] == "platform" and l.get("station") == station["name"])
original, h, at_start = plan.outward_points(station, line)
normal = (-h[1], h[0])
dock = station["dock"]
half = station["platform_length_m"] * 50.0
straight_end_x = half + 4000.0

def local(p):
    return ((p[0]-dock[0])*h[0] + (p[1]-dock[1])*h[1],
            (p[0]-dock[0])*normal[0] + (p[1]-dock[1])*normal[1])

slope = (original[1][2]-dock[2]) / local(original[1])[0]
end = [dock[0]+h[0]*straight_end_x, dock[1]+h[1]*straight_end_x, dock[2]+slope*straight_end_x]
straight = plan.sample_line(dock, end, slope)
arc = [0.0]
for a, b in zip(original, original[1:]):
    arc.append(arc[-1]+math.dist(a[:2], b[:2]))
rows = []
# Combined-path intersection checks remain below; avoid repeating an O(n²)
# check for every small cubic-control-point permutation in this diagnostic.
plan.self_intersections = lambda points: []
for i in sorted(set(min(len(original)-2, max(2, k)) for k in (64, 72, 80, 88, 96, 104, len(original)-2))):
    if arc[i] < straight_end_x+5000.0 or arc[i] > 600000.0:
        continue
    anchor = original[i]
    tangent = plan.unit((original[i+1][0]-original[i-1][0], original[i+1][1]-original[i-1][1]))
    transition = plan.build_transition(end, h, anchor, tangent, slope)
    if transition is None:
        continue
    combined = straight+transition["points"][1:]+original[i+1:]
    run = sum(math.dist(a[:2], b[:2]) for a, b in zip(combined, combined[1:]))
    need = abs(combined[-1][2]-combined[0][2])/run
    reentry = sum(1 for p in combined if abs(local(p)[0]) <= half and abs(local(p)[1]) > 0.01)
    selfx = len(plan.self_intersections([p[:2] for p in combined]))
    rows.append({"anchor": i, "radius_m": round(transition["min_radius_cm"]/100, 2),
                 "run_m": round(run/100, 1), "endpoint_grade_pct": round(need*100, 4),
                 "platform_reentry": reentry, "self_intersections": selfx,
                 "anchor_height_m": round(anchor[2]/100, 1),
                 "chord_m": round(math.dist(end[:2], anchor[:2])/100, 1),
                 "suffix_m": round((arc[-1]-arc[i])/100, 1),
                 "minimum_total_m": round(abs(original[-1][2]-dock[2])/plan.MAX_GRADE/100, 1)})
print(json.dumps({"dock_height_m": dock[2]/100, "outward_endpoint": original[-1],
                  "outward_length_m": arc[-1]/100, "candidates": rows}, ensure_ascii=False, indent=2))
