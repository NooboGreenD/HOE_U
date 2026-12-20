#!/usr/bin/env python3
"""Build verifiable ordinary-service loops from the exported live eastern rail graph."""
import heapq
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
AUDIT = SAVED / "HoeEastTransportAudit.json"
OUT = SAVED / "HoeContinentalTimetable.json"

ECON, REST, COUPE, SV = 104, 105, 106, 107
MAIL, BOX, GONDOLA, PLATFORM = 108, 109, 110, 111

NORTH = ["Кипрейск", "Телеграфный разъезд", "Хладоморск", "Студёные Ворота", "Звездица", "Полигонный разъезд", "Горнило", "Плавневый полустанок"]
EAST = ["Окоёмская Развилка", "Полустанок у Слезы", "Житоград", "Мостовой пол. на Ржавице", "Восходня", "Звонкие Воды", "Китовая Губа", "Ельник"]
SOUTH = ["Железные Врата (Валт)", "Слободская платформа", "«Ветряной Редут»", "Мельничный разъезд", "Рудная станция", "Острожный тупик Копры", "«Перекрест»", "Новопашня", "Охрянск", "Солеварный разъезд", "Устьяр", "Карнизный разъезд"]
E09 = ["Крановая Галерея", "Ряжевый Шлюз", "Поморская Стрелка", "Мглицкий Мост", "Железные Врата (Валт)", "Слободская платформа"]

P6 = [ECON, REST, COUPE, ECON, SV, COUPE]
P8 = [ECON, ECON, REST, COUPE, SV, COUPE, ECON, COUPE]
P4 = [ECON, REST, COUPE, SV]
F12 = [MAIL, BOX, GONDOLA, PLATFORM, BOX, MAIL, GONDOLA, PLATFORM, BOX, GONDOLA, MAIL, PLATFORM]
F10 = [MAIL, BOX, GONDOLA, PLATFORM, BOX, GONDOLA, MAIL, PLATFORM, BOX, GONDOLA]
F15 = [MAIL, BOX, GONDOLA, PLATFORM, BOX, MAIL, GONDOLA, PLATFORM, BOX, GONDOLA, MAIL, PLATFORM, BOX, GONDOLA, MAIL]

SPECS = [
    ("P_NORTH", False, NORTH, P6, 0.0),
    ("P_EAST", False, EAST, P8, 17.0),
    ("P_SOUTH", False, SOUTH, P8, 34.0),
    ("P_E09", False, E09, P4, 51.0),
    ("F_NORTH", True, [NORTH[0], NORTH[2], NORTH[4], NORTH[6]], F12, 68.0),
    ("F_EAST", True, [EAST[0], EAST[2], EAST[4], EAST[6]], F10, 85.0),
    ("F_SOUTH", True, [SOUTH[0], SOUTH[2], SOUTH[4], SOUTH[6], SOUTH[8], SOUTH[10]], F15, 102.0),
    ("F_E09", True, [E09[0], E09[2], E09[4]], F10, 119.0),
]


def nearest_on_line(point, points):
    best = (400.0, None)
    start = 0.0
    for a, b in zip(points, points[1:]):
        dx, dy, dz = (b[i] - a[i] for i in range(3))
        denom = dx * dx + dy * dy + dz * dz
        t = max(0.0, min(1.0, sum((point[i] - a[i]) * (b[i] - a[i]) for i in range(3)) / denom)) if denom else 0.0
        q = [a[i] + t * (b[i] - a[i]) for i in range(3)]
        distance = math.dist(point, q)
        if distance < best[0]:
            best = (distance, start + math.dist(a, q))
        start += math.dist(a, b)
    return best


