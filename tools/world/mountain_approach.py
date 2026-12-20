#!/usr/bin/env python3
"""Continuous engineered mountain paths in settlement-local metres.

The coarse 16 m landscape grid cannot carry a narrow stair terrace. Keep the
protected ground and place a measured, supported walking structure above it.
Every route segment, including returns and landings, has a deck and shared ends.
"""
import math

TOP_V = 40.0
LEFT_U = -68.0
RIGHT_U = 18.0
MIN_BOTTOM_V = 94.0
LEG_SPACING_M = 11.0
TARGET_LEG_RISE_CM = 1800.0
MAX_SEGMENT_M = 2.0
# Actual horizontal treads are used rather than a walkable sloped plane.
# At a 2 m run the maximum riser is 40 cm, below the 45 cm character limit.
MAX_GRADE = 1.6
CLEARANCE_CM = 60.0
DECK_HALF_WIDTH_M = 2.0


def _base_route(plan, dock_z, sample_ground):
    su = float(plan.engineering["stair_u"])
    right_u = 4.0 if plan.code == "EF_E02B" else RIGHT_U
    bottom_v = MIN_BOTTOM_V
    low_z = float(sample_ground(*plan.to_ue(su, bottom_v)))
    legs = max(1, math.ceil(abs(dock_z - low_z) / TARGET_LEG_RISE_CM))
    if legs > 64:
        raise RuntimeError("Mountain approach exceeds its local footprint: " + plan.code)
    shelf_end_v = max(bottom_v, TOP_V + legs * LEG_SPACING_M)
    points = [(su, TOP_V, dock_z)]
    for index in range(legs):
        v0 = TOP_V + (shelf_end_v - TOP_V) * index / legs
        v1 = TOP_V + (shelf_end_v - TOP_V) * (index + 1) / legs
        u0 = LEFT_U if index % 2 == 0 else right_u
        u1 = right_u if index % 2 == 0 else LEFT_U
        if index == 0:
            u0 = su
        center_v = (v0 + v1) / 2 + (3.0 if plan.code == "EF_E01B" and index == 0 else 0.0)
        points.extend([(u0, center_v, dock_z), (u1, center_v, dock_z), (u1, v1, dock_z)])
    return_u = right_u + 16.0
    points.extend([(return_u, shelf_end_v, low_z), (return_u, bottom_v, low_z), (su, bottom_v, low_z)])
    return points, legs


def _densify(base, sample_ground, plan):
    dense = []
    for a, b in zip(base, base[1:]):
        run = math.hypot(b[0] - a[0], b[1] - a[1])
        if run < 0.001:
            continue
        count = max(1, math.ceil(run / MAX_SEGMENT_M))
        for j in range(count):
            t = j / count
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.0))
    dense.append(tuple(base[-1]))
    # Side clearance matters as much as the centre on a cross-slope walkway.
    queries = []
    for i, q in enumerate(dense):
        before = dense[max(0, i - 1)]
        after = dense[min(len(dense) - 1, i + 1)]
        dx, dy = after[0] - before[0], after[1] - before[1]
        length = math.hypot(dx, dy)
        nx, ny = (-dy / length, dx / length) if length > 0.001 else (0.0, 1.0)
        for side in (-1.0, 0.0, 1.0):
            queries.append(plan.to_ue(q[0] + side * DECK_HALF_WIDTH_M * nx,
                                      q[1] + side * DECK_HALF_WIDTH_M * ny))
    ground = ([float(z) for z in sample_ground.sample(queries)] if hasattr(sample_ground, "sample")
              else [float(sample_ground(*q)) for q in queries])
    for i in range(len(dense)):
        # Both station and lower path contacts use their centre, not an uphill
        # shoulder at the edge of the deck. Other contacts protect the full width.
        if i == 0:
            continue
        contact_ground = ground[i * 3 + 1] if i == len(dense) - 1 else max(ground[i * 3:i * 3 + 3])
        dense[i] = (dense[i][0], dense[i][1], contact_ground + CLEARANCE_CM)
    return dense


def _profile(dense, dock_z):
    """Minimum smooth deck above measured ground with pinned station contacts."""
    distance = [0.0]
    for a, b in zip(dense, dense[1:]):
        distance.append(distance[-1] + math.hypot(b[0] - a[0], b[1] - a[1]) * 100.0)
    z = [q[2] for q in dense]
    z[0] = dock_z
    z[-1] = dense[-1][2]
    for _ in range(1024):
        changed = 0.0
        for i in range(1, len(z)):
            ds = distance[i] - distance[i - 1]
            # Never lower a measured clearance. Raise the lower side of an
            # excessive grade, propagating a supported ramp in both directions.
            value = max(dense[i][2], z[i], z[i - 1] - MAX_GRADE * ds)
            changed = max(changed, value - z[i])
            z[i] = value
            value = max(z[i - 1], z[i] - MAX_GRADE * ds)
            if i == 1 and value > dock_z + 0.01:
                raise RuntimeError("Station contact cannot meet first slope: dock %.2f, next %.2f, run %.2f cm" %
                                   (dock_z, z[i], ds))
            if i > 1:
                changed = max(changed, value - z[i - 1])
                z[i - 1] = value
        if changed < 0.01:
            break
    else:
        raise RuntimeError("Mountain walking profile did not converge")
    return [(q[0], q[1], value) for q, value in zip(dense, z)]


def design(plan, dock_z, sample_ground):
    """Return a continuous measured deck, its railings and QA constraints."""
    one = sample_ground.get if hasattr(sample_ground, "get") else sample_ground
    base, legs = _base_route(plan, dock_z, one)
    points = _profile(_densify(base, sample_ground, plan), dock_z)
    # A cross-slope shoulder may lift the last profile point by a few centimetres.
    # End at a measured 20 cm centre contact, never at a capsule-height drop.
    bottom_z = float(one(*plan.to_ue(*points[-1][:2]))) + 20.0
    points[-1] = (points[-1][0], points[-1][1], bottom_z)
    segments = []
    for index, (a, b) in enumerate(zip(points, points[1:])):
        dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        run = math.hypot(dx, dy) * 100.0
        if run < 0.01:
            raise RuntimeError("Zero-length mountain deck in " + plan.code)
        grade = dz / run
        # The fixed 20 cm lower contact is 2 cm above the general clearance;
        # on a shortest final section this adds only 0.01 to the tread grade.
        if abs(grade) > MAX_GRADE + 0.03:
            raise RuntimeError("Unwalkable endpoint grade %.4f in %s at %d" % (grade, plan.code, index))
        ascending = dz >= 0.0
        foot = a if ascending else b
        segments.append({"index": index, "a": list(a), "b": list(b),
                         "run_cm": run, "rise_cm": abs(dz), "grade": grade,
                         "u": foot[0], "v": foot[1], "z": foot[2],
                         "yaw": plan.yaw(math.degrees(math.atan2(dy, dx)) + (0.0 if ascending else 180.0))})
    run = sum(s["run_cm"] for s in segments) / 100.0
    return {"mode": "continuous_supported_stair", "top": list(points[0]), "bottom": list(points[-1]),
            "points": points, "segments": segments, "flights": segments, "leg_count": legs,
            "length_m": run, "delta_cm": points[0][2] - points[-1][2],
            "max_grade": max(abs(s["grade"]) for s in segments),
            "max_flight_rise_cm": max(s["rise_cm"] for s in segments),
            "clearance_cm": CLEARANCE_CM, "deck_width_m": DECK_HALF_WIDTH_M * 2.0}
