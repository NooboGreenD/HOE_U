#!/usr/bin/env python3
"""Поселения E09, таможенный остров и паромная линия (docs/41 §6.11). Без движка.

  python tools/world/east_settlements.py [схема.svg]    посчитать, проверить, нарисовать

Образцы Мглистого Поморья (city-pristan-canon, ref-94, 96, 98, 101, bld-crossing-island-fort):
  port       Мглистая Пристань: гавань, кольцевой канал, дома дугами, стена с воротами на восток, звёздный форт у южного мола
  stilts     свайная деревня: кольцо мостков над топью, дома внутри
  customs    таможенный остров: форт, посёлок, маяк и мачта на террасе, внизу причал парома
Остальное собирают образцы запада из settlements.py, дома заменяет dress().
"""
import bisect
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import east  # noqa: E402
import east_terrain as et  # noqa: E402
import settlements as st  # noqa: E402
import west  # noqa: E402
import west_crafts as cr  # noqa: E402
import west_settlements as ws  # noqa: E402
import west_terrain as wt  # noqa: E402

SEA = wt.SEA
R = st.BASIN
CANAL, CANAL_HALF = R + 62.0, 10.0          # ось кольцевого канала и половина его воды, м
WALL = R + 158.0
CUTS, ROADS = (60.0, 120.0), (30.0, 90.0, 150.0)        # лучевые каналы и улицы, градусы от севера к югу через восток
TERRACE = SEA + 1350.0
STATIONS = {"pristan": ("H0", 0), "shlyuz": ("H1", 0), "strelka": ("H2", 8), "most": ("H3", 0)}
CRAFTS = [("SeaSalt", "Соляные чеки", (158, 822)), ("SeaSalt", "Северные чеки", (238, 82)), ("Fish", "Рыбный стан Мглицы", (160, 650)), ("Fish", "Протоковый стан", (110, 215)),
          ("HeatherHoney", "Вересковая пасека", (400, 250)), ("HeatherHoney", "Верхняя пасека", (350, 130)), ("SporeCore", "Грибная топь", (235, 330)), ("SporeCore", "Южные шляпки", (270, 790))]
LAIRS = [(150, 305), (135, 520), (300, 700), (185, 700), (260, 480)]
BOW = 8.0                                   # ось парома от стенки причала, м


def polar(g, r, side=0.0):
    c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
    return r * c - side * s, r * s + side * c


def arc(r, a, b, step=6.0):
    n = max(1, round((b - a) / step))
    return [polar(a + (b - a) * k / n, r) for k in range(n + 1)]


