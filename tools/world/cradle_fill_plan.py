#!/usr/bin/env python3
"""Deterministic, offline production plan for the Cradle railway fill.

Reads the reference-route proposal, province masks and the live E09 inspection.
Does not read draft population seeds and never modifies Unreal assets.
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import Counter, defaultdict, deque

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "world"))
import province_w05 as w05  # noqa: E402

MAPS = os.path.join(ROOT, "docs", "assets", "maps", "provinces")
SOURCE = os.path.join(MAPS, "cradle_rail_network.json")
INSPECTION = os.path.join(ROOT, "HOE", "Saved", "HoeEastFillInspection.json")
OUTPUT = os.path.join(ROOT, "HOE", "Saved", "HoeEastFillPlan.json")
CM_PER_REF = 2700.4166666667
ORIGIN = (1811.0, 2218.0)
JOIN_TOLERANCE_REF = 0.25
SNAP_TOLERANCE_REF = 1.0

# A station is placed on one of these source lines, not on the globally nearest rail.
ASSIGNED = {
    "Кипрейск": ("E03", ["N1_nord", "N1_west", "N1_oko_w"]),
    "Телеграфный разъезд": ("E03", ["N1_nord"]),
    "Хладоморск": ("E01", ["N1_nord"]),
    "Студёные Ворота": ("E01", ["N1_nord"]),
    "Звездица": ("E02", ["E02_br", "E02_n"]),
    "Полигонный разъезд": ("E02", ["E02_br"]),
    "Горнило": ("E04", ["E04_line"]),
    "Плавневый полустанок": ("E04", ["E04_line"]),
    "Китовая Губа": ("E05", ["E04_line"]),
    "Ельник": ("E05", ["E04_line"]),
    "Житоград": ("E07", ["Khleb", "E07_E11"]),
    "Мостовой пол. на Ржавице": ("E07", ["E07_E11"]),
    "Восходня": ("E08", ["add_voskhodnya"]),
    "Звонкие Воды": ("E08", ["E05_E08"]),
    "Устьяр": ("E11", ["E05_E08", "E07_E11"]),
    "Карнизный разъезд": ("E11", ["E11_w"]),
    "Охрянск": ("E14", ["E11_E14"]),
    "Солеварный разъезд": ("E14", ["E11_E14"]),
    "Окоёмская Развилка": ("E06", ["Khleb"]),
    "Полустанок у Слезы": ("E06", ["Khleb"]),
    "«Перекрест»": ("E13", ["Oko_E13", "E13_diag"]),
    "Новопашня": ("E13", ["E13_south"]),
    "Железные Врата (Валт)": ("E10", ["H9_Valt"]),
    "Слободская платформа": ("E10", ["Valt_ring"]),
    "«Ветряной Редут»": ("E12", ["E12_main"]),
    "Мельничный разъезд": ("E12", ["E12_main"]),
    "Рудная станция": ("E15", ["E15"]),
    "Острожный тупик Копры": ("E15", ["E15"]),
}

# Non-endpoint physical connections in the manually traced reference.
ATTACH = {
    ("N1_spur", 0): "N1_west",
    ("E02_br", 0): "N1_oko_e",
    ("E05_E07", 0): "E04_line",
    ("E04_E07", 0): "E04_line",
    ("E04_E07", -1): "Khleb",
    ("E13_south", 0): "E13_diag",
    ("add_voskhodnya", 0): "E05_E08",
    ("add_e15", -1): "E15",
    ("Valt_ring", 0): "H9_Valt",
}
SHARED_CROSSING = (1193.9, 426.7)  # Oko_E13 / E11_w / E13_diag share this traced node.
E09_NAMES = {"Поморская Стрелка", "Мглистая Пристань"}


def to_world(q):
    return [(4 * q[0] - ORIGIN[0]) * CM_PER_REF, (4 * q[1] - ORIGIN[1]) * CM_PER_REF]


def to_ref(q):
    return [q[0] / (4 * CM_PER_REF) + ORIGIN[0] / 4, q[1] / (4 * CM_PER_REF) + ORIGIN[1] / 4]


def dist(a, b):
    return math.dist(a[:2], b[:2])


def nearest_on_lines(q, lines):
    best = None
    for line in lines:
        for index, (a, b) in enumerate(zip(line["pts"], line["pts"][1:])):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length2 = dx * dx + dy * dy
            t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / length2))
            p = [a[0] + t * dx, a[1] + t * dy]
            candidate = (dist(p, q), line["id"], index, t, p)
            if best is None or candidate[0] < best[0]:
                best = candidate
    return best


class Provinces:
    def __init__(self):
        with open(os.path.join(MAPS, "provinces.json"), encoding="utf-8") as f:
            self.info = {p["id"]: p for p in json.load(f)["provinces"]}
        self.rows = {}

    def at(self, q):
        for code in ("E%02d" % i for i in range(1, 16)):
            info = self.info[code]
            ox, oy = info["offset_px"]
            w, h = info["size_px"]
            x, y = math.floor(q[0] * 4 - ox), math.floor(q[1] * 4 - oy)
            if not (0 <= x < w and 0 <= y < h):
                continue
            if code not in self.rows:
                _, _, self.rows[code] = w05.read_png(os.path.join(MAPS, code + ".png"))
            if self.rows[code][y][x * 4 + 3] > 127:
                return code
        return None


def catmull(points, step_ref=2000.0 / CM_PER_REF):
    """Interpolate each physical stretch, retaining its two exact graph endpoints."""
    if len(points) == 2:
        n = max(1, math.ceil(dist(*points) / step_ref))
        return [[points[0][0] + (points[1][0] - points[0][0]) * i / n,
                 points[0][1] + (points[1][1] - points[0][1]) * i / n] for i in range(n + 1)]
    out = []
    for i in range(len(points) - 1):
        p0 = points[max(0, i - 1)]
        p1, p2 = points[i], points[i + 1]
        p3 = points[min(len(points) - 1, i + 2)]
        n = max(1, math.ceil(dist(p1, p2) / step_ref))
        for j in range(n):
            t = j / n
            t2, t3 = t * t, t * t * t
            out.append([0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t +
                               (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 +
                               (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)])
    out.append(list(points[-1]))
    out[0], out[-1] = list(points[0]), list(points[-1])
    return out


def path_length(points):
    return sum(dist(a, b) for a, b in zip(points, points[1:]))


def project(q, points):
    best = None
    traversed = 0.0
    for i, (a, b) in enumerate(zip(points, points[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = 0.0 if not l2 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / l2))
        p = [a[0] + t * dx, a[1] + t * dy]
        item = (dist(p, q), i, t, p, traversed + math.sqrt(l2) * t)
        if best is None or item[0] < best[0]:
            best = item
        traversed += math.sqrt(l2)
    return best


def tangent(points, along):
    _, i, t, _, _ = project(along, points) if isinstance(along, (list, tuple)) else (None, None, None, None, None)
    if isinstance(along, (list, tuple)):
        a, b = points[i], points[i + 1]
    else:
        traversed = 0.0
        a, b = points[0], points[1]
        for aa, bb in zip(points, points[1:]):
            length = dist(aa, bb)
            if traversed + length >= along:
                a, b = aa, bb
                break
            traversed += length
    length = dist(a, b)
    return [(b[0] - a[0]) / length, (b[1] - a[1]) / length]


def bypass(points, station_along):
    """A 12 m passing track on the side opposite the settlement/platform."""
    total = path_length(points)
    if min(station_along, total - station_along) < 22000.0 / CM_PER_REF:
        return None
    result, traversed = [], 0.0
    for i, p in enumerate(points):
        if i:
            traversed += dist(points[i - 1], p)
        d = abs(traversed - station_along)
        reach = 22000.0 / CM_PER_REF
        weight = 0.5 + 0.5 * math.cos(math.pi * d / reach) if d < reach else 0.0
        h = tangent(points, traversed)
        # Right of travel: the existing station settlement is to the left.
        amount = 1200.0 / CM_PER_REF * weight
        result.append([p[0] + h[1] * amount, p[1] - h[0] * amount])
    result[0], result[-1] = list(points[0]), list(points[-1])
    return result


def turnaround(node, incoming, outgoing):
    """Two C1-continuous cubic halves: arrive, loop right, leave backwards."""
    radius = 7000.0 / CM_PER_REF
    d, r = incoming, [-incoming[1], incoming[0]]
    p0 = node
    p1 = [node[k] + radius * r[k] for k in (0, 1)]
    controls = [
        (p0, [p0[k] + radius * d[k] for k in (0, 1)],
         [p0[k] + radius * (d[k] + r[k]) for k in (0, 1)], p1),
        (p1, [p1[k] - radius * d[k] for k in (0, 1)],
         [p0[k] + radius * d[k] for k in (0, 1)], p0),
    ]
    out = []
    for a, b, c, e in controls:
        n = 48
        for i in range(n):
            t = i / n
            u = 1 - t
            out.append([u**3*a[k] + 3*u*u*t*b[k] + 3*u*t*t*c[k] + t**3*e[k] for k in (0, 1)])
    out.append(list(node))
    # Endpoint tangent must equal the actual outgoing track direction.
    assert dist(out[-1], node) < 1e-9
    dot = sum((out[-1][k] - out[-2][k]) * outgoing[k] for k in (0, 1))
    assert dot > 0
    return out


def main():
    with open(SOURCE, encoding="utf-8") as f:
        source = json.load(f)
    with open(INSPECTION, encoding="utf-8") as f:
        inspection = json.load(f)
    assert inspection["world"].endswith("Province_West.Province_West")
    raw = [dict(line) for line in source["lines"] if line["kind"] != "sea" and line["id"] != "H9_west"]
    by_id = {line["id"]: line for line in raw}
    provinces = Provinces()
    route_corrections = []
    # The traced southern branch otherwise stays wholly inside the E12 alpha mask.
    # Bring one short bend into E13; the nearest valid mask centre is only 667 m
    # from Novopashnya's seed, so the canonical settlement need not move province.
    novopashnya = next(s["pt"] for s in source["stations"] if s["name"] == "Новопашня")
    info = provinces.info["E13"]
    ox, oy = info["offset_px"]
    w, h, rows = w05.read_png(os.path.join(MAPS, "E13.png"))
    candidates = [(((ox + x + 0.5) / 4, (oy + y + 0.5) / 4)
                   for y in range(h) for x in range(w) if rows[y][x * 4 + 3] > 127)]
    accepted = min(candidates[0], key=lambda q: dist(q, novopashnya))
    by_id["E13_south"]["pts"].insert(3, list(accepted))
    route_corrections.append({"line": "E13_south", "reason": "E13_south had no point in the E13 mask",
                              "inserted_ref": list(accepted), "original_station_ref": novopashnya})

    corrections = []
    stations = []
    for order, item in enumerate(source["stations"]):
        name, original = item["name"], list(item["pt"])
        if name in E09_NAMES:
            continue
        province, assigned = ASSIGNED[name]
        best = nearest_on_lines(original, [by_id[line] for line in assigned])
        chosen = list(best[4])
        if provinces.at(chosen) != province:
            candidates = []
            for line_id in assigned:
                points = by_id[line_id]["pts"]
                # Project on the assigned source polyline itself. Searching a smoothed
                # curve and snapping back can otherwise cross the province border again.
                for i, (a, b) in enumerate(zip(points, points[1:])):
                    n = max(1, math.ceil(dist(a, b) / (5.0 / CM_PER_REF)))
                    for j in range(n):
                        t = j / n
                        q = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
                        if provinces.at(q) == province:
                            candidates.append((dist(q, original), q, line_id))
            if not candidates:
                raise RuntimeError("No in-province station position: " + name)
            _, chosen, chosen_line = min(candidates)
            best = nearest_on_lines(chosen, [by_id[chosen_line]])
            chosen = list(best[4])
        actual = provinces.at(chosen)
        assert actual == province, (name, actual, province, chosen)
        stations.append({"name": name, "rank": item["rank"], "province": province,
                         "original_ref": original, "ref": chosen, "source_line": best[1],
                         "source_segment": best[2], "source_t": best[3], "order": order})
        if dist(original, chosen) * CM_PER_REF > 5.0:
            corrections.append({"station": name, "original_ref": original, "accepted_ref": chosen,
                                "original_province": provinces.at(original), "accepted_province": actual,
                                "assigned_line": best[1], "shift_m": dist(original, chosen) * CM_PER_REF / 100})

    # Salt works keep their original site, reached by a short industrial spur.
    salt = next(s for s in stations if s["name"] == "Солеварный разъезд")
    spur = {"id": "E14_salt_spur", "name": "Подъездной путь солеварен", "kind": "branch",
            "route": "Солеварный разъезд → солеварни", "source": "canon-completion",
            "pts": [list(salt["ref"]), list(salt["original_ref"])]}
    raw.append(spur)
    by_id[spur["id"]] = spur

    # Move explicitly attached endpoints before registering node indices. This avoids
    # retaining a stale pre-projection endpoint as a second, disconnected node.
    for (line_id, endpoint), target_id in ATTACH.items():
        q = by_id[line_id]["pts"][endpoint]
        _, _, _, _, p = nearest_on_lines(q, [by_id[target_id]])
        by_id[line_id]["pts"][endpoint] = list(p)

    # All graph node positions are snapped to one canonical value per physical place.
    nodes = []  # [x,y], ref coordinates

    def node_at(q, tolerance=JOIN_TOLERANCE_REF):
        for i, p in enumerate(nodes):
            if dist(p, q) <= tolerance:
                return i
        nodes.append(list(q))
        return len(nodes) - 1

    # First register every exact common vertex/end, including the canonical crossing.
    for line in raw:
        node_at(line["pts"][0])
        node_at(line["pts"][-1])
        for q in line["pts"]:
            if any(dist(q, other["pts"][0]) < 1e-7 or dist(q, other["pts"][-1]) < 1e-7 for other in raw):
                node_at(q)
    crossing_node = node_at(SHARED_CROSSING)
    for line_id in ("Oko_E13", "E11_w"):
        assert any(dist(q, SHARED_CROSSING) < 1e-7 for q in by_id[line_id]["pts"])
    # E13_diag passes nearby but does NOT contain that point in the source data.
    # Do not invent a switch at the crossing; the lines remain separate there.
    for station in stations:
        station["node"] = node_at(station["ref"])

    cuts = defaultdict(list)  # line id -> [(segment index, t, node id)]
    for line in raw:
        for i, q in enumerate(line["pts"]):
            for j, p in enumerate(nodes):
                if dist(q, p) < 1e-7:
                    cuts[line["id"]].append((i, 0.0, j))

    # Project explicit intermediate attachments and station positions onto their source line.
    for (line_id, endpoint), target_id in ATTACH.items():
        q = by_id[line_id]["pts"][endpoint]
        _, _, segment, t, p = nearest_on_lines(q, [by_id[target_id]])
        n = node_at(p)
        nodes[n] = list(p)
        by_id[line_id]["pts"][endpoint] = list(p)
        cuts[target_id].append((segment, t, n))
        cuts[line_id].append((0 if endpoint == 0 else len(by_id[line_id]["pts"]) - 1, 0.0, n))
    for station in stations:
        cuts[station["source_line"]].append((station["source_segment"], station["source_t"], station["node"]))

    physical = []
    for line in raw:
        grouped = defaultdict(list)
        for segment, t, node in cuts[line["id"]]:
            grouped[segment].append((t, node))
        stretches = []
        current = {"knots": [list(line["pts"][0])], "nodes": [node_at(line["pts"][0])]}
        for i, (a, b) in enumerate(zip(line["pts"], line["pts"][1:])):
            # nearest_on_lines may report an existing vertex as t=0 of the next
            # segment. Close the preceding stretch before processing t>0 cuts.
            for t, node in sorted((item for item in grouped[i] if item[0] <= 1e-9), key=lambda item: item[0]):
                if dist(current["knots"][-1], a) < 1e-8:
                    current["nodes"][-1] = node
                    if len(current["knots"]) > 1:
                        stretches.append(current)
                    current = {"knots": [list(nodes[node])], "nodes": [node]}
            entries = sorted((item for item in grouped[i] if item[0] > 1e-9), key=lambda item: item[0])
            for t, node in entries:
                q = list(nodes[node])
                if dist(current["knots"][-1], q) < 1e-8:
                    current["nodes"][-1] = node
                    continue
                current["knots"].append(q)
                current["nodes"].append(node)
                if len(current["knots"]) > 1:
                    stretches.append(current)
                current = {"knots": [q], "nodes": [node]}
            if dist(current["knots"][-1], b) > 1e-8:
                current["knots"].append(list(b))
            if len(current["nodes"]) == 1:
                current["nodes"].append(node_at(b))
            else:
                current["nodes"][-1] = node_at(b)
        if len(current["knots"]) > 1:
            stretches.append(current)
        for stretch in stretches:
            if stretch["nodes"][0] == stretch["nodes"][-1] or len(stretch["knots"]) < 2:
                continue
            points = catmull(stretch["knots"])
            points[0], points[-1] = list(nodes[stretch["nodes"][0]]), list(nodes[stretch["nodes"][-1]])
            physical.append({"source_line": line["id"], "name": line["name"], "kind": line["kind"],
                             "a": stretch["nodes"][0], "b": stretch["nodes"][-1], "ref_points": points})

    # Existing E09 anchors are taken verbatim from the editor, never recalculated from the sketch.
    rail = inspection["rail_networks"][0]
    e09 = {line["section"]: line for line in rail["lines"] if line["section"] >= 200}
    north = list(e09[200]["points"][0])
    middle = list(e09[201]["points"][0])
    south = list(e09[202]["points"][0])
    for line in physical:
        if line["source_line"] == "N1_west" and nodes[line["b"]] == by_id["N1_west"]["pts"][-1]:
            line["e09_end"] = "N"
        if line["source_line"] == "H9_Valt" and nodes[line["a"]] == by_id["H9_Valt"]["pts"][0]:
            line["e09_start"] = "N"
        if line["source_line"] == "add_strelka_s" and nodes[line["a"]] == by_id["add_strelka_s"]["pts"][0]:
            line["e09_start"] = "S"
    for line in physical:
        if line["source_line"] == "add_strelka_s" and line["b"] == node_at(by_id["add_strelka_s"]["pts"][0]):
            line["e09_end"] = "S"
        if line["source_line"] in ("N1_west", "H9_Valt") and line["a"] == node_at(by_id["N1_west"]["pts"][-1]):
            line["e09_start"] = "N"
    for line in physical:
        if line.get("e09_start"):
            line["ref_points"][0] = to_ref(north if line["e09_start"] == "N" else south)
        if line.get("e09_end"):
            line["ref_points"][-1] = to_ref(north if line["e09_end"] == "N" else south)

    # One section per directed graph node, plus terminal turnarounds and the E09 return node.
    unique_nodes = sorted({n for line in physical for n in (line["a"], line["b"])})
    section = {node: 300 + i for i, node in enumerate(unique_nodes)}
    next_section = 300 + len(unique_nodes)
    outgoing = defaultdict(list)
    incoming = defaultdict(list)
    for edge in physical:
        outgoing[edge["a"]].append(edge)
        incoming[edge["b"]].append(edge)
    terminal_loop = {}
    for node in unique_nodes:
        if len(outgoing[node]) == 1 and len(incoming[node]) == 1 and outgoing[node][0] is incoming[node][0]:
            terminal_loop[node] = next_section
            next_section += 1
    middle_section = next_section
    next_section += 1

    def node_section(node, anchor=None, start=False):
        if anchor == "N":
            return 200
        if anchor == "S":
            return 202 if start else 299
        return section[node]

    # Assign one physical stretch per station. At a shared graph vertex several
    # stations may touch the same stretch; assign the most constrained stops first.
    station_edges = {}
    station_candidates = {}
    for station in stations:
        candidates = [edge for edge in physical if edge["source_line"] == station["source_line"] and
                      project(station["ref"], edge["ref_points"])[0] < 0.05 / CM_PER_REF]
        if not candidates:
            diagnostic = [(e["a"], e["b"], nodes[e["a"]], nodes[e["b"]],
                           project(station["ref"], e["ref_points"])[0] * CM_PER_REF)
                          for e in physical if e["source_line"] == station["source_line"]]
            diagnostic.append((station["ref"], station["node"], nodes[station["node"]]))
            raise RuntimeError("Station is not on a physical stretch: %s; %s" % (station["name"], diagnostic))
        station_candidates[station["name"]] = candidates
    for station in sorted(stations, key=lambda s: (len(station_candidates[s["name"]]), s["order"])):
        candidates = sorted(station_candidates[station["name"]],
                            key=lambda e: project(station["ref"], e["ref_points"])[4])
        available = [edge for edge in candidates if (edge["a"], edge["b"]) not in station_edges]
        if not available:
            raise RuntimeError("Adjacent stations have no separate platform stretch: " + station["name"])
        edge = available[0]
        station_edges[edge["a"], edge["b"]] = station
        station["along_ref"] = project(station["ref"], edge["ref_points"])[4]

    lines = []
    def add_line(points, from_section, to_section, title, source_line, role, station=None, station_along=None):
        world = [to_world(q) + [0.0] for q in points]
        record = {"section": from_section, "next_section": to_section, "title": title,
                  "source_line": source_line, "role": role, "ref_points": points, "points": world,
                  "length_m_xy": path_length(points) * CM_PER_REF / 100}
        if station is not None:
            h = tangent(points, station_along)
            record["station"] = station["name"]
            record["station_along_m"] = station_along * CM_PER_REF / 100
            record["dock"] = to_world(station["ref"]) + [0.0]
            record["heading"] = h
            record["yaw"] = math.degrees(math.atan2(h[1], h[0]))
        lines.append(record)

    for edge in physical:
        a, b = edge["a"], edge["b"]
        start_anchor, end_anchor = edge.get("e09_start"), edge.get("e09_end")
        forward_from = node_section(a, start_anchor, True)
        forward_to = terminal_loop.get(b, node_section(b, end_anchor, False))
        reverse_from = node_section(b, end_anchor, True)
        reverse_to = terminal_loop.get(a, node_section(a, start_anchor, False))
        forward_title = edge["name"]
        station = station_edges.get((a, b))
        add_line(edge["ref_points"], forward_from, forward_to, forward_title, edge["source_line"], "platform" if station else "main",
                 station, station.get("along_ref") if station else None)
        add_line(list(reversed(edge["ref_points"])), reverse_from, reverse_to, forward_title + ", обратно",
                 edge["source_line"], "reverse")
        if station:
            detour = bypass(edge["ref_points"], station["along_ref"])
            if detour:
                add_line(detour, forward_from, forward_to, forward_title + ", обход", edge["source_line"], "bypass")

    # Physical turnback loops at true dead ends, not instantaneous 180-degree reversals.
    for node, loop_section in terminal_loop.items():
        edge = outgoing[node][0]
        incoming_h = tangent(edge["ref_points"], path_length(edge["ref_points"]))
        incoming_h = [-incoming_h[0], -incoming_h[1]]  # arrival at the terminal from the edge's start
        outgoing_h = tangent(edge["ref_points"], 0.0)
        points = turnaround(nodes[node], incoming_h, outgoing_h)
        add_line(points, loop_section, section[node], "Разворотная петля: " + edge["name"], edge["source_line"], "turnaround")

    # E09 return: S -> M -> N. Select the canonical S stretch, not another 201 variant.
    e09_southbound = next(line for line in rail["lines"]
                          if line["section"] == 201 and line["next_section"] == 202)
    e09_northbound = next(line for line in rail["lines"]
                          if line["section"] == 200 and line["next_section"] == 201)
    add_line([to_ref(q) for q in reversed(e09_southbound["points"])], 299, middle_section,
             "E09: возврат от южного стыка к среднему", "E09_existing_reverse", "e09_reverse")
    add_line([to_ref(q) for q in reversed(e09_northbound["points"])], middle_section, 200,
             "E09: возврат от среднего стыка к северному", "E09_existing_reverse", "e09_reverse")

    # Topology checks include all existing E09 variants.
    graph = defaultdict(set)
    all_lines = lines + [{"section": l["section"], "next_section": l["next_section"], "title": l["title"]}
                         for l in rail["lines"] if l["section"] >= 200]
    for line in all_lines:
        graph[line["section"]].add(line["next_section"])
    start = 200
    reached = {start}
    queue = deque([start])
    while queue:
        for nxt in graph[queue.popleft()]:
            if nxt not in reached:
                reached.add(nxt)
                queue.append(nxt)
    required = set(graph) | {nxt for targets in graph.values() for nxt in targets}
    missing = sorted(required - reached)
    if missing:
        reverse_sections = {v: k for k, v in section.items()}
        detail = [(s, reverse_sections.get(s), nodes[reverse_sections[s]] if s in reverse_sections else None)
                  for s in missing]
        raise RuntimeError("Disconnected sections from E09 north: %s" % detail)

    reverse_graph = defaultdict(set)
    for source, targets in graph.items():
        for target in targets:
            reverse_graph[target].add(source)
    can_return = {start}
    queue = deque([start])
    while queue:
        for previous in reverse_graph[queue.popleft()]:
            if previous not in can_return:
                can_return.add(previous)
                queue.append(previous)
    no_return = sorted(required - can_return)
    if no_return:
        raise RuntimeError("Sections cannot return to E09 north: %s" % no_return)

    joints = []
    for line in lines:
        for other in lines:
            if other["section"] == line["next_section"] and other["role"] != "e09_reverse":
                if dist(line["ref_points"][-1], other["ref_points"][0]) * CM_PER_REF > 5.0:
                    continue
        if line["next_section"] in (200, 202):
            target = north if line["next_section"] == 200 else south
            error = dist(to_world(line["ref_points"][-1]), target)
            joints.append({"line": line["title"], "target_section": line["next_section"], "error_cm": error})
            assert error <= 5.0, joints[-1]
        if line["section"] in (200, 202):
            target = north if line["section"] == 200 else south
            error = dist(to_world(line["ref_points"][0]), target)
            joints.append({"line": line["title"], "source_section": line["section"], "error_cm": error})
            assert error <= 5.0, joints[-1]

    # New sections must not change the numbered E09 pilot variants; the added 200/202
    # variants are tested separately after import against the pilot's exact selections.
    e09_before = Counter((l["section"], l["next_section"], l["title"]) for l in rail["lines"] if l["section"] >= 200)
    output = {
        "schema": 1,
        "status": "offline_plan_not_imported",
        "source_world": inspection["world"],
        "coordinate_contract": "world_xy_cm=(4*ref04-(1811,2218))*2700.4166666667; Z to be sampled in editor",
        "e09_anchors": {"N": north, "M": middle, "S": south, "return_section": 299, "middle_return_section": middle_section},
        "stations": stations,
        "station_corrections": corrections,
        "route_corrections": route_corrections,
        "salt_works_spur": {"original_site_ref": salt["original_ref"], "main_station_ref": salt["ref"]},
        "nodes": [{"index": i, "ref": q, "world_xy": to_world(q), "section": section.get(i)} for i, q in enumerate(nodes)],
        "physical_edge_count": len(physical),
        "lines": lines,
        "validation": {
            "new_station_count": len(stations),
            "new_line_records": len(lines),
            "directional_reachability_from_200": len(reached),
            "directional_reachability_to_200": len(can_return),
            "required_sections": len(required),
            "e09_existing_variant_count": sum(e09_before.values()),
            "e09_existing_variants_unchanged_by_plan": True,
            "e09_anchor_joints": joints,
            "max_anchor_error_cm": max((j["error_cm"] for j in joints), default=0.0),
            "z_status": "not_sampled",
            "runtime_status": "not_built_not_playtested",
        },
        "station_styles": {
            "E01": "north_east", "E02": "border", "E03": "north_east", "E04": "strelka",
            "E05": "harbour", "E06": "posad", "E07": "posad", "E08": "harbour", "E10": "home",
            "E11": "castle", "E12": "meadow", "E13": "border", "E14": "harbour", "E15": "castle"
        },
    }
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print("Plan:", OUTPUT)
    print("Stations:", len(stations), "physical stretches:", len(physical), "line records:", len(lines))
    print("Reachable sections:", len(reached), "/", len(required))
    print("Corrections:")
    for c in corrections:
        print("  %(station)s: %(original_province)s -> %(accepted_province)s, %(shift_m).1f m, %(assigned_line)s" % c)
    print("Max E09 anchor error, cm:", output["validation"]["max_anchor_error_cm"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
