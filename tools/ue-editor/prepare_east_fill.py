"""Sample the saved production Landscape and prepare the eastern rail elevations.

No actors, Landscape layers or packages are modified by this script.
"""
import json
import math
import os
from collections import defaultdict

import unreal

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAVED = os.path.join(ROOT, "HOE", "Saved")
SOURCE = os.path.join(SAVED, "HoeEastFillPlan.json")
OUTPUT = os.path.join(SAVED, "HoeEastFillReady.json")
GRADE = 0.02499  # small numerical margin below the canonical 2.5 percent limit
SEA = -4500.0
MIN_RAIL = SEA + 600.0

with open(SOURCE, encoding="utf-8") as handle:
    plan = json.load(handle)
with open(os.path.join(SAVED, "HoeEastFillInspection.json"), encoding="utf-8") as handle:
    inspection = json.load(handle)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
land = next((a for a in actors if a.get_actor_label() == "Landscape_Cradle_Unified"), None)
if land is None:
    raise RuntimeError("Landscape_Cradle_Unified is not registered")

sample_lines = [line for line in plan["lines"] if line["role"] != "e09_reverse"]
queries = []
where = []
for li, line in enumerate(sample_lines):
    for pi, point in enumerate(line["points"]):
        queries.append(unreal.Vector2D(point[0], point[1]))
        where.append((li, pi))
heights = []
for start in range(0, len(queries), 768):
    heights.extend(unreal.HoeWorldBuilderLibrary.sample_saved_landscape(land, queries[start:start + 768]))
    if start % 7680 == 0:
        unreal.log("HOE_EAST_HEIGHTS %d/%d" % (start, len(queries)))
if len(heights) != len(queries) or any(not math.isfinite(z) for z in heights):
    raise RuntimeError("Saved Landscape returned incomplete heights")
for (li, pi), z in zip(where, heights):
    sample_lines[li]["points"][pi][2] = max(MIN_RAIL, float(z))  # temporarily the ground profile
    sample_lines[li].setdefault("ground_z", []).append(float(z))


def length3(a, b):
    return math.dist(a, b)


def smooth(values, points, first, last):
    """Clamp a ground-following profile to an exact two-ended grade envelope."""
    out = list(values)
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
    if abs(last - first) > GRADE * total + 0.01:
        raise RuntimeError("Endpoint elevations are infeasible: %.3f > %.3f" %
                           (abs(last - first), GRADE * total))
    for i, run in enumerate(distance):
        lower = max(MIN_RAIL, first - GRADE * run, last - GRADE * (total - run))
        upper = min(first + GRADE * run, last + GRADE * (total - run))
        if lower > upper + 0.01:
            raise RuntimeError("Empty rail grade envelope at point %d" % i)
        out[i] = min(max(out[i], lower), max(lower, upper))
    out[0], out[-1] = first, last
    # Clipping alone does not make an arbitrary sampled curve Lipschitz.
    # Project adjacent samples until every segment satisfies the same limit.
    for _ in range(max(32, 2 * len(out))):
        largest_change = 0.0
        for i in range(1, len(out)):
            step = max(0.01, math.dist(points[i - 1][:2], points[i][:2]))
            value = min(max(out[i], out[i - 1] - GRADE * step), out[i - 1] + GRADE * step)
            largest_change = max(largest_change, abs(value - out[i]))
            out[i] = value
        out[-1] = last
        for i in range(len(out) - 2, -1, -1):
            step = max(0.01, math.dist(points[i][:2], points[i + 1][:2]))
            value = min(max(out[i], out[i + 1] - GRADE * step), out[i + 1] + GRADE * step)
            largest_change = max(largest_change, abs(value - out[i]))
            out[i] = value
        out[0] = first
        if largest_change < 0.0001:
            break
    observed = max((abs(out[i + 1] - out[i]) /
                    max(0.01, math.dist(points[i][:2], points[i + 1][:2]))
                    for i in range(len(out) - 1)), default=0.0)
    if observed > GRADE + 0.00001:
        raise RuntimeError("Rail profile did not converge to 2.5 percent: %.6f" % observed)
    return out


# One fixed elevation per physical graph node. Existing E09 anchors are authoritative.
node_ground = defaultdict(list)
for line in sample_lines:
    node_ground[tuple(line["points"][0][:2])].append(line["points"][0][2])
    node_ground[tuple(line["points"][-1][:2])].append(line["points"][-1][2])
anchors = plan["e09_anchors"]
fixed = {tuple(anchors[k][:2]): anchors[k][2] for k in ("N", "S")}
node_z = {q: fixed.get(q, max(MIN_RAIL, sum(v) / len(v))) for q, v in node_ground.items()}

# Reconcile graph-node elevations before profiling individual stretches. This is
# a feasibility projection, not terrain flattening: valleys remain available for
# bridges and local earthworks are recorded separately below.
node_edges = []
for line in sample_lines:
    if line["role"] not in ("main", "platform", "turnaround"):
        continue
    a = tuple(line["points"][0][:2])
    b = tuple(line["points"][-1][:2])
    run = sum(math.dist(p[:2], q[:2]) for p, q in zip(line["points"], line["points"][1:]))
    node_edges.append((a, b, GRADE * run, line["title"]))
for iteration in range(1000):
    worst = 0.0
    for a, b, allowance, title in node_edges:
        delta = node_z[b] - node_z[a]
        excess = abs(delta) - allowance
        if excess <= 0.0:
            continue
        worst = max(worst, excess)
        direction = 1.0 if delta > 0.0 else -1.0
        if a in fixed and b in fixed:
            raise RuntimeError("Fixed E09 anchors make an infeasible stretch: " + title)
        if a in fixed:
            node_z[b] -= direction * excess
        elif b in fixed:
            node_z[a] += direction * excess
        else:
            node_z[a] += direction * excess * 0.5
            node_z[b] -= direction * excess * 0.5
        if a not in fixed:
            node_z[a] = max(MIN_RAIL, node_z[a])
        if b not in fixed:
            node_z[b] = max(MIN_RAIL, node_z[b])
    if worst < 0.001:
        break