# ---------------------------------------------------------------------------
# Образцы
# ---------------------------------------------------------------------------
def port(p, houses):
    """Оси: начало в середине гавани, u на север, v на восток. Площадки по порядку: город, форт, чаша, каналы, топь у стены."""
    p.pad(arc(R + 82, 2, 178), 86.0, 50.0)
    p.pad([polar(192, R + 46)], 44.0, 30.0)
    p.pad([(0, 0)], R - 4.0, 5.0)
    p.pad(arc(CANAL, 12, 168, 2.5), CANAL_HALF - 1.5, 4.0)
    for g in CUTS:
        p.pad([polar(g, R - 12), polar(g, CANAL)], CANAL_HALF - 1.5, 4.0)
    marsh = polar(128, R + 226)
    p.pad([marsh], 45.0, 12.0)
    p.sunk = 2                              # с этой площадки начинается вода

    def off(g, r, reach):
        return all(abs(g - x) * math.pi / 180 * r > reach for x in CUTS)
    # Стенки гавани и каналов: X к воде.
    n = round(math.pi * R / 12.0)
    for k in range(n):
        g = 180.0 * (k + 0.5) / n
        if off(g, R, CANAL_HALF + 4.5):
            p.add("Quay", *polar(g, R), g + 180)
    for r, turn in ((CANAL - CANAL_HALF, 0), (CANAL + CANAL_HALF, 180)):
        n = round(math.radians(156) * r / 12.0)
        for k in range(n):
            g = 12.0 + 156.0 * (k + 0.5) / n
            if turn or off(g, r, CANAL_HALF + 4.5):
                p.add("Quay", *polar(g, r), g + turn)
    for g in CUTS:
        for k in range(4):
            for s in (-1, 1):
                p.add("Quay", *polar(g, R + 6.5 + 12.6 * k, s * CANAL_HALF), g - 90 * s)
    for g, s in ((12.0, 1), (168.0, -1)):
        for side in (-5.0, 5.0):
            p.add("Quay", *polar(g, CANAL + side), g + 90 * s)
    for a, b in ((-62, 0), (180, 246)):
        n = round(math.radians(b - a) * R / 12.0)
        for k in range(n):
            g = a + (b - a) * (k + 0.5) / n
            p.add("Mole", *polar(g, R + 3), g + 180)
    p.add("Lighthouse", *polar(-60, R + 3), 120)
    # Улицы, мосты.
    for r in (R + 11.5, CANAL + 19.5, R + 122.0, WALL - 6.0):
        p.street(arc(r, 6, 174), 3.2)
    for g in ROADS:
        p.street([polar(g, R + 10), polar(g, WALL - 6)], 3.2)
        p.add("CanalBridge", *polar(g, CANAL), g)
    for g in CUTS:
        p.add("CanalBridge", *polar(g, R + 11.5), g + 90)
    p.street([polar(90, WALL - 8), polar(90, WALL + 20)], 3.4)
    # Краны стоят рядом на северной набережной (ref-94), на южной рыбный ряд и паром.
    for g in (12, 18, 24, 36, 42, 48):
        p.add("TallCrane", *polar(g, R + 4.0), g + 180)
    for g in (76, 104):
        p.add("Crane", *polar(g, R + 5.2), g + 180)
    for k in range(6):
        p.add("Stall", *polar(133.0 + 2.1 * k, R + 4.6), 133.0 + 2.1 * k + 180)
    for g in (154, 158, 162):
        p.add("NetRack", *polar(g, R + 5.5), g + 90)
    for g in (70, 110, 140):
        p.add("Pier", *polar(g, R - 20), g + 180)
        for s in (-1, 1):
            p.add("Boat", *polar(g, R - p.rng.uniform(14, 30), s * 4.6), g + 90 + p.rng.uniform(-8, 8))
    p.add("Ship", *polar(20, R - 12), 110)
    p.add("Ship", *polar(42, R - 12), 132)
    p.add("Ship", *polar(330, 70), -70)
    for k in range(13):
        g = 20.0 + 11.5 * k + p.rng.uniform(-2, 2)
        if min(abs(g - x) for x in ROADS + CUTS) > 3.5:
            p.add("Boat", *polar(g, CANAL + p.rng.choice((-6.2, 6.2))), g + 90)
    # Дома дугами лицом к воде.
    deck = ["BrickHome"] * round(houses * 0.13) + ["BrickShut"] * round(houses * 0.08)
    deck += [p.rng.choice(("CanalHouseA", "CanalHouseA", "CanalHouseB")) for _ in range(houses - len(deck))]
    p.rng.shuffle(deck)

    def spans(front, cuts):
        marks = sorted([(g, 5.0) for g in ROADS] + [(g, CANAL_HALF + 8.5) for g in cuts])
        ends = [8.0] + [q for g, w in marks for q in (g - math.degrees(w / front), g + math.degrees(w / front))] + [172.0]
        return list(zip(ends[0::2], ends[1::2]))
    st.arc_row(p, R + 17.0, spans(R + 17, CUTS), [["Warehouse"], ["Warehouse"], ["Tavern"], ["Store", "RaftOffice"], ["Warehouse"], []], deck, 0.5)
    st.arc_row(p, CANAL + 24.0, spans(CANAL + 24, ()), [["Infirmary"], ["Chapel", "Forge", "Hostel"], ["Tavern", "Store", "Forge"], ["Warehouse"]], deck, 0.5)
    st.arc_row(p, R + 126.0, spans(R + 126, ()), [[], [], [], []], deck, 0.5)
    p.left = len(deck)
    p.add("Well", *polar(90, R + 8.0, 9.0), 0)
    p.add("Contracts", *polar(90, R + 8.0, -8.0), 270)
    for k in range(27):
        g = 9.0 + 6.2 * k
        for r, cuts in ((R + 7.6, CUTS + ROADS), (CANAL + 15.8, ROADS), (R + 118.6, ROADS)):
            if (r < R + 100 or k % 2) and min(abs(g - x) for x in cuts) * math.pi / 180 * r > 13.0 and p.free(*polar(g, r), -0.4):
                p.lamp(*polar(g, r), g + (180 if r < R + 20 else 0))
    # Стена: секции по 6 м, башни, восточные ворота к вокзалу.
    n = round(math.radians(172) * WALL / 5.9)
    for k in range(n):
        g = 4.0 + 172.0 * (k + 0.5) / n
        if abs(g - 90) * math.pi / 180 * WALL > 9.0:
            p.add("BrickWall", *polar(g, WALL), g + 90)
    for g in (4, 25, 47, 68, 112, 133, 155, 176):
        p.add("BrickTower", *polar(g, WALL + 1.0), g)
    p.add("BrickGate", *polar(90, WALL), 90)
    p.gates.append(90)
    p.add("StarFort", *polar(192, R + 46), 100)
    stilts(p, *marsh, 5, 30.0)
    p.span = [(marsh, polar(112, WALL + 14))]
    return p


def stilts(p, u, v, houses, ring=34.0):
    """Кольцо мостков, дома внутри дверью к нему. Настил держит сборка: вода + 1,9 м."""
    n = round(2 * math.pi * ring / 5.7)
    for k in range(n):
        g = 360.0 * k / n
        p.add("Boardwalk", u + ring * math.cos(math.radians(g)), v + ring * math.sin(math.radians(g)), g + 90)
    for k in range(houses):
        g = 360.0 * (k + 0.5) / houses
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        r = ring - 14.2
        p.add("StiltHouse", u + r * c, v + r * s, g)
        p.add("Boardwalk", u + (r + 9.0) * c, v + (r + 9.0) * s, g)
        for j in (-1, 1):
            h = math.radians(g + j * p.rng.uniform(4, 9))
            p.add("Boat", u + (ring + 5.0) * math.cos(h), v + (ring + 5.0) * math.sin(h), g + 90 + p.rng.uniform(-14, 14))


