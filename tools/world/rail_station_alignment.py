"""Read-only station track geometry audit and guarded straightening plan."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "HOE/Saved/HoeEastFillReady.json"
OUTPUT = ROOT / "HOE/Saved/HoeStationTrackAlignment.json"


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def norm(v):
    length = math.hypot(*v)
    return (v[0] / length, v[1] / length) if length else (1.0, 0.0)


def projection(point, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / max(length2, 1e-9)))
    q = (a[0] + t * dx, a[1] + t * dy)
    return t, math.hypot(point[0] - q[0], point[1] - q[1])


def polyline_projection(point, points):
    best = (float("inf"), 0, 0.0, points[0])
    for i, (a, b) in enumerate(zip(points, points[1:])):
        t, distance = projection(point, a, b)
        if distance < best[0]:
            best = (distance, i, t, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return best


def main():
    plan = json.loads(SOURCE.read_text(encoding="utf-8"))
    lines = plan["lines"]
    stations = {s["name"]: s for s in plan["stations"]}
    forward = {l["section"]: l for l in lines if l["role"] == "platform"}
    reverse = [l for l in lines if l["role"] == "reverse"]
    rows = []
    for station in plan["stations"]:
        line = forward.get(station["section"])
        if not line:
            raise RuntimeError("Missing platform line: " + station["name"])
        points = line["points"]
        heading = norm(station["heading"])
        normal = (-heading[1], heading[0])
        dock = station["dock"]
        distance, segment, t, near = polyline_projection(dock, points)
        local = [((p[0] - dock[0]) * heading[0] + (p[1] - dock[1]) * heading[1],
                  (p[0] - dock[0]) * normal[0] + (p[1] - dock[1]) * normal[1]) for p in points]
        half = station["platform_length_m"] * 50.0
        zone = [{"x": x, "y": y} for x, y in local if abs(x) <= half and abs(y) < 5000.0]
        samples = []
        for offset in range(-int(half), int(half) + 1, 500):
            desired = (dock[0] + offset * heading[0], dock[1] + offset * heading[1])
            d, i, fraction, actual = polyline_projection(desired, points)
            lateral = (actual[0] - desired[0]) * normal[0] + (actual[1] - desired[1]) * normal[1]
            samples.append({"offset_cm": offset, "error_cm": d, "lateral_cm": lateral,
                            "segment": i, "t": fraction})
        candidates = [r for r in reverse if len(r["points"]) == len(points) and
                      math.dist(r["points"][0], points[-1]) < 0.01 and math.dist(r["points"][-1], points[0]) < 0.01]
        mirror = len(candidates) == 1 and all(math.dist(a, b) < 0.01 for a, b in zip(reversed(points), candidates[0]["points"]))
        rows.append({"station": station["name"], "section": line["section"], "next_section": line["next_section"],
                     "dock_polyline_error_cm": distance, "nearest_segment": segment,
                     "max_lateral_error_cm": max((abs(s["lateral_cm"]) for s in samples if abs(s["offset_cm"]) <= half and s["error_cm"] < abs(s["offset_cm"])), default=0.0),
                     "max_error_cm": max((abs(p["y"]) for p in zone), default=0.0),
                     "platform_coverage_cm": [min((p["x"] for p in zone), default=0.0), max((p["x"] for p in zone), default=0.0)],
                     "platform_required_cm": [-half, half], "reverse_exact": bool(mirror),
                     "point_count": len(points), "samples": samples})
    for row in rows:
        if row["max_error_cm"] > 100.0:
            line = forward[row["section"]]
            station = stations[row["station"]]
            h = norm(station["heading"])
            n = (-h[1], h[0])
            dock = station["dock"]
            row["local_points"] = [{"index": i,
                "x": (p[0] - dock[0]) * h[0] + (p[1] - dock[1]) * h[1],
                "y": (p[0] - dock[0]) * n[0] + (p[1] - dock[1]) * n[1], "z": p[2]}
                for i, p in enumerate(line["points"])
                if abs((p[0] - dock[0]) * h[0] + (p[1] - dock[1]) * h[1]) <= station["platform_length_m"] * 50
                and abs((p[0] - dock[0]) * n[0] + (p[1] - dock[1]) * n[1]) < 5000.0]
    report = {"status": "read_only_measurement", "stations": len(rows),
              "stations_over_1m": sum(r["max_error_cm"] > 100 for r in rows),
              "stations_over_4m_stop_tolerance": sum(r["max_error_cm"] > 400 for r in rows),
              "all_reverse_pairs_exact": all(r["reverse_exact"] for r in rows), "results": rows}
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, ensure_ascii=False))
    for row in sorted(rows, key=lambda r: r["max_error_cm"], reverse=True)[:12]:
        print(json.dumps({k: row[k] for k in ("station", "section", "max_error_cm", "dock_polyline_error_cm", "point_count")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
