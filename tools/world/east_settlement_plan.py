#!/usr/bin/env python3
"""Deterministic eastern station-settlement plans; no Unreal or draft population import."""
from __future__ import annotations
import json
import math
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "world"))
import settlements as st  # noqa: E402

READY = os.path.join(ROOT, "HOE", "Saved", "HoeEastFillReady.json")
INSPECTION = os.path.join(ROOT, "HOE", "Saved", "HoeEastFillInspection.json")
OUTPUT = os.path.join(ROOT, "HOE", "Saved", "HoeEastSettlementPlan.json")
RANK = {"B": 0, "A": 2, "C": 3, "H": 4}
YARDS = {"A": 20, "C": 48, "H": 96}
MAIN = {
    "E01": ("depot", "port"), "E02": ("customs", "fort"), "E03": ("customs", "forest"),
    "E04": ("depot", "factory"), "E05": ("depot", "port"), "E06": ("customs", "pilgrim"),
    "E07": ("depot", "grain"), "E08": ("depot", "wine"), "E10": ("customs", "market"),
    "E11": ("customs", "fort"), "E12": ("customs", "farm"), "E13": ("customs", "fort"),
    "E14": ("depot", "salt"), "E15": ("depot", "mine"),
}
VOKZAL = {"north_east": "VokzalNorthEast", "border": "VokzalBorderSmall", "strelka": "VokzalPomorSmall",
          "harbour": "VokzalHarbour", "posad": "VokzalPosad", "home": "VokzalHome", "meadow": "VokzalMeadow", "castle": "VokzalCastle"}


def frame(station):
    x, y, _ = station["dock"]
    hx, hy = station["heading"]
    return (x + hx * 2000 + hy * 545, y + hy * 2000 - hx * 545), math.atan2(hy, hx), -1


def replace_vokzal(p, kind):
    p.items = [(kind if i[0].startswith("Vokzal") else i[0], *i[1:]) for i in p.items]


def station_compact(p, yards, trade, style, production):
    """Station core plus connected quarters; large cities must not become one rail-side ribbon."""
    core = min(8, yards)
    st.station(p, core, trade, style)
    remaining = yards - core
    if remaining:
        quarter_count = 4 if p.rank >= 4 else (2 if p.rank >= 3 else 1)
        houses = p.deck(remaining)
        existing = [i[1] for i in p.items if i[0] not in ("Fence", "LampPost", "Stump")]
        start = max(180.0, max(existing, default=60.0) + 42.0)
        for quarter in range(quarter_count):
            count = remaining // (quarter_count - quarter)
            remaining -= count
            street_v = 62.0 + quarter * 70.0
            left_count = count // 2
            left = p.row(houses[:left_count], start, 1, street_v + 4.6, 1)
            right = p.row(houses[left_count:count], start, 1, street_v - 4.6, -1)
            houses = houses[count:]
            edge = max(left, right)
            p.street([(start - 14.0, 62.0), (start - 14.0, street_v)], 2.8)
            p.street([(start - 14.0, street_v), (edge + 16.0, street_v)], 3.4)
            p.pad([(start - 5.0, street_v), (edge + 5.0, street_v)], 46.0, 28.0)
            # Every quarter has a small square, water and a readable vertical accent.
            square_u = edge + 28.0
            p.add("Well", square_u, street_v + 17.0, 0)
            p.add(("WaterTowerWood", "Chapel", "Barn", "OpenShed")[quarter], square_u, street_v - 19.0, 0)
            p.add("CandleStall", square_u + 10.0, street_v + 10.0, 90)
            p.pad([(square_u, street_v)], 25.0, 22.0)
            p.street([(edge, street_v), (square_u, street_v)], 3.2)
            for u in range(int(start), int(edge) + 1, 24):
                p.lamp(float(u), street_v - 3.8, 90)
    # Rang 3–4 requires a defensible core. Specialized fortress provinces build
    # their own canonical-profile fort in industry() instead of a duplicate.
    if p.rank >= 3 and production != "fort":
        p.add("StarFort", -180.0, 170.0, 0)
        p.pad([(-180.0, 170.0)], 52.0, 24.0)
        p.street([(-150.0, 62.0), (-180.0, 105.0), (-180.0, 134.0)], 3.0)
        p.add("BrickTower", -142.0, 128.0, 0)
    p.clear_doors()
    return p