def village(p):
    """Цаплино: свайная деревня охотников, лавка и стойка прямо на мостках."""
    p.pad([(0, 0)], 46.0, 24.0)
    stilts(p, 0.0, 0.0, 8, 34.0)
    for k, what in enumerate(("DeckTavern", "DeckStore", "DeckContracts", "DeckBench")):
        g = 90.0 * k + 2
        p.add(what, 35.2 * math.cos(math.radians(g)), 35.2 * math.sin(math.radians(g)), g + 180)
    for k in range(70):
        a, r = p.rng.uniform(0, 360), p.rng.uniform(47, 62)
        p.add("Reeds", *polar(a, r), a)
    p.clear.append(([(0, 0)], 46.0))
    return p


def customs(p):
    """Оси: u вдоль цепи на восток, v на юг. Площадки: терраса, форт, спуск, причал, вода у причала."""
    p.pad([(-70, -30), (190, -30)], 78.0, 40.0)
    p.pad([(-225, -10)], 50.0, 45.0)
    ramp = [(40, 30), (60, 80), (40, 125), (0, 160), (-10, 196)]
    p.pad(ramp, 6.0, 14.0)
    p.pad([(-62, 206), (62, 206)], 17.0, 14.0)
    p.pad([(-95, 277), (95, 277)], 45.0, 7.0)
    for k in range(13):
        p.add("Quay", -72.0 + 12.0 * k, 229.0, 90)
    p.street([(-60, 218), (60, 218)], 3.0)
    p.street(ramp, 2.6)
    p.street([(40, 30), (30, -30)], 2.8)
    p.street([(-168, -30), (200, -30)], 3.4)
    p.add("StarFort", -225.0, -10.0, 0)
    p.add("Store", -70.0, -48.0, 90)
    p.add("Tavern", -22.0, -50.0, 90)
    p.add("Infirmary", 26.0, -48.0, 90)
    p.add("Chapel", 70.0, -50.0, 90)
    p.add("Forge", 110.0, -46.0, 90)
    for k, kind in enumerate(("BrickHome", "CanalHouseB", "BrickShut", "CanalHouseA")):
        p.add(kind, -110.0 + 25.0 * k, -14.0, -90)
    for k, kind in enumerate(("CanalHouseA", "BrickHome", "CanalHouseB", "CanalHouseA", "BrickShut")):
        p.add(kind, 66.0 + 20.0 * k, -14.0, -90)
    p.add("Well", 5.0, -20.0, 0)
    p.add("Contracts", -3.0, -23.0, -90)
    p.add("Lighthouse", 205.0, 0.0, 180)
    # Здесь же, (160, -70), причальная мачта: её ставит build_airways.py.
    p.add("Warehouse", -38.0, 203.0, 90)
    p.add("TollBooth", 14.0, 208.0, 90)
    p.add("Barrier", -8.0, 190.0, 0)
    p.add("Crane", 52.0, 223.0, 90)
    for k in range(3):
        p.add("VeinCrates", 30.0 + 5.0 * k, 205.0, 20 * k)
    for u in (-56, -20, 4, 60):
        p.lamp(u, 213.5, 90)
    for k in range(9):
        p.lamp(-130.0 + 40.0 * k, -25.2, -90)
    for s in (-1, 1):
        p.add("Banner", 14.0 + 5.5 * s, 200.0, 0)
    for k in range(26):                     # Жилы под водой у берега (ref-101)
        p.add("VeinRun", p.rng.uniform(-80, 90), p.rng.uniform(296, 330), p.rng.uniform(0, 360))
    return p


def beacon(p):
    """Малый остров цепи: маяк и сторожка на вершине."""
    p.pad([(0, 0)], 17.0, 40.0)
    p.add("Lighthouse", 0.0, -5.0, 90)
    p.add("ReedCot", 4.0, 9.0, 180)
    p.add("Brazier", -8.0, 5.0, 0)
    return p


def isle_chapel(p):
    p.pad([(0, 0)], 27.0, 16.0)
    p.add("Chapel", 0.0, -4.0, 90)
    for s in (-1, 1):
        p.add("Brazier", 5.0 * s, 13.0, 0)
        p.lamps.append((5.0 * s, 13.0, 1.6))
    return p


def lair(p):
    """Провалившийся дом охотника: Жилы, обломки, твари (ref-96)."""
    p.pad([(0, 0)], 15.0, 16.0)
    p.add("RuinHouse", 0.0, 0.0, 0)
    p.add("VeinRoots", 6.0, 6.0, 0)
    p.add("Debris", 8.0, -3.0, 40)
    p.add("BrassNode", -7.0, -6.5, 0)
    p.add("BrassNode", 3.0, -9.5, 60)
    for k in range(3):
        p.add("Foe", *polar(120 * k + 20, 13.0), 0)
    return p


def dress(p):
    """Посёлки Поморья: кирпич и тростник вместо сруба, торф вместо дров."""
    swap = {"Izba": "BrickHome", "IzbaShut": "BrickShut", "Cabin": "ReedCot", "LogPile": "PeatStack", "PlankStack": "PeatStack"}
    p.items = [(swap.get(k, k), u, v, yaw) for k, u, v, yaw in p.items if k != "Stump"]
    return p