else:
    raise RuntimeError("Rail node grade reconciliation did not converge")

prepared = {}
for line in sample_lines:
    points = line["points"]
    first = node_z[tuple(points[0][:2])]
    last = node_z[tuple(points[-1][:2])]
    raw = [p[2] for p in points]
    z = smooth(raw, points, first, last)
    for p, height in zip(points, z):
        p[2] = height
    key = (line["source_line"], tuple(points[0][:2]), tuple(points[-1][:2]))
    # The platform owns the forward geometry; turnaround is also a real new path.
    if line["role"] in ("main", "platform", "turnaround"):
        prepared[key] = [p[2] for p in points]
    line.pop("ground_z_temp", None)

for line in plan["lines"]:
    if line["role"] == "reverse":
        points = line["points"]
        key = (line["source_line"], tuple(points[-1][:2]), tuple(points[0][:2]))
        candidates = [v for k, v in prepared.items() if k == key]
        if not candidates:
            raise RuntimeError("Missing forward elevation profile: " + repr(key))
        for p, z in zip(points, reversed(candidates[0])):
            p[2] = z
    elif line["role"] == "e09_reverse":
        original_section = 201 if line["section"] == 299 else 200
        original_next = 202 if original_section == 201 else 201
        old = next(l for l in inspection["rail_networks"][0]["lines"]
                   if l["section"] == original_section and l["next_section"] == original_next)
        old_points = list(reversed(old["points"]))
        if len(old_points) != len(line["points"]):
            raise RuntimeError("E09 reverse point count changed")
        for p, old_p in zip(line["points"], old_points):
            p[:] = list(old_p)


def nearest_along(line, q):
    best = None
    run = 0.0
    for i, (a, b) in enumerate(zip(line["points"], line["points"][1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = 0.0 if not l2 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / l2))
        p = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])]
        d = math.dist(p[:2], q[:2])
        if best is None or d < best[0]:
            best = (d, p, run + math.sqrt(l2) * t)
        run += math.sqrt(l2)
    return best


station_records = {}
for line in plan["lines"]:
    if line["role"] != "platform":
        continue
    error, dock, along = nearest_along(line, line["dock"])
    if error > 0.05:
        raise RuntimeError("Station Dock is off its platform: %s, %.4f cm" % (line["station"], error))
    line["dock"] = dock
    line["station_along_m"] = along / 100.0
    station_records[line["station"]] = {"dock": dock, "heading": line["heading"], "yaw": line["yaw"],
                                        "section": line["section"], "line_title": line["title"]}
for station in plan["stations"]:
    station.update(station_records[station["name"]])
    station["platform_length_m"] = 250.0 if station["rank"] in ("H", "A", "C") else 88.0

# Bridge/embankment spans use the real saved ground sampled before smoothing.
for line in sample_lines:
    ground = line.pop("ground_z")
    line["ground_range_m"] = [min(ground) / 100.0, max(ground) / 100.0]
    if line["role"] not in ("main", "platform", "turnaround"):
        continue
    bridges, carves, tunnels = [], [], []
    for i, (p, g) in enumerate(zip(line["points"], ground)):
        clearance = p[2] - g
        entry = {"index": i, "point": list(p), "ground_z": g, "clearance_m": clearance / 100.0}
        if clearance > 1200.0:
            bridges.append(entry)
        elif clearance < -3000.0:
            tunnels.append(entry)
        else:
            carves.append(entry)
    line["bridge_points"] = bridges
    line["carve_points"] = carves
    line["tunnel_points"] = tunnels
    line["max_abs_grade"] = max((abs(b[2] - a[2]) / max(0.01, math.dist(a[:2], b[:2]))
                                  for a, b in zip(line["points"], line["points"][1:])), default=0.0)
    line["length_m"] = sum(length3(a, b) for a, b in zip(line["points"], line["points"][1:])) / 100.0

joint_errors = []
by_section = defaultdict(list)
for line in plan["lines"]:
    by_section[line["section"]].append(line)
for line in plan["lines"]:
    for other in by_section[line["next_section"]]:
        if math.dist(line["points"][-1][:2], other["points"][0][:2]) < 0.05:
            joint_errors.append(math.dist(line["points"][-1], other["points"][0]))
if joint_errors and max(joint_errors) > 5.0:
    raise RuntimeError("3D rail joint mismatch: %.4f cm" % max(joint_errors))

plan["status"] = "elevations_prepared_not_imported"
plan["validation"].update({
    "z_status": "sampled_from_saved_Landscape_Cradle_Unified",
    "height_samples": len(queries),
    "max_joint_error_cm": max(joint_errors, default=0.0),
    "max_abs_grade": max((l.get("max_abs_grade", 0.0) for l in plan["lines"]), default=0.0),
    "bridge_sample_count": sum(len(l.get("bridge_points", [])) for l in plan["lines"]),
    "tunnel_sample_count": sum(len(l.get("tunnel_points", [])) for l in plan["lines"]),
    "runtime_status": "not_built_not_playtested",
})
with open(OUTPUT, "w", encoding="utf-8") as handle:
    json.dump(plan, handle, ensure_ascii=False, indent=2, allow_nan=False)
unreal.log("HOE_EAST_READY " + json.dumps(plan["validation"], ensure_ascii=False))