def industry(p, production):
    """A compact separate yard beyond the station market, away from the tracks."""
    built_u = [i[1] for i in p.items]
    down = 1 if p.wind_local[0] >= 0 else -1
    edge = max(built_u) if down > 0 else min(built_u)
    cx, cy = edge + down * 62.0, 112.0
    # The approach stays on the outer edge and does not cut through house plots.
    p.street([(edge - down * 15, 62), (cx, 62), (cx, 76)], 3.0)
    if production == "fort":
        cx, cy = edge + down * 90.0, 132.0
        p.street([(edge - down * 15, 62), (cx, 62), (cx, 82)], 3.2)
        p.add("StarFort", cx, cy, 0 if down > 0 else 180)
        p.add("OstrogTower", cx - 48, cy - 42, 0)
        p.add("OstrogTower", cx + 48, cy - 42, 0)
        p.add("Warehouse", cx, cy + 52, 90)
        p.pad([(cx, cy)], 67.0, 24.0)
    elif production == "mine":
        p.mine_yard(cx, cy - 10)
    elif production == "forest":
        p.log_yard(cx, cy)
        p.add("Barn", cx + 23, cy + 12, -90)
        p.pad([(cx + 5, cy + 3)], 36.0, 24.0)
    else:
        if production in ("port", "salt"):
            p.add("Warehouse", cx - 13, cy + 8, 90)
            p.add("Barn", cx + 15, cy + 8, 90)
            p.add("TallCrane" if production == "port" else "HandCrane", cx, cy - 13, 0)
            for k in range(10):
                p.add("TarBarrel", cx - 20 + k % 5, cy + 22 + k // 5, 17 * k)
            if production == "port":
                for k in range(3):
                    p.add("NetRack", cx + 12 + 7 * k, cy - 13, 0)
            else:
                for k in range(4):
                    p.add("OreCart", cx - 18 + 8 * k, cy - 24, 0)
        elif production == "factory":
            p.add("EngineShed", cx - 14, cy + 8, 180)
            p.add("Warehouse", cx + 15, cy + 8, 90)
            p.add("SteamTractor", cx, cy - 16, 0)
            for k in range(4):
                p.add("OreCart", cx - 18 + 10 * k, cy - 24, 0)
        elif production in ("grain", "farm"):
            p.add("Barn", cx - 14, cy + 8, 90)
            p.add("Barn", cx + 14, cy + 8, 90)
            p.add("OpenShed", cx, cy - 15, 0)
            p.add("SteamTractor", cx + 24, cy - 15, 30)
            for k in range(7):
                p.add("Haystack", cx - 24 + k * 8, cy + 27, 20 * k)
        elif production == "pilgrim":
            p.add("Hostel", cx - 13, cy + 8, -90)
            p.add("GuestHouse", cx + 14, cy + 8, -90)
            p.add("LicenceDesk", cx, cy - 15, 0)
            p.add("Well", cx + 23, cy - 15, 0)
        elif production == "wine":
            p.add("GuestHouse", cx - 13, cy + 8, -90)
            p.add("Warehouse", cx + 15, cy + 8, 90)
            for k in range(8):
                p.add("Beds", cx - 23 + (k % 4) * 15, cy - 18 - (k // 4) * 12, 0)
        else:
            p.add("Warehouse", cx - 12, cy + 8, 90)
            p.add("OpenShed", cx + 14, cy + 8, 0)
            p.market(cx, cy - 18, 1)
        p.pad([(cx, cy)], 43.0, 24.0)
    p.clear.append(([(cx, cy)], 52.0))
    return p


def halt(p, province, style):
    # Reuse only the neutral/trackside base, then give each canonical halt its own economy.
    base = {"E05": "west", "E02": "border_small", "E15": "border_small"}.get(province, "south")
    st.halt(p, base)
    replace_vokzal(p, VOKZAL[style])
    if province != "E05":
        p.items = [i for i in p.items if i[0] not in ("Izba", "Barn", "Cart", "WaterTowerStone", "SignalBox")]
    if province == "E01":
        p.add("OpenShed", -3, 32, -90)
        p.add("WaterTowerWood", 14, 12, 0)
        p.add("Cart", -60, 29, 20)
    elif province == "E02":
        p.add("LogRamp", 16, 43, 90)
        p.add("OpenShed", -46, 34, -90)
    elif province == "E03":
        p.add("Lookout", 13, 12, 0)
        p.add("SignalBox", -4, 10, -90)
        p.add("Cabin", -47, 33, -90)
    elif province == "E04":
        p.add("StiltHouse", -44, 33, -90)
        p.add("OpenShed", -4, 32, -90)
        for k in range(6):
            p.add("LogPile", -62 + 8 * k, 54, 0)
    elif province == "E06":
        p.add("Hostel", -46, 34, -90)
        p.add("Chapel", 14, 39, -90)
        p.add("LicenceDesk", -27, 13, 0)
    elif province == "E07":
        p.items = [i for i in p.items if i[0] not in ("Barn", "Cart")]
        p.add("Barn", -44, 33, -90)
        p.add("Warehouse", 14, 39, -90)
        p.add("HandCrane", 10, 10, 90)
        for k in range(4):
            p.add("Haystack", -63 + 8 * k, 56, 0)
    elif province == "E08":
        p.add("Hostel", -46, 34, -90)
        p.add("Infirmary", 15, 40, -90)
        p.add("LicenceDesk", -27, 13, 0)
        p.add("Well", 12, 57, 0)
    elif province == "E11":
        p.add("SignalBox", -4, 10, -90)
        p.add("WaterCrane", 11, 8, 0)
        p.add("Cottage", -46, 34, -90)
    elif province == "E13":
        p.add("Barn", -4, 33, -90)
        p.add("LicenceDesk", -27, 13, 0)
        for k in range(5):
            p.add("Beds", -63 + 13 * k, 56, 0)
    elif province == "E14":
        p.items = [i for i in p.items if i[0] not in ("Barn", "Cart")]
        p.add("Warehouse", -44, 33, -90)
        p.add("OpenShed", -4, 33, -90)
        p.add("HandCrane", 10, 10, 90)
        for k in range(10):
            p.add("TarBarrel", -62 + k % 5, 27 + k // 5, 0)
    elif province == "E10":
        p.add("Barn", -45, 34, -90)
        for k in range(4):
            p.add("Beds", -62 + 13 * k, 56, 0)
        p.market(10, 37, 1)
    elif province == "E12":
        p.add("PumpHouse", -4, 34, -90)
        p.add("WaterTowerWood", 15, 12, 0)
        p.add("Barn", -47, 34, -90)
    elif province == "E15":
        p.add("Cells", -47, 34, -90)
        p.add("Infirmary", 25, 48, -90)
    # Extensions around larger B facilities; this never extends toward the rail.
    p.pad([(-68, 38), (24, 38)], 25.0, 25.0)
    p.clear_doors()
    return p


def near_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def intersects(a, b, c, d):
    return cross(a, b, c) * cross(a, b, d) <= 0 and cross(c, d, a) * cross(c, d, b) <= 0


def inside(p, poly):
    return all(cross(poly[k], poly[(k + 1) % 4], p) >= -0.01 for k in range(4)) or all(cross(poly[k], poly[(k + 1) % 4], p) <= 0.01 for k in range(4))


GRID = {}


def index_rails(rails):
    GRID.clear()
    for row in rails:
        _, a, b = row
        for i in range(math.floor(min(a[0], b[0]) / 10000), math.floor(max(a[0], b[0]) / 10000) + 1):
            for j in range(math.floor(min(a[1], b[1]) / 10000), math.floor(max(a[1], b[1]) / 10000) + 1):
                GRID.setdefault((i, j), []).append(row)


def near_rails(x, y, radius):
    found, seen = [], set()
    for i in range(math.floor((x - radius) / 10000), math.floor((x + radius) / 10000) + 1):
        for j in range(math.floor((y - radius) / 10000), math.floor((y + radius) / 10000) + 1):
            for row in GRID.get((i, j), []):
                key = (row[0], id(row[1]), id(row[2]))
                if key not in seen and near_segment((x, y), row[1], row[2]) <= radius:
                    seen.add(key)
                    found.append(row)
    return found


def rail_hits(p, rails):
    hits = []
    for item in p.items:
        kind = item[0]
        if kind not in st.SIZE or kind not in st.BUILT:
            continue
        x, y = p.to_ue(item[1], item[2])
        radius = 100 * math.hypot(*st.SIZE[kind]) + 200
        candidates = near_rails(x, y, radius)
        poly = [p.to_ue(*q) for q in p.corners(item, 1.0)]
        for title, a, b in candidates:
            if min(a[0], b[0]) > max(q[0] for q in poly) or max(a[0], b[0]) < min(q[0] for q in poly) or min(a[1], b[1]) > max(q[1] for q in poly) or max(a[1], b[1]) < min(q[1] for q in poly):
                continue
            if any(inside(a, poly) or inside(b, poly) for _ in [0]) or any(intersects(a, b, poly[k], poly[(k + 1) % 4]) for k in range(4)):
                hits.append({"item": kind, "at": item[1:3], "rail": title})
    return hits


def clear_rail_corridors(p):
    """Remove encroaching props and relocate essential buildings to verified free pads."""
    critical = set(st.HUB_SET) | {"Well", "StarFort", "EngineShed", "Headframe"}
    kept, restore = [], []
    removed = Counter()
    for item in p.items:
        kind = item[0]
        radius = math.hypot(*st.SIZE[kind]) if kind in st.SIZE else (3.0 if kind in ("Fence", "Palisade", "DryWall", "BrickWall", "StoneWall") else 1.5)
        x, y = p.to_ue(item[1], item[2])
        if kind in st.SIZE:
            poly = [p.to_ue(*q) for q in p.corners(item, 1.0)]
            candidates = near_rails(x, y, (radius + 2.0) * 100)
            hit = any(any(inside(a, poly) or inside(b, poly) for _ in [0]) or
                      any(intersects(a, b, poly[k], poly[(k + 1) % 4]) for k in range(4))
                      for _, a, b in candidates)
        else:
            hit = bool(near_rails(x, y, (radius + 3.2) * 100))
        if hit:
            removed[kind] += 1
            if kind.startswith("Vokzal") or kind in critical:
                restore.append(item)
        else:
            kept.append(item)
    p.items = kept
    moved = []
    for item in restore:
        if any(i[0] == item[0] for i in p.items):
            continue
        kind = item[0]
        radius = math.hypot(*st.SIZE[kind]) if kind in st.SIZE else 5.0
        candidates = [(0.0, 90.0)]
        for r in range(20, 381, 20):
            for k in range(24):
                a = 2 * math.pi * k / 24
                candidates.append((-20 + r * math.cos(a), 85 + r * math.sin(a)))
        for u, v in candidates:
            if not p.free(u, v, radius + 3.0):
                continue
            x, y = p.to_ue(u, v)
            if near_rails(x, y, (radius + 5.0) * 100):
                continue
            p.add(kind, u, v, item[3])
            p.pad([(u, v)], radius + 6.0, 20.0)
            moved.append({"kind": kind, "from": item[1:3], "to": [u, v]})
            break
        else:
            raise RuntimeError("%s: no safe site for %s" % (p.code, kind))
    # A large levelling stroke must not flatten a rail embankment or a bridge valley.
    safe_pads = []
    for pts, half, slope in p.pads:
        samples = pts if len(pts) == 1 else [(pts[0][0] + (pts[-1][0] - pts[0][0]) * k / 8,
                                               pts[0][1] + (pts[-1][1] - pts[0][1]) * k / 8) for k in range(9)]
        if any(near_rails(*p.to_ue(*q), half * 100 + 250) for q in samples):
            continue
        safe_pads.append((pts, half, slope))
    p.pads = safe_pads
    for item in p.items:
        if item[0] not in st.BUILT:
            continue
        corners = p.corners(item)
        if any(all(st.segment_distance(q, pts) <= half for q in corners) for pts, half, _ in p.pads):
            continue
        radius = math.hypot(*st.SIZE[item[0]])
        p.pad([(item[1], item[2])], radius + 3.0, 20.0)
    p.rail_adjustments = {"removed": dict(removed), "relocated": moved, "safe_pads": len(p.pads)}


def relocate_e07(p, kind, targets):
    """Deterministic local placement with both footprint and rail-corridor gates."""
    placed = []
    for target in targets:
        old = next((i for i in p.items if i[0] == kind and math.dist(i[1:3], target) < 0.1), None)
        if old is None and kind == "Tavern":
            old = next((i for i in p.items if i[0] == kind), None)
        if old:
            p.items.remove(old)
        radius = math.hypot(*st.SIZE[kind])
        candidates = [target] + [(target[0] + du, target[1] + dv)
                                 for dv in range(-30, 101, 5) for du in range(-160, 161, 5)]
        for u, v in candidates:
            if not p.free(u, v, radius + 1.0):
                continue
            x, y = p.to_ue(u, v)
            if near_rails(x, y, (radius + 6.0) * 100):
                continue
            p.add(kind, u, v, old[3] if old else 90)
            placed.append((u, v))
            p.pad([(u, v)], radius + 3.0, 20.0)
            break
        else:
            raise RuntimeError("No free E07 position for " + kind)
    return placed


def terminal_engineering(p):
    """Local, coherent station terraces for the three canonical northern terminals."""
    if p.code not in {"EF_E01A", "EF_E01B", "EF_E02A", "EF_E02B", "EF_E03A", "EF_E03B"}:
        return
    major = p.code in {"EF_E01A", "EF_E02A", "EF_E03A"}
    if major:
        p.engineering = {"mode": "graded_canonical_city", "station_u": [-110.0, 110.0],
                         "station_v": [0.0, 48.0], "stair_u": -22.5, "stair_v": [],
                         "retaining": False, "level_all_pads_to_dock": True,
                         "level_streets_to_dock": True}
    else:
        p.engineering = {"mode": "retained_canonical_halt", "station_u": [-72.0, 28.0],
                         "station_v": [0.0, 48.0], "stair_u": -22.5, "stair_v": [40.0, 94.0],
                         "approach": {"mode": "serpentine"}}
    if p.code == "EF_E01A":
        replace_vokzal(p, "VokzalHarbour")
        p.engineering["track_u"] = [-132.0, 120.0]
    elif p.code == "EF_E01B":
        p.engineering["track_u"] = [-130.0, 90.0]
    elif p.code == "EF_E03B":
        p.engineering["track_u"] = [-130.0, 45.0]
    ulo, uhi = p.engineering["station_u"]
    vlo, vhi = p.engineering["station_v"]
    p.pads = [pad for pad in p.pads if not all(ulo - 12 <= u <= uhi + 12 and vlo - 2 <= v <= 42 for u, v in pad[0])]
    p.pads.insert(0, ([(ulo, 24.0), (uhi, 24.0)], 24.0, 50.0 if major else 25.0))
    if p.engineering["stair_v"]:
        end = p.engineering["stair_v"][1]
        p.streets.append(([(-22.5, end), (-22.5, end + 14.0)], 2.8))


def e07_engineering(p):
    """Keep the rail datum; put the terminus on a retained local terrace, not a city-wide pad."""
    if p.code == "EF_E07A":
        p.items = [((kind, -52.0, 20.0, -90.0) if kind.startswith("Vokzal") else
                    (kind, -32.0, 34.0, yaw) if kind == "Well" and abs(u + 20) < 0.1 and abs(v - 34) < 0.1 else
                    (kind, u, v, yaw)) for kind, u, v, yaw in p.items]
        tavern = relocate_e07(p, "Tavern", [(-80.0, 115.0)])
        existing_elevators = [i[1:3] for i in p.items if i[0] == "Barn" and 535 < i[1] < 590 and 105 < i[2] < 135]
        third = relocate_e07(p, "Barn", [(606.5, 120.0)])
        p.engineering = {"mode": "retained_station_terrace", "station_u": [-104.0, 104.0],
                         "station_v": [0.0, 48.0], "stair_u": -22.5, "stair_v": [40.0, 94.0],
                         "retaining": False, "elevators": existing_elevators + third, "relocated_tavern": tavern[0]}
    elif p.code == "EF_E07B":
        p.engineering = {"mode": "graded_bridge_wharf", "station_u": [-72.0, 28.0],
                         "station_v": [0.0, 48.0], "stair_u": -22.5, "stair_v": [8.0, 62.0],
                         "retaining": False}
    else:
        return p
    # Replace overlapping generic station pads. Other quarters retain their own terrain levels.
    ulo, uhi = p.engineering["station_u"]
    vlo, vhi = p.engineering["station_v"]
    p.pads = [pad for pad in p.pads if not all(ulo - 12 <= u <= uhi + 12 and vlo - 2 <= v <= 42 for u, v in pad[0])]
    p.pads.insert(0, ([((ulo + uhi) / 2, (vlo + vhi) / 2)], (uhi - ulo) / 2, 1.0))
    # A line along u with a narrow crossfall limits the retained terrace across v.
    p.pads[0] = ([(ulo, 24.0), (uhi, 24.0)], 24.0, 50.0 if not p.engineering.get("retaining", True) else 1.0)
    stair_end = p.engineering["stair_v"][1]
    p.streets.append(([(p.engineering["stair_u"], stair_end), (p.engineering["stair_u"], stair_end + 14.0)], 2.8))
    return p


def export(p):
    return {"code": p.code, "title": p.title, "kind": p.kind, "rank": p.rank, "origin": p.origin,
            "angle": p.angle, "flip": p.flip, "items": p.items, "lamps": p.lamps, "streets": p.streets,
            "pads": p.pads, "clear": p.clear, "gates": p.gates, "links": p.links,
            "rail_adjustments": getattr(p, "rail_adjustments", {}), "engineering": getattr(p, "engineering", {}),
            "counts": dict(Counter(i[0] for i in p.items))}


def main():
    with open(READY, encoding="utf-8") as f:
        ready = json.load(f)
    with open(INSPECTION, encoding="utf-8") as f:
        old = json.load(f)
    rails = [(l["title"], a[:2], b[:2]) for l in ready["lines"] + old["rail_networks"][0]["lines"]
             for a, b in zip(l["points"], l["points"][1:])]
    index_rails(rails)
    plans, issues = [], []
    for index, s in enumerate(ready["stations"]):
        code = "EF_%s%s" % (s["province"], "A" if s["rank"] != "B" else "B")
        origin, angle, flip = frame(s)
        p = st.Plan(code, s["name"], "station" if s["rank"] != "B" else "wayside", RANK[s["rank"]], 8300 + index).place(origin, angle, flip)
        if s["rank"] == "B":
            halt(p, s["province"], ready["station_styles"][s["province"]])
        else:
            trade, production = MAIN[s["province"]]
            station_compact(p, YARDS[s["rank"]], trade, ready["station_styles"][s["province"]], production)
            industry(p, production)
        clear_rail_corridors(p)
        terminal_engineering(p)
        e07_engineering(p)
        bad = p.check()
        collisions = rail_hits(p, rails)
        issues += [code + ": " + q for q in bad]
        issues += [code + ": пересечение с путями: " + str(q) for q in collisions]
        plans.append(export(p))
        print(code, s["name"], "items", len(p.items), "issues", len(bad), "rail_hits", len(collisions))
    report = {"schema": 1, "status": "passed" if not issues else "failed", "source": "HoeEastFillReady.json",
              "draft_population_imported": False, "plan_count": len(plans), "main_settlements": sum(p["rank"] >= 2 for p in plans),
              "halts": sum(p["rank"] == 0 for p in plans), "issues": issues,
              "scope_note": "Existing modular settlement cores and production yards; unique E06/E07/E13 terminals and a complete Valt variant are not claimed.",
              "plans": plans}
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("Issues:", issues[:100])
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