# ---------------------------------------------------------------------------
# Места
# ---------------------------------------------------------------------------
def walk(p, a, b, hold=()):
    """Мостки от a до b секциями по 6 м. У точек hold настил не спускается к земле."""
    n = max(2, round(math.dist(a, b) / 600.0))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    p.deck_line += [(a[0] + (b[0] - a[0]) * (k + 0.5) / n, a[1] + (b[1] - a[1]) * (k + 0.5) / n, yaw) for k in range(n)]
    p.level_ends = getattr(p, "level_ends", []) + list(hold)


def spot(t, near, make, x, y, reach=60000.0, gap=3500.0):
    """Ближе к (x, y), где ровно, сухо и не на дороге."""
    best = None
    for i in range(90):
        a, r = i * 2.4, reach * math.sqrt(i / 90)
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        if t.coast(*t.p.to_map(px, py)) * t.p.cm < 7000 or t._near_rail(px, py)[0] < 7000 or t._near_river(px, py)[0] < 5500 or near(px, py)[0] < gap:
            continue
        zs = [t.ground(px + f * 2000 * math.cos(b), py + f * 2000 * math.sin(b)) for f in (0.5, 1) for b in (k * math.pi / 4 for k in range(8))]
        score = max(zs) - min(zs) + 3 * max(0.0, SEA + 120 - min(zs)) + r * 0.004
        if best is None or score < best[0]:
            best = score, px, py
    return make((best[1], best[2]))


def crossings(t):
    """Мост там, где дорога пересекает реку или протоку."""
    p = st.Plan("EB", "Мосты Поморья", "bridges", 0, 1300).place((0.0, 0.0), 0.0)
    for road in t.roads:
        for line, half in zip(t.rivers, t.river_half):
            for a, b in zip(road, road[1:]):
                for c, d in zip(line, line[1:]):
                    den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
                    if abs(den) < 1:
                        continue
                    k = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
                    m = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
                    if 0 <= k < 1 and 0 <= m < 1:
                        n = math.dist(a, b)
                        h = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
                        x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
                        skew = abs(h[0] * (d[1] - c[1]) - h[1] * (d[0] - c[0])) / math.dist(c[:2], d[:2])
                        out = (half + 2200) / max(0.45, skew)
                        walk(p, (x - h[0] * out, y - h[1] * out), (x + h[0] * out, y + h[1] * out))
                        p.count = getattr(p, "count", 0) + 1
    return p


def build(t):
    near = wt.Nearest([[(x, y, 0.0) for x, y in r] for r in t.roads], 60000.0)

    def at(q):
        return t.p.to_ue(*east.moved(q))

    def new(code, title, kind, rank, seed):
        p = st.Plan(code, title, kind, rank, seed)
        p.water = SEA
        return p
    city = port(new("P0", "Мглистая Пристань", "port", 4, 1201).place(at(east.HARBOUR), -math.pi / 2), 112)
    for a, b in city.span:
        ua, ub = city.to_ue(*a), city.to_ue(*b)
        n = math.dist(ua, ub)
        edge = tuple(p + (q - p) * 3600 / n for p, q in zip(ua, ub))
        walk(city, edge, ub, [edge])
    city.links.append([city.to_ue(*polar(90, WALL + 18)), t.roads[0][0]])
    plans = [city]
    for k, (name, (code, yards)) in enumerate(STATIONS.items()):
        s = t.network.stations[name]
        p = new(code, s["title"], "station" if yards else "halt", 2 if yards else 0, 1210 + k).place(*ws.hub_frame(s))
        plans.append(dress(st.station(p, yards, "depot", name) if yards else st.halt(p, name)))
        x, y = p.to_ue(-20, 62 if yards else 34)
        q = min((q for r in t.roads for q in r), key=lambda q: math.dist(q, (x, y)))
        p.links.append([(x, y), q])
    x, y = at((205, 255))
    p = village(new("V1", "Цаплино", "stilts", 0, 1220).place((x, y), 0.0))
    for end in (at((206, 274)), at((214, 262)), at((203, 244))):
        n = math.dist(end, (x, y))
        edge = (x + (end[0] - x) * 3600 / n, y + (end[1] - y) * 3600 / n)
        walk(p, edge, end, [edge])
    plans.append(p)
    x, y = at((318, 520))
    plans.append(dress(ws.best_ring(t, near, lambda: new("V2", "Валки", "ring", 2, 1221), 13, x, y, "hay")))
    x, y = at((225, 732))
    plans.append(dress(ws.best_ring(t, near, lambda: new("V3", "Торфяные Гати", "ring", 1, 1222), 7, x, y, "tar")))
    for code, title, q, seed in (("V4", "Мглицкое Устье", (112, 682), 1223), ("V5", "Соляной Затон", (148, 796), 1224)):
        px, py, gx, gy = ws.sea_shore(t, *at(q))
        p = dress(st.fishers(new(code, title, "fishers", 1, seed).place((px, py), ws.frame(gx, gy))))
        tail = p.to_ue(0, 74)
        p.links.append([tail, min((q for r in t.roads for q in r), key=lambda q: math.dist(q, tail))])
        plans.append(p)
    # Молельня на острове озера Оттиск и мостки к ней.
    x, y = at(east.LAKE[:2])
    end = at((243, 540))
    n = math.dist(end, (x, y))
    h = ((end[0] - x) / n, (end[1] - y) / n)
    p = isle_chapel(new("V6", "Молельня Оттиска", "chapel", 0, 1225).place((x, y), ws.frame(*h)))
    shore = (x + h[0] * 29000, y + h[1] * 29000)
    walk(p, (x + h[0] * 4200, y + h[1] * 4200), shore)
    p.links.append([shore, end])
    plans.append(p)
    for k, (raw, title, q) in enumerate(CRAFTS):
        p = spot(t, near, lambda o, k=k, raw=raw, title=title: cr.craft(new("Q%02d" % (k + 80), title, "craft", 0, 1230 + k).place(o, ws.to_road(t, *o)), raw), *at(q))
        p.province = east.CODE
        plans.append(p)
    for k, q in enumerate(LAIRS):
        plans.append(spot(t, near, lambda o, k=k: lair(new("J%02d" % (k + 80), "Провалившийся дом", "lair", 0, 1250 + k).place(o, 0.7 * k)), *at(q)))
    k = 0
    for road in t.roads:                    # придорожные места: на каждой длинной дороге по одному-два
        for i in range(60, len(road) - 30, 90):
            a, b = road[i - 1], road[i + 1]
            n = math.dist(a, b)
            for s in (-1, 1):
                o = (road[i][0] - s * (b[1] - a[1]) / n * 2100, road[i][1] + s * (b[0] - a[0]) / n * 2100)
                if all(math.dist(o, p.origin) > 50000 for p in plans) and t._near_river(*o)[0] > 5000 and t._near_rail(*o)[0] > 6000 and t.ground(*o) > SEA + 40 and \
                        t.coast(*t.p.to_map(*o)) * t.p.cm > 6000:
                    k += 1
                    plans.append(dress(cr.wayside(new("Z%02d" % (k + 80), "Придорожное место", "wayside", 0, 1270 + k).place(o, ws.to_road(t, *o)), cr.WAYSIDE[k % 6])))
                    break
    plans.append(crossings(t))
    for p in plans:
        level(t, p.clear_doors())
    return plans


