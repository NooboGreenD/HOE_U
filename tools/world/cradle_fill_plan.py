#!/usr/bin/env python3
"""Archived East helpers. The old cradle_fill_plan writer is disabled."""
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
    raise RuntimeError('Retired East workflow: cradle_fill_plan. Do not regenerate the obsolete Cradle data.')


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
