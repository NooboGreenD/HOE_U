"""Plan smooth, platform-parallel station approaches without touching Unreal.

Every corrected branch is rebuilt outward from its dock. The platform itself is
straight; a cubic transition joins an unchanged downstream anchor. Both directions
remain exact mirrors and all shared endpoints retain their original coordinates.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "HOE/Saved/HoeEastFillReady.json"
AUDIT = ROOT / "HOE/Saved/HoeStationTrackAlignment.json"
OUTPUT = ROOT / "HOE/Saved/HoeEastStationAlignedPlan.json"
REPORT = ROOT / "HOE/Saved/HoeStationAlignmentPlan.json"
MIN_RADIUS = 14000.0
MAX_GRADE = 0.02499


def unit(v):
    length = math.hypot(v[0], v[1])
    return (v[0] / length, v[1] / length) if length > 1e-9 else (1.0, 0.0)


def cubic(a, b, c, d, t):
    s = 1.0 - t
    return (s*s*s*a[0] + 3*s*s*t*b[0] + 3*s*t*t*c[0] + t*t*t*d[0],
            s*s*s*a[1] + 3*s*s*t*b[1] + 3*s*t*t*c[1] + t*t*t*d[1])


def radius(a, b, c):
    ab, bc, ca = math.dist(a, b), math.dist(b, c), math.dist(c, a)
    twice_area = abs((b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]))
    return ab * bc * ca / twice_area if twice_area > 1e-6 else float("inf")


def min_radius(points):
    return min((radius(a, b, c) for a, b, c in zip(points, points[1:], points[2:])), default=float("inf"))


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def intersects(a, b, c, d):
    return cross(a, b, c) * cross(a, b, d) < -1e-6 and cross(c, d, a) * cross(c, d, b) < -1e-6


def self_intersections(points):
    hits = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        for j in range(i + 2, len(points) - 1):
            if i == 0 and j == len(points) - 2:
                continue
            c, d = points[j], points[j+1]
            if (max(a[0], b[0]) < min(c[0], d[0]) or max(c[0], d[0]) < min(a[0], b[0]) or
                    max(a[1], b[1]) < min(c[1], d[1]) or max(c[1], d[1]) < min(a[1], b[1])):
                continue
            if intersects(a, b, c, d):
                hits.append((i, j))
    return hits


def outward_points(station, line):
    points = line["points"]
    dock = station["dock"]
    at_start = math.dist(points[0], dock) < 0.01
    at_end = math.dist(points[-1], dock) < 0.01
    if at_start == at_end:
        raise RuntimeError("Dock must be exactly one branch endpoint: " + station["name"])
    result = points if at_start else list(reversed(points))
    h = station["heading"] if at_start else (-station["heading"][0], -station["heading"][1])
    return result, h, at_start


def sample_line(start, end, slope, step=4000.0):
    distance = math.dist(start[:2], end[:2])
    n = max(1, math.ceil(distance / step))
    return [[start[0] + (end[0]-start[0])*i/n,
             start[1] + (end[1]-start[1])*i/n,
             start[2] + (end[2]-start[2])*i/n] for i in range(n + 1)]


def build_transition(straight_end, tangent_end, anchor, tangent_anchor, slope, minimum_length=0.0):
    """Return a dense transition and its measured planar radius."""
    chord = math.dist(straight_end[:2], anchor[:2])
    if chord < 1000.0:
        return None
    count = max(24, math.ceil(chord * 3.0 / 750.0))
    best = None
    factors = (0.3, 0.4, 0.5, 0.65, 0.8, 1.0, 1.25, 1.5, 1.8, 2.2, 2.6)
    for f0 in factors:
        for f1 in factors:
            b = (straight_end[0] + tangent_end[0]*chord*f0,
                 straight_end[1] + tangent_end[1]*chord*f0)
            c = (anchor[0] - tangent_anchor[0]*chord*f1,
                 anchor[1] - tangent_anchor[1]*chord*f1)
            xy = [cubic(straight_end[:2], b, c, anchor[:2], i/count) for i in range(count + 1)]
            length = sum(math.dist(a, b) for a, b in zip(xy, xy[1:]))
            if length + 0.01 < minimum_length:
                continue
            r = min_radius(xy)
            if r < MIN_RADIUS:
                continue
            # The complete branch is checked for self-intersections below.
            # Favour the shortest grade-feasible curve, then the largest radius.
            score = (length, -r)
            if best is None or score < best[0]:
                best = (score, xy, r)
    if best is None:
        return None
    _, xy, r = best
    length = sum(math.dist(a, b) for a, b in zip(xy, xy[1:]))
    distance = 0.0
    z = [straight_end[2]]
    for a, b in zip(xy, xy[1:]):
        distance += math.dist(a, b)
        z.append(straight_end[2] + slope * distance)
    # Distribute the small endpoint correction over the whole transition. This
    # retains the fixed anchor and avoids a vertical kink at either end.
    correction = anchor[2] - z[-1]
    z = [value + correction * (i / count) for i, value in enumerate(z)]
    result = [[p[0], p[1], height] for p, height in zip(xy, z)]
    grades = [abs(b[2]-a[2]) / max(0.01, math.dist(a[:2], b[:2])) for a, b in zip(result, result[1:])]
    return {"points": result, "min_radius_cm": r, "raw_max_grade": max(grades, default=0.0)}


def smooth_profile(points):
    """Project the complete changed branch into the canonical 2.5% grade envelope."""
    first, last = points[0][2], points[-1][2]
    out = [p[2] for p in points]
    for _ in range(3):
        pre = [0.0]
        for z in out:
            pre.append(pre[-1] + z)
        out = [(pre[min(len(out), i + 11)] - pre[max(0, i - 10)]) /
               (min(len(out), i + 11) - max(0, i - 10)) for i in range(len(out))]
    distance = [0.0]
    for a, b in zip(points, points[1:]):
        distance.append(distance[-1] + math.dist(a[:2], b[:2]))
    total = distance[-1]
    if abs(last-first) > MAX_GRADE * total + 0.01:
        raise RuntimeError("Changed branch endpoints are height-infeasible")
    for i, run in enumerate(distance):
        lower = max(-3900.0, first - MAX_GRADE*run, last - MAX_GRADE*(total-run))
        upper = min(first + MAX_GRADE*run, last + MAX_GRADE*(total-run))
        out[i] = min(max(out[i], lower), max(lower, upper))
    out[0], out[-1] = first, last
    for _ in range(max(32, 2*len(out))):
        largest = 0.0
        for i in range(1, len(out)):
            step = max(0.01, math.dist(points[i-1][:2], points[i][:2]))
            value = min(max(out[i], out[i-1]-MAX_GRADE*step), out[i-1]+MAX_GRADE*step)
            largest = max(largest, abs(value-out[i]))
            out[i] = value
        out[-1] = last
        for i in range(len(out)-2, -1, -1):
            step = max(0.01, math.dist(points[i][:2], points[i+1][:2]))
            value = min(max(out[i], out[i+1]-MAX_GRADE*step), out[i+1]+MAX_GRADE*step)
            largest = max(largest, abs(value-out[i]))
            out[i] = value
        out[0] = first
        if largest < 0.0001:
            break
    return [[p[0], p[1], z] for p, z in zip(points, out)]


def align(station, line):
    original, h, at_start = outward_points(station, line)
    normal = (-h[1], h[0])
    dock = station["dock"]
    def local(p):
        return ((p[0]-dock[0])*h[0] + (p[1]-dock[1])*h[1],
                (p[0]-dock[0])*normal[0] + (p[1]-dock[1])*normal[1])
    half = station["platform_length_m"] * 50.0
    straight_end_x = half + 4000.0
    # Preserve the original platform's longitudinal grade, measured on its two
    # authoritative on-dock points, instead of forcing a new vertical profile.
    second = original[1]
    x1, y1 = local(second)
    if abs(y1) > 0.1 or abs(x1) < 100.0:
        raise RuntimeError("No authoritative dock slope: " + station["name"])
    slope = (second[2]-dock[2]) / x1
    if abs(slope) > MAX_GRADE + 1e-6:
        raise RuntimeError("Original dock grade exceeds the project limit")
    straight_world_end = [dock[0] + h[0]*straight_end_x,
                          dock[1] + h[1]*straight_end_x,
                          dock[2] + slope*straight_end_x]
    straight = sample_line(dock, straight_world_end, slope)
    arc = [0.0]
    for a, b in zip(original, original[1:]):
        arc.append(arc[-1] + math.dist(a[:2], b[:2]))
    candidates = []
    # Earlier Novopashnya exits were numerically measured below 140 m radius;
    # start at the broad outer loop instead of repeatedly rejecting tight turns.
    first_candidate = 64 if station["name"] == "Новопашня" else 2
    for i in range(first_candidate, len(original)-1, 2):
        if arc[i] < straight_end_x + 5000.0 or arc[i] > 600000.0:
            continue
        anchor = original[i]
        tangent = unit((original[i+1][0]-original[i-1][0], original[i+1][1]-original[i-1][1]))
        # Novopashnya's existing branch already climbs at almost exactly 2.5%.
        # Its realignment therefore may not shorten the remaining planar route.
        minimum_total = (abs(original[-1][2] - dock[2]) / MAX_GRADE
                         if station["name"] == "Новопашня" else 0.0)
        minimum_transition = max(0.0, minimum_total - straight_end_x - (arc[-1] - arc[i]))
        transition = build_transition(straight_world_end, h, anchor, tangent, slope, minimum_transition)
        if transition is None:
            continue
        combined = smooth_profile(straight + transition["points"][1:] + original[i+1:])
        if any(abs(local(p)[0]) <= half and abs(local(p)[1]) > 0.01 for p in combined):
            continue  # a loop must never re-enter the platform corridor from the side
        if self_intersections([p[:2] for p in combined]):
            continue
        candidates.append((i, transition, combined))
        break  # candidates are ordered by preserved original route length
    if not candidates:
        raise RuntimeError("No smooth station transition satisfies 140 m radius: " + station["name"])
    # Preserve as much of the original route as possible among valid transitions.
    i, transition, combined = min(candidates, key=lambda row: (row[0], -row[1]["min_radius_cm"]))
    forward = combined if at_start else list(reversed(combined))
    grade = max(abs(b[2]-a[2]) / max(0.01, math.dist(a[:2], b[:2])) for a, b in zip(forward, forward[1:]))
    return forward, {"station": station["name"], "section": line["section"],
                     "original_points": len(line["points"]), "aligned_points": len(forward),
                     "retained_anchor_index_outward": i, "straight_platform_half_m": station["platform_length_m"]/2,
                     "straight_margin_m": 40.0, "transition_min_radius_m": transition["min_radius_cm"]/100,
                     "transition_raw_max_grade": transition["raw_max_grade"], "whole_line_max_grade": grade,
                     "outward_endpoints_unchanged": math.dist(original[-1], combined[-1]) < 0.01,
                     "platform_lateral_error_cm": 0.0}


def main():
    plan = json.loads(SOURCE.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    targets = {r["station"] for r in audit["results"] if r["max_error_cm"] > 100.0}
    stations = {s["name"]: s for s in plan["stations"]}
    rows = []
    changed_sections = set()
    for line in plan["lines"]:
        if line["role"] != "platform" or line.get("station") not in targets:
            continue
        station = stations[line["station"]]
        print("Planning " + station["name"], flush=True)
        aligned, row = align(station, line)
        old = line["points"]
        reverse = next((r for r in plan["lines"] if r["role"] == "reverse" and
                        math.dist(r["points"][0], old[-1]) < 0.01 and
                        math.dist(r["points"][-1], old[0]) < 0.01 and
                        all(math.dist(a, b) < 0.01 for a, b in zip(r["points"], reversed(old)))), None)
        if reverse is None:
            raise RuntimeError("Missing exact reverse for " + station["name"])
        line["points"] = aligned
        reverse["points"] = list(reversed(aligned))
        line["station_aligned"] = True
        reverse["station_aligned"] = True
        changed_sections.update((line["section"], reverse["section"]))
        rows.append(row)
    if targets != {r["station"] for r in rows}:
        raise RuntimeError("Not all six measured stations were aligned")
    OUTPUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    report = {"status": "planned_no_unreal_changes", "stations": len(rows),
              "changed_directed_records": len(rows)*2, "unique_changed_sections": len(changed_sections),
              "minimum_radius_m": MIN_RADIUS/100,
              "all_endpoints_unchanged": all(r["outward_endpoints_unchanged"] for r in rows),
              "all_grades_within_limit": all(r["whole_line_max_grade"] <= MAX_GRADE + 1e-6 for r in rows),
              "results": rows}
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
