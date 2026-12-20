#!/usr/bin/env python3
"""Single-route mountain access spline with stairs, cobbles and arched tunnels.

Coordinates are settlement-local metres; elevation is centimetres. The route has
real street contacts, no serpentine intersections and no per-segment twin rails.
"""
import math

MAX_SEGMENT_M = 2.0
# Garden-stair limit: no more 56-degree cliff flights. Most village approaches
# should be cobbled ramps; stairs are reserved for the remaining short grades.
MAX_GRADE = 0.25
HALF_WIDTH_M = 2.0
FLAT_START_M = 6.0
FLAT_END_M = 8.0
TUNNEL_COVER_CM = 600.0  # full 5.4 m arch must fit below the saved terrain
TUNNEL_CLEAR_WIDTH_CM = 320.0
TUNNEL_CLEAR_HEIGHT_CM = 540.0
TURN_DEGREES = 20.0
LANDING_HALF_LENGTH_M = 2.0

CODES = ("EF_E01B", "EF_E02B", "EF_E03B")

# Legacy controls are retained only to identify the superseded construction.
CONTROLS = {
    "EF_E01B": [(-20.0, 34.0), (-20.0, 44.0), (10.0, 64.0), (-8.0, 88.0), (-22.5, 108.0)],
    "EF_E02B": [(-22.5, 34.0), (-22.5, 48.0), (4.0, 70.0), (-6.0, 90.0), (-22.5, 108.0)],
    "EF_E03B": [(-20.0, 34.0), (-20.0, 46.0), (4.0, 64.0), (-6.0, 90.0), (-22.5, 108.0)],
}


def catmull(points, t):
    n = len(points)
    position = t * (n - 1)
    i = min(n - 2, int(position))
    f = position - i
    p0 = points[max(0, i - 1)]
    p1 = points[i]
    p2 = points[i + 1]
    p3 = points[min(n - 1, i + 2)]
    return tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * f
                        + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * f * f
                        + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * f * f * f) for k in (0, 1))


def sampled_spline(control):
    result = []
    for i in range(len(control) - 1):
        count = max(4, math.ceil(math.dist(control[i], control[i + 1]) / MAX_SEGMENT_M) * 3)
        for j in range(count):
            result.append(catmull(control, (i + j / count) / (len(control) - 1)))
    result.append(tuple(control[-1]))
    return result