def build_isles(t):
    out = []
    for k, (name, x, y, *_) in enumerate(t.isles):
        p = st.Plan("T%d" % k, name, "customs" if "Таможенный" in name else "beacon", 2 if "Таможенный" in name else 0, 1280 + k).place((x, y), t.angle)
        p.water = SEA
        out.append((customs if p.rank else beacon)(p))
        level(t, p.clear_doors())
    return out


def level(t, p):
    p.levels = []
    rail = t._near_rail(*p.to_ue(-20, -5.45))[1] if p.kind in ("station", "halt") else None
    for n, (pts, half, _) in enumerate(p.pads):
        u, v = (sum(q[k] for q in pts) / len(pts) for k in (0, 1))
        zs = [t.ground(*p.to_ue(u + r * half * math.cos(k), v + r * half * math.sin(k))) for k in range(6) for r in (0.3, 0.8)]
        z = max(sum(zs) / len(zs), SEA + (150.0 if p.kind in ("fishers", "lair") else 200.0))
        p.levels.append(rail if rail is not None and n == 0 else z)
    if p.kind == "port":
        p.levels = [SEA + 330.0, SEA + 420.0, SEA - 700.0, SEA - 520.0, SEA - 520.0, SEA - 520.0, SEA - 160.0]
    elif p.kind == "stilts":
        p.levels = [SEA - 170.0]
    elif p.kind == "chapel":
        p.levels = [SEA + 400.0]
    elif p.kind == "customs":
        p.levels = [TERRACE, TERRACE + 120.0, [TERRACE, TERRACE - 260.0, TERRACE - 560.0, SEA + 460.0, SEA + 330.0], SEA + 330.0, SEA - 700.0]


# ---------------------------------------------------------------------------
# Паром: две линии с пересадкой на острове, на западной четыре судна, на восточной два. Ходят по часам мира (AHoeFerry).
# Минуты здесь мировые, одна идёт 5 секунд: западный рейс 70 минут игрока в пути, восточный 30, у причала 10.
# Судно западной линии отходит раз в 960, восточной раз в 480 (AHoeFerry::GetSlotMinutes), вторая западная пара на 480 позже первой: у острова линии всегда сходятся.
# ---------------------------------------------------------------------------
FERRY = dict(sail=(840.0, 360.0), dock=120.0, key=0.4)         # ход по линиям, стоянка, шаг записи пути
SHIPS = (("Мгла", "Вереск", "Прибой", "Бакен"), ("Чайка", "Поморка"))   # суда по линиям с запада на восток; в каноне есть только «Мгла» и «Вереск», остальные имена предложены
SLOW = 6.0                                  # малый ход у причала, м/с
TURN = 6.0                                  # поворот на ходу, градусов в секунду
LANE = 110.0                                # расхождение встречных судов: сдвиг каждого вправо от оси, м
BERTH, BOOTH = 206.0, 199.5                 # места судна и кассы на моле, градусы
MAP_GAP = 3.9                               # от кассы до карты паромов, м
SHORE_KM = 2.0                              # дальше от берега открытое море
ISLE_U = (-40.0, 40.0)                      # причалы острова: западная линия и восточная; середина судна