def build():
    data = json.loads(AUDIT.read_text(encoding="utf-8"))
    lines = data["lines"]
    hubs = {h["title"]: h for h in data["hubs"]}
    outgoing = {}
    for line in lines:
        outgoing.setdefault(line["section"], []).append(line["index"])
    stop_lines = set()
    candidates = {}
    for title, hub in hubs.items():
        found = []
        for line in lines:
            error, along = nearest_on_line(hub["dock"], line["points"])
            if along is not None:
                found.append({"line": line["index"], "along_cm": along, "dock_error_cm": error})
                stop_lines.add(line["index"])
        if found:
            candidates[title] = found

    def node_path(start, goal):
        distance = {start: 0.0}
        previous = {}
        queue = [(0.0, start)]
        while queue:
            cost, node = heapq.heappop(queue)
            if cost != distance.get(node):
                continue
            if node == goal:
                result = []
                while node != start:
                    line = previous[node]
                    result.append(line)
                    node = lines[line]["section"]
                return list(reversed(result)), cost
            for index in outgoing.get(node, []):
                line = lines[index]
                nxt = line["next"]
                # Prefer bypasses, but do not make a station corridor artificially unreachable.
                step = line["length_cm"] + (100000.0 if index in stop_lines else 0.0)
                new = cost + step
                if new < distance.get(nxt, float("inf")):
                    distance[nxt] = new
                    previous[nxt] = index
                    heapq.heappush(queue, (new, nxt))
        raise RuntimeError(f"No directed path {start} -> {goal}")

    def to_station(start, title):
        best = None
        for stop in candidates[title]:
            section = lines[stop["line"]]["section"]
            path, cost = node_path(start, section)
            score = cost + stop["along_cm"]
            if best is None or score < best[0]:
                best = (score, path + [stop["line"]], stop)
        return best

    routes = []
    issues = []
    for route_id, freight, titles, roles, phase in SPECS:
        if any(t not in candidates for t in titles):
            raise RuntimeError("Missing station candidate in " + route_id)
        variants = []
        for first in candidates[titles[0]]:
            current = first
            edges = [first["line"]]
            stops = [{"title": titles[0], "edge_index": 0, "line": first["line"], "along_cm": first["along_cm"]}]
            try:
                for title in titles[1:]:
                    _, path, target = to_station(lines[current["line"]]["next"], title)
                    edges.extend(path)
                    current = target
                    stops.append({"title": title, "edge_index": len(edges) - 1, "line": target["line"], "along_cm": target["along_cm"]})
                tail, _ = node_path(lines[current["line"]]["next"], lines[first["line"]]["section"])
                edges.extend(tail)
            except RuntimeError:
                continue
            repeats = len(edges) - len(set(edges))
            length = sum(lines[i]["length_cm"] for i in edges)
            variants.append((repeats, length, first, edges, stops))
        if not variants:
            issues.append(route_id + ": no closed route")
            continue
        repeats, length, first, edges, stops = min(variants, key=lambda v: (v[0], v[1]))
        if not edges or lines[edges[-1]]["next"] != lines[edges[0]]["section"]:
            issues.append(route_id + ": last edge does not close to first section")
        for a, b in zip(edges, edges[1:] + edges[:1]):
            if lines[a]["next"] != lines[b]["section"]:
                issues.append(route_id + f": broken join {a} -> {b}")
        speed = 850.0 if freight else 1200.0
        edge_starts = []
        total = 0.0
        for index in edges:
            edge_starts.append(total)
            total += lines[index]["length_cm"]
        for stop in stops:
            stop["nominal_distance_cm"] = edge_starts[stop["edge_index"]] + stop["along_cm"]
        previous = 0.0
        elapsed = 0.0
        for stop in stops:
            elapsed += max(0.0, stop["nominal_distance_cm"] - previous) / speed
            stop["nominal_offset_game_min"] = round((phase / 0.2 + elapsed) * 0.2, 3)
            previous = stop["nominal_distance_cm"]
            elapsed += 45.0 if freight else 32.0
        routes.append({"id": route_id, "freight": freight, "roles": roles, "phase_game_min": phase,
                       "dwell_seconds": 45.0 if freight else 32.0, "cruise_cm_per_sec": speed,
                       "lines": edges, "edge_starts_cm": edge_starts, "length_cm": total,
                       "stops": stops, "repeated_line_occurrences": repeats})
    passengers = [r for r in routes if not r["freight"]]
    covered = {s["title"] for r in passengers for s in r["stops"]}
    required = {p["name"] for p in json.loads((SAVED / "HoeEastFillPlan.json").read_text(encoding="utf-8"))["stations"]}
    required |= set(E09[:4])
    missing = sorted(required - covered)
    if missing:
        issues.append("Passenger coverage missing: " + ", ".join(missing))
    if not any(any(200 <= lines[i]["section"] <= 213 for i in r["lines"]) for r in routes):
        issues.append("E09 is absent from all routes")
    for route in routes:
        count = len(route["roles"])
        if route["freight"]:
            if not 10 <= count <= 15 or set(route["roles"]) != {MAIL, BOX, GONDOLA, PLATFORM}:
                issues.append(route["id"] + ": invalid freight consist")
        else:
            if not 4 <= count <= 8 or route["roles"].count(REST) != 1 or not {ECON, COUPE, SV}.issubset(route["roles"]):
                issues.append(route["id"] + ": invalid passenger consist")
    report = {"status": "passed" if not issues else "failed", "source": str(AUDIT),
              "world": data["world"], "network_line_count": len(lines),
              "network_fingerprint": data["network_fingerprint"], "routes": routes,
              "passenger_station_coverage": sorted(covered), "issues": issues,
              "runtime_status": "plan_only_not_playtested"}
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "routes": [{"id": r["id"], "cars": len(r["roles"]),
          "edges": len(r["lines"]), "stops": len(r["stops"]), "length_km": round(r["length_cm"] / 100000, 2),
          "repeats": r["repeated_line_occurrences"]} for r in routes], "issues": issues}, ensure_ascii=False, indent=2))
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    build()
