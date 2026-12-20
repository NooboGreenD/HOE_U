"""Plan physical C1 turnback loops at the eleven eastern terminal nodes.

No Unreal calls and no changes to the authoritative aligned plan. Ground sampling,
bridge/tunnel selection and profile smoothing belong to the later editor pass.
"""
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "HOE/Saved/HoeEastStationAlignedPlan.json"
OUTPUT = ROOT / "HOE/Saved/HoeEastTurnaroundPlan.json"
REPORT = ROOT / "HOE/Saved/HoeEastTurnaroundValidation.json"
RADIUS = 100000.0  # measured minimum of the two cubic halves is about 149 m
MIN_RADIUS = 14000.0


def unit(a, b):
    length = math.dist(a[:2], b[:2])
    return ((b[0]-a[0])/length, (b[1]-a[1])/length)


def cubic(a, b, c, d, t):
    s = 1.0-t
    return [s*s*s*a[k]+3*s*s*t*b[k]+3*s*t*t*c[k]+t*t*t*d[k] for k in (0, 1)]


def radius(a, b, c):
    ab, bc, ca = math.dist(a, b), math.dist(b, c), math.dist(c, a)
    area2 = abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    return ab*bc*ca/area2 if area2 > 1e-6 else float("inf")


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def intersects(a, b, c, d):
    return cross(a, b, c)*cross(a, b, d) < -1e-5 and cross(c, d, a)*cross(c, d, b) < -1e-5


def loop(node, incoming, outgoing, side, lead_factor):
    d = incoming
    r = (-d[1]*side, d[0]*side)
    p0 = node[:2]
    p1 = [p0[k]+RADIUS*r[k] for k in (0, 1)]
    controls = [(p0, [p0[k]+lead_factor*RADIUS*d[k] for k in (0, 1)],
                 [p0[k]+RADIUS*(d[k]+r[k]) for k in (0, 1)], p1),
                (p1, [p1[k]-RADIUS*d[k] for k in (0, 1)],
                 [p0[k]-lead_factor*RADIUS*outgoing[k] for k in (0, 1)], p0)]
    points = []
    for a, b, c, end in controls:
        for i in range(96):
            points.append(cubic(a, b, c, end, i/96))
    points.append(p0)
    return [[p[0], p[1], node[2]] for p in points]


def crossing_count(points, lines, terminal):
    hits = 0
    segments = list(zip(points, points[1:]))
    for line in lines:
        for a, b in zip(line["points"], line["points"][1:]):
            if math.dist(a, terminal) < 0.01 or math.dist(b, terminal) < 0.01:
                continue
            if max(p[0] for p in points)+1 < min(a[0], b[0]) or min(p[0] for p in points)-1 > max(a[0], b[0]):
                continue
            if max(p[1] for p in points)+1 < min(a[1], b[1]) or min(p[1] for p in points)-1 > max(a[1], b[1]):
                continue
            hits += sum(intersects(c, d, a, b) for c, d in segments)
    return hits


def main():
    plan = json.loads(SOURCE.read_text(encoding="utf-8"))
    lines = plan["lines"]
    by_section = defaultdict(list)
    for line in lines:
        by_section[line["section"]].append(line)
    terminals = []
    for section, incoming in sorted(by_section.items()):
        outgoing = [line for line in lines if line["next_section"] == section]
        if len(incoming) != 1 or len(outgoing) != 1 or section < 300:
            continue
        departure = incoming[0]
        arrival = outgoing[0]
        if {departure["role"], arrival["role"]} - {"main", "platform", "reverse"}:
            continue
        if "reverse" not in (departure["role"], arrival["role"]):
            continue
        if arrival.get("source_line") != departure.get("source_line"):
            continue
        terminal = departure["points"][0]
        if math.dist(terminal, arrival["points"][-1]) > 0.01:
            raise RuntimeError("Terminal endpoint mismatch at %d" % section)
        h_in = unit(arrival["points"][-2], arrival["points"][-1])
        h_out = unit(departure["points"][0], departure["points"][1])
        if sum(a*b for a, b in zip(h_in, h_out)) > -0.999:
            raise RuntimeError("Terminal is not an exact reversal at %d" % section)
        candidates = []
        for side in (1, -1):
            for lead_factor in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0):
                points = loop(terminal, h_in, h_out, side, lead_factor)
                measured = min(radius(a[:2], b[:2], c[:2]) for a, b, c in zip(points, points[1:], points[2:]))
                crossings = crossing_count(points, lines, terminal)
                length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
                candidates.append({"side": side, "lead_factor": lead_factor, "points": points,
                                   "radius": measured, "crossings": crossings, "length": length})
        candidates.sort(key=lambda row: (row["crossings"], row["radius"] < MIN_RADIUS, row["length"]))
        selected = candidates[0]
        if selected["crossings"] or selected["radius"] < MIN_RADIUS:
            raise RuntimeError("No clear 140 m turnback loop at %d: %s" % (
                section, repr([(c["side"], c["lead_factor"], c["radius"]/100, c["crossings"]) for c in candidates[:4]])))
        terminals.append({"section": section, "arrival": arrival, "departure": departure, **selected})
    if len(terminals) != 11:
        raise RuntimeError("Expected eleven eastern terminal nodes, got %d: %s" % (
            len(terminals), [row["section"] for row in terminals]))
    result = dict(plan)
    result["lines"] = [dict(line) for line in lines]
    next_section = max(line["section"] for line in lines) + 1
    rows = []
    for item in terminals:
        section = next_section
        next_section += 1
        arrival = next(line for line in result["lines"] if line["section"] == item["arrival"]["section"]
                       and line["role"] == item["arrival"]["role"] and line["points"] == item["arrival"]["points"])
        arrival["next_section"] = section
        record = {"section": section, "next_section": item["section"],
                  "title": "Разворотная петля: " + item["arrival"]["title"],
                  "source_line": item["arrival"].get("source_line"), "role": "turnaround",
                  "points": item["points"], "turnaround_for_section": item["section"],
                  "profile_status": "ground_sampling_required"}
        result["lines"].append(record)
        rows.append({"terminal_section": item["section"], "loop_section": section,
                     "title": record["title"], "side": item["side"],
                     "min_radius_m": item["radius"]/100, "crossings": item["crossings"],
                     "loop_length_m": sum(math.dist(a, b) for a, b in zip(item["points"], item["points"][1:]))/100})
    result["status"] = "turnarounds_planned_requires_ground_sampling"
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    report = {"status": "planned_no_unreal_changes", "existing_directed_records": len(lines),
              "new_loop_records": len(rows), "resulting_east_records": len(result["lines"]),
              "resulting_network_records": len(result["lines"])+66,
              "terminal_sections": [row["terminal_section"] for row in rows], "results": rows}
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