def smooth_way(pts):
    """Срезать углы (Чайкин): сплайн с длинным плечом рядом с коротким выносит путь на берег."""
    for _ in range(5):
        pts = pts[:1] + [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for a, b in zip(pts, pts[1:]) for f in (0.25, 0.75)] + pts[-1:]
    out = pts[:1]
    for q in pts[1:-1]:
        if math.dist(q, out[-1]) > 300 and math.dist(q, pts[-1]) > 300:
            out.append(q)
    return out + pts[-1:]


def west_harbour():
    return st.Plan("L1", "Полукружье", "harbour", 3, 0).place(east.Province().to_ue(*ws.HARBOUR[2]), 0.0, -1)


def ferry_ways(city, isle):
    """Оси пути: Полукружье - остров, остров - Пристань."""
    to, half, px = isle.to_ue, west_harbour(), east.Province().to_ue

    def berth(plan):
        g = BERTH
        return [plan.to_ue(*polar(g, R - BOW)), plan.to_ue(*polar(g + 10, R - BOW - 3)), plan.to_ue(*polar(g + 24, R - 32)), plan.to_ue(*polar(g + 46, R - 56))]
    quay = 229 + BOW
    a = berth(half) + [half.to_ue(8, -R - 60), half.to_ue(30, -R - 900), px(345, 905), px(520, 940), px(800, 945), px(1060, 920), px(1260, 800), px(1390, 500), px(1470, 100), px(1540, -300),
                       to(-340, 560), to(-190, 400), to(-150, 290), to(-95, quay), to(ISLE_U[0], quay)]
    b = berth(city) + [city.to_ue(8, -R - 60), city.to_ue(30, -R - 700), px(1960, -190), px(1800, -330), to(420, 620), to(230, 420), to(150, 290), to(95, quay), to(ISLE_U[1], quay)]
    return smooth_way(a), smooth_way(b)[::-1]


def shores():
    """Расстояние до берега любого материка, в пикселях карты: больше нуля на суше."""
    lands = []
    for kind, province in ((wt.Terrain, west.Province()), (et.Terrain, east.Province())):
        s = type("Shape", (kind,), {"__init__": lambda self: None})()
        s.p = province
        s._coast()
        lands.append(s)
    return lambda px, py: max(s.coast(px, py) - math.hypot(max(s.x0 - px, 0, px - s.x0 - s.w), max(s.y0 - py, 0, py - s.y0 - s.h)) for s in lands)


def open_sea(city, isle):
    """Точки паромной линии через 500 м, где до материков дальше SHORE_KM, а до острова 2 км: здесь карта показывает только очертания."""
    coast, p, out = shores(), east.Province(), []
    for way in ferry_ways(city, isle):
        run = 0.0
        for a, b in zip(way, way[1:]):
            seg = math.dist(a, b)
            while run < seg:
                q = (a[0] + (b[0] - a[0]) * run / seg, a[1] + (b[1] - a[1]) * run / seg)
                if coast(*p.to_map(*q)) * p.cm < -SHORE_KM * 1e5 and math.dist(q, isle.origin) > 200000:
                    out.append(q)
                run += 50000.0
            run -= seg
    return out