def design(plan, ground):
    """Return a continuous spline and its measured terrain/tunnel classification."""
    control = plan.engineering.get("approach_controls")
    if not control:
        raise RuntimeError("Choose a measured village pad and approach controls before rebuilding " + plan.code)
    xy = sampled_spline(control)
    distances = [0.0]
    for a, b in zip(xy, xy[1:]):
        distances.append(distances[-1] + math.dist(a, b))
    length = distances[-1]
    start_xy = plan.to_ue(*xy[0])
    end_xy = plan.to_ue(*xy[-1])
    start_z = float(ground(*start_xy)) + 5.0
    end_z = float(plan.engineering.get("village_level_cm", ground(*end_xy))) + 5.0
    middle = length - FLAT_START_M - FLAT_END_M
    if middle <= 0:
        raise RuntimeError("Not enough mountain-spline length in " + plan.code)
    grade = (end_z - start_z) / (middle * 100.0)
    if abs(grade) > MAX_GRADE:
        raise RuntimeError("Spline stair exceeds the 45 cm step limit in %s: %.4f" % (plan.code, grade))

    points = []
    for q, along in zip(xy, distances):
        if along <= FLAT_START_M:
            z = start_z
        elif along >= length - FLAT_END_M:
            z = end_z
        else:
            z = start_z + (along - FLAT_START_M) * 100.0 * grade
        points.append((q[0], q[1], z))

    # Coalesce samples into actual 2 m construction bays while retaining the
    # exact curved centreline. No adjacent bay gets an arbitrary elevation.
    bays = []
    current = [points[0]]
    run = 0.0
    for q in points[1:]:
        while True:
            previous = current[-1]
            step = math.dist(previous[:2], q[:2])
            if run + step < MAX_SEGMENT_M or step < 0.0001:
                if math.dist(previous[:2], q[:2]) > 0.0001:
                    current.append(q)
                    run += step
                break
            need = MAX_SEGMENT_M - run
            t = need / step
            cut = tuple(previous[k] + (q[k] - previous[k]) * t for k in range(3))
            current.append(cut)
            bays.append(current)
            current = [cut]
            run = 0.0
            if math.dist(cut[:2], q[:2]) < 0.0001:
                break
    if len(current) > 1:
        bays.append(current)
    nodes = [list(bay[0]) for bay in bays] + [list(bays[-1][-1])]
    node_distance = [0.0]
    for a, b in zip(nodes, nodes[1:]):
        node_distance.append(node_distance[-1] + math.dist(a[:2], b[:2]))

    # A sharp stair turn is a real level rest area. Cobble bends remain a simple
    # curved path. Flattening is done in the route profile before any meshes exist.
    turns = []
    for i in range(1, len(nodes) - 1):
        a, b, c = nodes[i - 1], nodes[i], nodes[i + 1]
        va = (b[0] - a[0], b[1] - a[1])
        vb = (c[0] - b[0], c[1] - b[1])
        dot = sum(va[k] * vb[k] for k in (0, 1)) / max(0.001, math.hypot(*va) * math.hypot(*vb))
        angle = math.degrees(math.acos(max(-1.0, min(1.0, dot))))
        if angle < TURN_DEGREES or node_distance[i] < FLAT_START_M + 2.0 or node_distance[i] > length - FLAT_END_M - 2.0:
            continue
        if turns and node_distance[i] - turns[-1]["distance_m"] < 6.0:
            if angle <= turns[-1]["turn_degrees"]:
                continue
            turns.pop()
        turns.append({"index": i, "distance_m": node_distance[i], "turn_degrees": angle,
                      "u": b[0], "v": b[1], "z": b[2], "yaw": 0.0})
    # Integrate a constant grade only between horizontal sections. This keeps
    # every joint continuous and accounts for landings in the total elevation.
    flat_windows = [(0.0, FLAT_START_M)]
    flat_windows += [(t["distance_m"] - LANDING_HALF_LENGTH_M, t["distance_m"] + LANDING_HALF_LENGTH_M) for t in turns]
    flat_windows += [(length - FLAT_END_M, length)]
    sections = []
    cursor = 0.0
    for lo, hi in sorted(flat_windows):
        if lo > cursor:
            sections.append((cursor, lo, False))
        sections.append((lo, hi, True))
        cursor = hi
    moving_length = sum(b - a for a, b, flat in sections if not flat)
    grade = (end_z - start_z) / (moving_length * 100.0)
    if abs(grade) > MAX_GRADE:
        raise RuntimeError("Landing-adjusted spline exceeds grade limit in " + plan.code)

    def profile(distance):
        climbed = 0.0
        for lo, hi, flat in sections:
            if distance <= hi:
                return start_z + climbed + (0.0 if flat else (distance - lo) * 100.0 * grade)
            if not flat:
                climbed += (hi - lo) * 100.0 * grade
        return end_z

    for i, q in enumerate(nodes):
        q[2] = profile(node_distance[i])
    for turn in turns:
        turn["z"] = profile(turn["distance_m"])

    queries = []
    for i, q in enumerate(nodes):
        a = nodes[max(0, i - 1)]
        b = nodes[min(len(nodes) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        nx, ny = (-dy / ln, dx / ln) if ln > 0.001 else (0.0, 1.0)
        for side in (-1.0, 0.0, 1.0):
            queries.append(plan.to_ue(q[0] + side * HALF_WIDTH_M * nx, q[1] + side * HALF_WIDTH_M * ny))
    heights = [float(ground(*q)) for q in queries]

    segments = []
    for i, (a, b) in enumerate(zip(nodes, nodes[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        run_cm = math.hypot(dx, dy) * 100.0
        if run_cm < 1.0:
            raise RuntimeError("Zero-length spline bay in " + plan.code)
        dz = b[2] - a[2]
        actual_grade = dz / run_cm
        if abs(actual_grade) > MAX_GRADE + 0.01:
            raise RuntimeError("Unwalkable bay %s[%d]: grade %.6f run %.3f cm dz %.3f cm a=%r b=%r" %
                               (plan.code, i, actual_grade, run_cm, dz, a, b))
        if run_cm > MAX_SEGMENT_M * 100.0 + 0.01 or abs(dz) / 8.0 > 45.0:
            raise RuntimeError("Oversized stair tread or bay in " + plan.code)
        mx, my, mz = ((a[k] + b[k]) * 0.5 for k in range(3))
        ground_center = float(ground(*plan.to_ue(mx, my)))
        nx, ny = -dy / (run_cm / 100.0), dx / (run_cm / 100.0)
        left_ground = float(ground(*plan.to_ue(mx + nx * HALF_WIDTH_M, my + ny * HALF_WIDTH_M)))
        right_ground = float(ground(*plan.to_ue(mx - nx * HALF_WIDTH_M, my - ny * HALF_WIDTH_M)))
        tunnel = ground_center > mz + TUNNEL_COVER_CM
        surface = "cobble" if abs(actual_grade) < 0.12 else "stairs"
        ascending = dz >= 0.0
        foot = a if ascending else b
        yaw = math.degrees(math.atan2(dy, dx))
        segments.append({"index": i, "a": list(a), "b": list(b), "run_cm": run_cm,
                         "rise_cm": abs(dz), "grade": actual_grade,
                         "u": foot[0], "v": foot[1], "z": foot[2],
                         "yaw": plan.yaw(yaw + (0.0 if ascending else 180.0)),
                         "direction_yaw": plan.yaw(yaw), "pitch": math.degrees(math.atan2(dz, run_cm)),
                         "mode": "tunnel" if tunnel else "exterior", "surface": surface,
                         "ground_mid_z": ground_center,
                         "rail_left": not tunnel and mz - left_ground > 150.0,
                         "rail_right": not tunnel and mz - right_ground > 150.0})
    platforms = []
    for turn in turns:
        incident = [segments[turn["index"] - 1], segments[turn["index"]]]
        if all(s["surface"] == "cobble" for s in incident):
            continue
        a, b = nodes[turn["index"] - 1], nodes[turn["index"] + 1]
        turn["yaw"] = plan.yaw(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
        kind = "chamber" if any(s["mode"] == "tunnel" for s in incident) else "landing"
        platform = dict(turn)
        platform["kind"] = kind
        platform["clear_width_cm"] = 640.0 if kind == "chamber" else 400.0
        platform["length_m"] = 4.0
        platform["rail_left"] = False
        platform["rail_right"] = False
        if kind == "landing":
            angle = math.radians(turn["yaw"] - math.degrees(plan.angle))
            nx, ny = -math.sin(angle), math.cos(angle)
            x, y = plan.to_ue(turn["u"], turn["v"])
            lx, ly = plan.to_ue(turn["u"] + nx * 2.0, turn["v"] + ny * 2.0)
            rx, ry = plan.to_ue(turn["u"] - nx * 2.0, turn["v"] - ny * 2.0)
            platform["rail_left"] = turn["z"] - float(ground(lx, ly)) > 150.0
            platform["rail_right"] = turn["z"] - float(ground(rx, ry)) > 150.0
        index = len(platforms)
        platforms.append(platform)
        for segment in incident:
            segment["junction_index"] = index
            segment["surface"] = kind
            if kind == "chamber":
                segment["mode"] = "tunnel"

    return {"mode": "spline_stair_cobble_tunnel", "top": list(nodes[0]), "bottom": list(nodes[-1]),
            "points": [list(q) for q in nodes], "segments": segments, "platforms": platforms,
            "length_m": sum(s["run_cm"] for s in segments) / 100.0,
            "delta_cm": nodes[0][2] - nodes[-1][2], "max_grade": max(abs(s["grade"]) for s in segments),
            "max_flight_rise_cm": max(s["rise_cm"] for s in segments),
            "deck_width_m": HALF_WIDTH_M * 2.0,
            "tunnel_clear_width_cm": TUNNEL_CLEAR_WIDTH_CM, "tunnel_clear_height_cm": TUNNEL_CLEAR_HEIGHT_CM,
            "tunnel_segments": sum(s["mode"] == "tunnel" for s in segments),
            "cobble_segments": sum(s["surface"] == "cobble" for s in segments),
            "stair_segments": sum(s["surface"] == "stairs" for s in segments),
            "landings": sum(p["kind"] == "landing" for p in platforms),
            "chambers": sum(p["kind"] == "chamber" for p in platforms)}