def ferry_booths(city, isle):
    """Кассы и карты у них: (линия, восточный ли конец, место кассы, угол, место карты). Лицом к судну, карта с той стороны, где нет трапа."""
    half, rows = west_harbour(), []
    for line, east_end, plan in ((0, False, half), (0, True, None), (1, False, None), (1, True, city)):
        if plan:
            at, yaw = plan.to_ue(*polar(BOOTH, R + 4.0)), plan.yaw(BOOTH + 180)
            board = plan.to_ue(*polar(BOOTH + math.degrees(MAP_GAP / (R + 4.0)), R + 4.0))
        else:
            u = ISLE_U[line]
            at, yaw = isle.to_ue(u, 224.0), isle.yaw(90)
            board = isle.to_ue(u + (MAP_GAP if line else -MAP_GAP), 224.0)
        rows.append((line, east_end, at, yaw, board))
    return rows


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ferry_leg(way, minutes):
    """Путь одного перехода: точки (x, y, курс) через FERRY["key"] минут. Судно отходит кормой и разворачивается в гавани."""
    run = [0.0]
    for a, b in zip(way, way[1:]):
        run.append(run[-1] + math.dist(a, b) / 100)
    total, seconds = run[-1], minutes * 5.0

    def axis(s):
        s = min(max(s, 0.0), total)
        lo = min(max(bisect.bisect_right(run, s) - 1, 0), len(run) - 2)
        f = (s - run[lo]) / (run[lo + 1] - run[lo])
        return way[lo][0] + (way[lo + 1][0] - way[lo][0]) * f, way[lo][1] + (way[lo + 1][1] - way[lo][1]) * f

    def heading(s, reach=12.0):
        a, b = axis(s - reach), axis(s + reach)
        n = math.dist(a, b)
        return (b[0] - a[0]) / n, (b[1] - a[1]) / n

    def place(s):
        side = LANE * 100 * min(ease((s - 400) / 700), ease((total - s - 400) / 700))
        (x, y), h = axis(s), heading(s, 60.0 if side else 12.0)
        return x - h[1] * side, y + h[0] * side

    # На дуге ход такой, чтобы палуба поворачивала не быстрее TURN; перед дугой сбавляет заранее.
    turns = [heading(5.0 * i, 25.0) for i in range(int(total / 5) + 2)]
    caps = [math.radians(TURN) * 5.0 / max(1e-5, abs(math.asin(max(-1.0, min(1.0, a[0] * b[1] - a[1] * b[0]))))) for a, b in zip(turns, turns[1:])]
    for order in (range(1, len(caps)), range(len(caps) - 2, -1, -1)):
        back = -1 if order.step > 0 else 1
        for i in order:
            caps[i] = min(caps[i], caps[i + back] + 0.5)

    def speed(s, top):
        v = min(top, max(SLOW, caps[min(int(s / 5), len(caps) - 1)]))
        for d in (s, total - s):
            v = min(v, SLOW + (top - SLOW) * max(0.0, d - 260.0) / 1500.0, math.sqrt(0.5 * d + 0.01) if d < 80 else top)
        return v

    def trip(top):
        s, t, out = 0.0, 0.0, [(0.0, 0.0)]
        while total - s > 1e-6:
            ds = min(0.5 if min(s, total - s) < 60 else 5.0, total - s)
            t += ds / speed(s + ds / 2, top)
            s += ds
            out.append((t, s))
        return out
    lo, hi = SLOW, 400.0
    for _ in range(26):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if trip(mid)[-1][0] > seconds else (lo, mid)
    line = trip(hi)
    times = [q[0] for q in line]
    n, keys, yaw = round(minutes / FERRY["key"]), [], None
    a, b = heading(70.0), heading(240.0)        # разворот против изгиба пути: вместе они кружили бы палубу вдвое быстрее
    spin = 180.0 if a[0] * b[1] - a[1] * b[0] > 0 else -180.0
    for k in range(n + 1):
        t = times[-1] * k / n
        i = min(max(bisect.bisect_right(times, t) - 1, 0), len(line) - 2)
        s = line[i][1] + (line[i + 1][1] - line[i][1]) * (t - times[i]) / (times[i + 1] - times[i])
        if 12.0 < s < total - 12.0:
            a, b = place(s - 10.0), place(s + 10.0)
        else:                               # у стенки курс вдоль неё
            a, b = (axis(0), axis(12.0)) if s <= 12.0 else (axis(total - 12.0), axis(total))
        turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        turn += spin * (1 - ease((s - 70.0) / 170.0))
        yaw = turn if yaw is None else yaw + (turn - yaw + 180.0) % 360.0 - 180.0
        keys.append((*place(s), yaw))
    return keys, hi


def ferry_keys(city, isle):
    """По линиям: (путь на восток, путь на запад), и полный ход на каждом, м/с."""
    out, tops = [], []
    for way, minutes in zip(ferry_ways(city, isle), FERRY["sail"]):
        (there, v0), (back, v1) = ferry_leg(way, minutes), ferry_leg(way[::-1], minutes)
        out.append((there, back))
        tops.append((v0, v1))
    return out, tops


# ---------------------------------------------------------------------------
# Проверка
# ---------------------------------------------------------------------------
LOOSE = ("WaterCrane", "Boat", "Jetty", "Reeds", "LampPost", "Barrier", "Pier", "Ship", "Mole", "Quay", "VeinRun", "Boardwalk", "StiltHouse")


def check(t, plans):
    bad = []
    for p in plans:
        bad += ["%s: %s" % (p.code, b) for b in p.check()] if p.kind not in ("bridges", "lair", "stilts", "wayside") else []
        for kind, u, v, _ in p.items:
            x, y = p.to_ue(u, v)
            if kind in LOOSE:
                continue
            if t._near_rail(x, y)[0] < 900:
                bad.append("%s: %s на рельсах (%.0f, %.0f)" % (p.code, kind, u, v))
            if t._near_river(x, y)[0] < 1500:
                bad.append("%s: %s в реке (%.0f, %.0f)" % (p.code, kind, u, v))
            if p.kind not in ("port", "customs", "fishers", "beacon") and t.coast(*t.p.to_map(x, y)) * t.p.cm < 2000:
                bad.append("%s: %s у моря (%.0f, %.0f)" % (p.code, kind, u, v))
        if not t.grid.holds(*p.origin, 20000) and p.kind != "bridges":
            bad.append(p.code + " у края земли")
    for n, a in enumerate(plans):
        for b in plans[n + 1:]:
            if "bridges" not in (a.kind, b.kind) and math.dist(a.origin, b.origin) < 40000:
                bad.append("%s и %s слишком близко: %.0f м" % (a.code, b.code, math.dist(a.origin, b.origin) / 100))
    return bad


HULL = ((2300, 0), (-2300, 370), (-2300, -370), (900, 430), (900, -430), (-540, 690), (-540, -690), (-900, 690), (-900, -690))


def check_ferries(lands, rocks, city, isle, lines):
    """Суда не идут по суше, не задевают стенок и друг друга, рейсы сходятся у причалов."""
    bad, harbours = [], (city, west_harbour())
    ends = [way[k] for pair in lines for way in pair for k in (0, -1)]
    for line, pair in enumerate(lines):
        for name, way in zip(("%d на восток" % line, "%d на запад" % line), pair):
            for k, (x, y, yaw) in enumerate(way):
                c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                for plan in (*harbours, isle):
                    if math.dist((x, y), plan.origin) > (90000 if plan is isle else 30000):
                        continue
                    for u, v in HULL:
                        hx, hy = x + u * c - v * s, y + u * s + v * c
                        dx, dy = (hx - plan.origin[0]) / 100, (hy - plan.origin[1]) / 100
                        pu, pv = dx * math.cos(plan.angle) + dy * math.sin(plan.angle), plan.flip * (dy * math.cos(plan.angle) - dx * math.sin(plan.angle))
                        if plan is isle:            # вода у причала вырезана площадкой, дальше естественный берег
                            dug = pv > 229.5 and math.hypot(pu - min(95, max(-95, pu)), pv - 277) < 47.5
                            if not dug and rocks.coast(*rocks.p.to_map(hx, hy)) * rocks.p.cm > -400:
                                bad.append("паром %s у острова на мели: минута %.1f, (%.0f, %.0f)" % (name, k * FERRY["key"], pu, pv))
                            continue
                        g = math.degrees(math.atan2(pv, pu))
                        if math.hypot(pu, pv) > R - 0.3 and not -116.0 < g < -60.0 and math.hypot(pu, pv) < R + 25:
                            bad.append("паром %s задевает стенку %s: минута %.1f" % (name, plan.code, k * FERRY["key"]))
                if min(math.dist((x, y), q[:2]) for q in ends) < 22000:      # у причалов вода вырезана площадками
                    continue
                for t in lands:
                    if t.coast(*t.p.to_map(x, y)) * t.p.cm > -1500 and getattr(t, "inside", lambda *_: True)(x, y):
                        bad.append("паром %s задевает берег у (%.0f, %.0f)" % (name, *t.p.to_map(x, y)))
                        break
        for a, b in ((pair[0][0], pair[1][-1]), (pair[0][-1], pair[1][0])):
            if math.dist(a[:2], b[:2]) > 5 or abs((a[2] - b[2] + 180) % 360 - 180) > 0.5:
                bad.append("рейсы линии %d не сходятся у причала: %.0f см, %.1f градуса" % (line, math.dist(a[:2], b[:2]), (a[2] - b[2] + 180) % 360 - 180))
    # Полный круг: западное судно туда и обратно, восточное дважды.
    wait = round(FERRY["dock"] / FERRY["key"])
    (a, b), (c, d) = [[way + way[-1:] * (wait - 1) for way in pair] for pair in lines]
    half = len(a) // 2
    late = [w[half:] + w[:half] for w in (a + b, b + a)]
    ways = [a + b, b + a, *late, (c + d) * 2, (d + c) * 2]
    if len({len(w) for w in ways}) > 1:
        bad.append("рейсы линий не кратны друг другу")
    gap = min((math.dist(p[k][:2], q[k][:2]) / 100, k * FERRY["key"]) for n, p in enumerate(ways) for q in ways[n + 1:] for k in range(min(len(p), len(q))))
    if gap[0] < 70:
        bad.append("паромы сходятся на %.0f м" % gap[0])
    return bad, gap


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    land, rocks = et.Terrain(), et.Isles()
    land.inside, rocks.inside = land.grid.holds, rocks.grid.holds
    own, far = build(land), build_isles(rocks)
    for s in own + far:
        print("%s «%s» %s, домов %d, предметов %d, мостков %d, площадки %s" % (s.code, s.title, s.kind, len(s.houses()), len(s.items), len(s.deck_line),
                                                                           [round((z - SEA) / 100, 1) for z in s.levels if not isinstance(z, list)]))
    print("мостов через реки %d, не поместилось домов Пристани %d" % (own[-1].count, own[0].left))
    keys, tops = ferry_keys(own[0], far[2])
    for way, what in zip(ferry_ways(own[0], far[2]), ("Полукружье - остров", "остров - Пристань")):
        print("паром %s: %.1f км" % (what, sum(math.dist(a, b) for a, b in zip(way, way[1:])) / 1e5))
    shape = wt.Terrain()
    shape.inside = lambda x, y: shape.p.to_map(x, y)[0] < 1245
    wrong, gap = check_ferries([land, rocks, shape], rocks, own[0], far[2], keys)
    print("полный ход %s м/с, ближе всего суда сходятся на %.0f м в минуту %.1f" % ([round(v) for pair in tops for v in pair], *gap))
    problems = check(land, own) + check(rocks, far) + wrong
    if len(sys.argv) > 1:
        st.draw_svg(own + far, sys.argv[1])
    print("\n".join(problems) or "правило соблюдено")
    sys.exit(bool(problems))
