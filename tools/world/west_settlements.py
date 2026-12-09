#!/usr/bin/env python3
"""Поселения запада: какой образец из settlements.py стоит в каком месте карты (docs/41 §5.4, §6.3).

  python tools/world/west_settlements.py            посчитать и проверить
  python tools/world/west_settlements.py out.svg    вдобавок нарисовать планы

Названия рабочие: в каноне их пока нет. Число домов на карте умножается на два, как в игре.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import province_w05 as w05  # noqa: E402
import settlements as st  # noqa: E402
import west  # noqa: E402
import west_crafts as cr  # noqa: E402
import west_terrain as wt  # noqa: E402

TITLES = {"S1": "Смольный Двор", "S2": "Малые Печи", "S3": "Двудворье", "S4": "Сплавная", "S5": "Дальний Хутор", "S6": "Угольная Слобода"}
# Станция -> код, число дворов, промысел. Без дворов это полустанок. S3 стоит на своей станции.
STATIONS = {"home": ("BP", 10, "tar"), "west": ("H1", 0, ""), "south": ("H2", 0, ""), "border_west": ("K1", 8, "customs"), "border_east": ("K2", 0, ""),
            "ford": ("L2", 9, "market"), "harbour": ("H3", 0, ""), "meadow": ("H4", 0, ""), "castle": ("H5", 0, ""),
            "posad": ("E1", 12, "market")}
# Кожа станции: ключ STYLES в station_meshes.py, вокзал в buildings.VOKZAL (docs/41 §5.6). Остальные совпадают с именем станции.
STYLE = {"border_west": "border", "border_east": "border_small"}
HARBOUR = ("L1", "Полукружье", (319, 798.5), 86)    # середина гавани на карте W05; сёла и замок W04, города и сёла W01 и W02 ещё не построены
TOLLS = [("T1", "Застава Засевья", (62, 599)), ("T2", "Трактовая застава", (120, 622))]
SHRINES = [("Y1", "Молельный холм", (252, 674)), ("Y2", "Луговая молельня", (19, 193))]
# Угольный Край: места в координатах карты W05.
POSAD = ("E0", "Посад паломников", 40, (-11029.67, -14915.61), 2.600541)     # место в метрах UE и угол оси u: гать от торга идёт прямо к острову
OSTROG = ("F1", "Фронтовой острог", (-28, -70))
FISHERS = ("F2", "Тростниковая слободка", (117, 27))
WATCH = [("V1", "Западный дозор", (-283, -185))]
VILLAGES = {"E2": "Верхние Пастбища", "E3": "Овечий Брод", "E4": "Сточная", "E5": "Устьинка", "E6": "Восточный Выгон", "E7": "Приморский Хутор",
            "E8": "Козья Гряда", "E9": "Луговая Слобода"}
# Засевье: места в координатах карты W04.
MEADOW = {"M1": "Луговое село", "M2": "Овечий Берег"}
BAY = ("M3", "Рыбацкая бухта")
CASTLE = ("C1", "Замок Чернокорье", (-23136.6, -9088.4))        # ровная вершина хребта, в метрах UE
SPROUTS = [("P1", "Проглоченная деревня", "village"), ("P2", "Экспедиция у Среднего Осколка", "camp"), ("P3", "Лицензионный срез", "synod")]      # порядок тот же, что у Осколков W04
CARVERS = ("J1", "Лагерь Резчиков", (655, 515))
CROFTS = [("G1", "Стоговище", (120, 195)), ("G2", "Северная заимка", (440, 240)), ("G3", "Западный выпас", (225, 420))]
# Мостовые Горы: места в координатах карты W02.
HILLS = {"G1": ("N1", "Верхняя деревня"), "G2": ("N2", "Долгая деревня"), "G3": ("N3", "Восточная слобода"), "G4": ("N4", "Верховье"), "G5": ("N5", "Трактовая")}
FORTRESS = ("N0", "Озёрный оплот", (458, 642))
MOUTHS = [("U1", "Западное устье", (720, 680), 300), ("U2", "Восточное устье", (845, 685), 180)]       # место на карте и куда растёт склон, градусы UE
MILLS = [("W1", "Верхняя мельница", (812, 275)), ("W2", "Мельница в Междуречье", (913, 500))]
VEIN_BRIDGE = ("B1", "Мост-Жила", (150, 520))
INN = ("I1", "Ворота тракта", (600, 600))
HILL_SHARDS = [("P4", "Осколок в ущелье", "camp"), ("P5", "Осколок на мысу", "synod")]                  # порядок тот же, что у Осколков W02
# Веерная Тайга: места в координатах карты W01.
TAIGA = {"N1": ("A1", "Подхребетная"), "N2": ("A2", "Плотовая"), "N3": ("A3", "Западные Росчисти"), "N4": ("A4", "Малая Росчисть"), "N5": ("A5", "Южная Вырубка"),
         "N6": ("A6", "Глухариная"), "N8": ("A8", "Опушка")}
STUZHEN = ("A0", "Стужень", 52, (327, 183))
MARKET = ("A7", "Еловый Торг", 16, (672, 426))
SERAI = ("A9", "Караван-сарай Двуречья", (1140, 462))
CRAB = ("A10", "Посёлок «Краба»", (1212, 333))
RIDGE = ("X1", "Станция за хребтом", (425, 205))
GREAT = ("X2", "Лагерь у Великого Осколка", (446, 520))
PASS = ("V2", "Приют на перевале", (287, 120))
ROAD_REACH = 60000.0


def hub_frame(station):
    """Оси AHoeStationHub по месту стоянки: 20 м вперёд и 5,45 м влево. Посёлок стоит за перроном, слева по ходу."""
    (x, y), h = station["dock"], station["heading"]
    return (x + h[0] * 2000 + h[1] * 545, y + h[1] * 2000 - h[0] * 545), math.atan2(h[1], h[0]), -1


def spread(t, plan):
    """Перепад земли под выровненными площадками и ближайшие помехи (рельсы, река, море)."""
    zs, trouble = [], 0
    for pts, half, _ in plan.pads:
        for u, v in (pts if len(pts) == 1 else [(pts[0][0] + (pts[1][0] - pts[0][0]) * k / 4, pts[0][1]) for k in range(5)]):
            for k in range(8):
                x, y = plan.to_ue(u + 0.9 * half * math.cos(k * 0.785), v + 0.9 * half * math.sin(k * 0.785))
                zs.append(t.ground(x, y))
                if plan.kind == "ring":
                    trouble += t._near_rail(x, y)[0] < 4500 or t._near_river(x, y)[0] < 4500
                elif plan.kind == "river":
                    trouble += t._near_rail(x, y)[0] < 4500
                trouble += t.coast(*t.p.to_map(x, y)) * t.p.cm < 6000
    return max(zs) - min(zs), trouble


def road_angles(near, x, y, reach):
    """Откуда к хутору подходит дорога: угол ближайшей точки; вторые ворота напротив."""
    best = min(((near(x + reach * math.cos(a), y + reach * math.sin(a))[0], a) for a in (k * math.pi / 18 for k in range(36))))
    return math.degrees(best[1])


def best_ring(t, near, plan_of, houses, x, y, trade="tar"):
    best = None
    for i in range(40):
        a, r = i * 2.4, 2500.0 * math.sqrt(i)
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        g = road_angles(near, px, py, 9000.0)
        plan = plan_of().place((px, py), 0.0)
        st.ring(plan, houses, [g, g + 165.0], trade)
        drop, trouble = spread(t, plan)
        # Дорога проходит у ворот, а не сквозь дворы.
        crossing = near(px, py)[0] < 9000.0
        score = drop + trouble * 4000 + r * 0.03 + crossing * 2500
        if best is None or score < best[0]:
            best = (score, plan)
    return best[1]


def best_river(t, plan_of, yards, x, y, trade="tar", pattern=None):
    best = None
    for line in t.rivers:
        for i in range(6, len(line) - 6):
            q = line[i]
            d = math.dist(q[:2], (x, y))
            if d > 90000:
                continue
            a, b = line[i - 4], line[i + 4]
            angle = math.atan2(b[1] - a[1], b[0] - a[0])
            bend = max(abs(math.sin(angle) * (p[0] - q[0]) - math.cos(angle) * (p[1] - q[1])) for p in line[max(0, i - 4):i + 5])
            for flip in (-1, 1):
                plan = plan_of().place(q[:2], angle, flip)
                if pattern:
                    pattern(plan)
                else:
                    st.river(plan, yards, trade)
                drop, trouble = spread(t, plan)
                score = drop + trouble * 4000 + d * 0.02 + max(0.0, bend - 300) * 6
                if best is None or score < best[0]:
                    plan.water = q[2]
                    best = (score, plan)
    return best[1]


def shore(t, x, y):
    """Ближайшая к точке кромка озера и направление от воды на сушу."""
    best = min(((abs(t.lake(x + r * math.cos(a), y + r * math.sin(a))), x + r * math.cos(a), y + r * math.sin(a))
                for r in range(0, 90001, 1500) for a in (k * math.pi / 24 for k in range(48))), key=lambda q: q[0] + 0.02 * math.dist(q[1:], (x, y)))
    _, px, py = best
    gx, gy = t.lake(px + 800, py) - t.lake(px - 800, py), t.lake(px, py + 800) - t.lake(px, py - 800)
    n = math.hypot(gx, gy) or 1.0
    return px, py, gx / n, gy / n


def frame(dx, dy):
    """Угол оси u и flip = 1, чтобы ось v смотрела по (dx, dy)."""
    return math.atan2(-dx, dy)


def causeway(t, plan, a, b):
    """Мостки на сваях от a до b в сантиметрах: там, где вода, секции по 6 м; на суше дорога."""
    n = max(1, round(math.dist(a, b) / 600.0))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    pts = [(a[0] + (b[0] - a[0]) * (k + 0.5) / n, a[1] + (b[1] - a[1]) * (k + 0.5) / n) for k in range(n)]
    wet = [k for k, q in enumerate(pts) if t.lake(*q) < 900]
    plan.deck_line += [(x, y, yaw) for k, (x, y) in enumerate(pts) if wet and wet[0] - 1 <= k <= wet[-1] + 1]
    if wet[0] > 1:
        plan.links.append([a, pts[wet[0]]])
    if wet[-1] < n - 2:
        plan.links.append([pts[wet[-1]], b])


def ember(t, near):
    """Угольный Край: посад, острог, рыбаки, дозор, сёла (docs/41 §6.6)."""
    plans = []
    code, title, houses, (x, y), angle = POSAD
    p = st.posad(st.Plan(code, title, "posad", 3, 600).place((x * 100, y * 100), angle, 1), houses)
    ix, iy = t.p.to_ue(*west.ISLES[0][:2])
    foot = p.to_ue(0, -st.SHORE + 2)
    d = math.dist(foot, (ix, iy))
    causeway(t, p, foot, (ix + (foot[0] - ix) * 4600 / d, iy + (foot[1] - iy) * 4600 / d))
    # Вторые мостки через пролив: прямая дорога от станции.
    (sx, sy), h = t.network.stations["posad"]["dock"], t.network.stations["posad"]["heading"]
    ends = [p.to_ue(-262, 24), p.to_ue(-190, -38), p.to_ue(0, 146)]
    start = (sx - h[1] * 1400 + h[0] * 2500, sy + h[0] * 1400 + h[1] * 2500)
    causeway(t, p, start, min(ends, key=lambda q: math.dist(q, start)))
    plans.append(p)
    code, title, at = OSTROG
    x, y = t.p.to_ue(*at)
    plans.append(st.ostrog(st.Plan(code, title, "ostrog", 0, 601).place((x, y), frame(x - ix, y - iy), 1)))
    code, title, at = FISHERS
    x, y, dx, dy = shore(t, *t.p.to_ue(*at))
    p = st.fishers(st.Plan(code, title, "fishers", 1, 602).place((x, y), frame(dx, dy), 1))
    plans.append(p)
    for k, (code, title, at) in enumerate(WATCH):
        plans.append(st.watch(st.Plan(code, title, "watch", 0, 605 + k).place(t.p.to_ue(*at), 0.4)))
    for k, (code, px, py, houses, _) in enumerate(s for s in west.SETTLEMENTS if s[0] in VILLAGES):
        x, y = t.p.to_ue(px, py)
        rank, count = 2 if houses >= 5 else 1, max(5, houses * 2)
        kind = st.choose(rank, 1e9, t._near_river(x, y)[0] / 100)

        def new(code=code, kind=kind, rank=rank, k=k):
            return st.Plan(code, VILLAGES[code], kind, rank, 610 + k)
        plans.append(best_river(t, new, count, x, y, "hay") if kind == "river" else best_ring(t, near, new, count, x, y, "hay"))
    for p in plans:
        if p.kind in ("posad", "fishers"):
            p.water = wt.LAKE
    return plans


def sea_shore(t, x, y):
    """Ближайший к точке берег моря и направление от воды на сушу."""
    def far(px, py):
        return t.coast(*t.p.to_map(px, py)) * t.p.cm
    best = min(((abs(far(x + r * math.cos(a), y + r * math.sin(a)) - 700), x + r * math.cos(a), y + r * math.sin(a))
                for r in range(0, 120001, 1500) for a in (k * math.pi / 24 for k in range(48))), key=lambda q: q[0] + 0.02 * math.dist(q[1:], (x, y)))
    _, px, py = best
    gx, gy = far(px + 2500, py) - far(px - 2500, py), far(px, py + 2500) - far(px, py - 2500)
    n = math.hypot(gx, gy) or 1.0
    return px, py, gx / n, gy / n


def to_road(t, x, y):
    """Угол от точки на ближайшую дорогу."""
    q = min((q for r in t.roads for q in r), key=lambda q: math.dist(q[:2], (x, y)))
    return math.atan2(q[1] - y, q[0] - x)


def zasevye(t, near):
    """Засевье: сёла, бухта, замок, три пятна прорастания, Резчики, заимки (docs/41 §6.7)."""
    plans, spot = [], {s[0]: t.p.to_ue(*s[1:3]) for s in west.SETTLEMENTS}

    def at(q):
        return t.p.to_ue(*west.moved(west.w04, q))

    def new(code, kind, rank, seed):
        return lambda: st.Plan(code, MEADOW[code], kind, rank, seed)
    plans.append(best_river(t, new("M1", "river", 2, 640), 16, *spot["M1"], "hay"))
    plans.append(best_ring(t, near, new("M2", "ring", 1, 641), 10, *spot["M2"], "hay"))
    x, y, dx, dy = sea_shore(t, *spot["M3"])
    while t.ground(x, y) > wt.SEA:      # песок выходит дальше береговой линии карты: причалы ставятся от настоящей воды
        x, y = x - dx * 200, y - dy * 200
    p = st.fishers(st.Plan(*BAY, "fishers", 1, 642).place((x, y), frame(dx, dy), 1))
    p.water = wt.SEA
    plans.append(p)
    code, title, (x, y) = CASTLE
    x, y = x * 100, y * 100
    p = st.castle(st.Plan(code, title, "castle", 0, 643).place((x, y), to_road(t, x, y) + math.pi / 2))
    p.links.append([p.to_ue(0, -60), min((q[:2] for r in t.roads for q in r), key=lambda q: math.dist(q, (x, y)))])
    plans.append(p)
    for k, ((code, title, what), q) in enumerate(zip(SPROUTS, west.w04.SHARDS)):
        x, y = at(q)
        plans.append(st.sprout(st.Plan(code, title, "sprout", 0, 650 + k).place((x, y), to_road(t, x, y)), what))
    code, title, q = CARVERS
    plans.append(st.carvers(st.Plan(code, title, "carvers", 0, 655).place(at(q), to_road(t, *at(q)))))
    for k, (code, title, q) in enumerate(CROFTS):
        plans.append(st.croft(st.Plan(code, title, "croft", 0, 660 + k).place(at(q), 0.5 * k)))
    return plans


def on_road(t, x, y):
    """Ближайшая точка дороги и её направление."""
    line, i = min(((r, i) for r in t.roads for i in range(1, len(r) - 1)), key=lambda q: math.dist(q[0][q[1]][:2], (x, y)))
    a, b = line[i - 1], line[i + 1]
    return line[i][:2], math.atan2(b[1] - a[1], b[0] - a[0])


def hills(t, near):
    """Мостовые Горы: оплот, деревни со штольнями, туннель-Жила, мост-Жила, ворота тракта (docs/41 §6.8)."""
    plans = []

    def at(q):
        return t.p.to_ue(*west.moved(west.w02, q))
    code, title, q = FORTRESS
    x, y, dx, dy = shore(t, *at(q))
    x, y = x + dx * 13000, y + dy * 13000
    p = st.fortress(st.Plan(code, title, "castle", 0, 700).place((x, y), frame(-dx, -dy), 1))
    p.links.append([p.to_ue(0, -60), on_road(t, x, y)[0]])
    plans.append(p)
    for k, (_, px, py, houses, _) in enumerate(s for s in west.w02.SETTLEMENTS if s[0] in HILLS):
        (code, title), (x, y) = HILLS[_code(px, py)], at((px, py))
        rank, count = 2 if houses >= 6 else 1, max(5, houses * 2)
        kind = st.choose(rank, 1e9, t._near_river(x, y)[0] / 100)

        def new(code=code, title=title, kind=kind, rank=rank, k=k):
            return st.Plan(code, title, kind, rank, 710 + k)
        plans.append(best_river(t, new, count, x, y, "mine") if kind == "river" else best_ring(t, near, new, count, x, y, "mine"))
    for k, (code, title, q, up) in enumerate(MOUTHS):
        p = st.mouth(st.Plan(code, title, "mouth", 0, 720 + k).place(at(q), math.radians(up + 180)))
        p.links.append([p.to_ue(50, 0), on_road(t, *at(q))[0]])
        plans.append(p)
    code, title, q = VEIN_BRIDGE
    spot = on_road(t, *at(q))[0]
    x, y = at(q)
    p = st.veinbridge(st.Plan(code, title, "veinbridge", 0, 725).place((x, y), math.atan2(spot[1] - y, spot[0] - x)))
    p.links.append([p.to_ue(102, 0), spot])
    plans.append(p)
    for k, (code, title, q) in enumerate(MILLS):
        plans.append(best_river(t, lambda: st.Plan(code, title, "mill", 0, 740 + k), 0, *at(q), pattern=st.mill))
    code, title, q = INN
    plans.append(st.inn(st.Plan(code, title, "inn", 0, 726).place(*on_road(t, *at(q)))))
    for k, ((code, title, what), q) in enumerate(zip(HILL_SHARDS, west.w02.SHARDS)):
        x, y = at(q)
        plans.append(st.sprout(st.Plan(code, title, "sprout", 0, 730 + k).place((x, y), to_road(t, x, y)), what))
    return plans


def _code(px, py):
    return next(s[0] for s in west.w02.SETTLEMENTS if s[1:3] == (px, py))


def north(t, near):
    """Веерная Тайга: Стужень на уступах, канатка, Еловый Торг, сёла тайги, дюны (docs/41 §6.9)."""
    plans = []

    def at(q):
        return t.p.to_ue(*west.moved(west.w01, q))
    (code, title, houses, q), (far_x, far_y) = STUZHEN, at(RIDGE[2])
    x, y, dx, dy = sea_shore(t, *at(q))
    city = st.Plan(code, title, "terraces", 3, 760).place((x, y), frame(dx, dy), 1)
    sx, sy = city.to_ue(88, 236)
    city.cable = math.degrees(math.atan2(far_y - sy, far_x - sx) - city.angle)
    city.water = wt.SEA
    st.terraces(city, houses)
    boom(t, city)
    plans.append(city)
    code, title, _ = RIDGE
    p = st.Plan(code, title, "ridge", 0, 761).place((far_x, far_y), math.atan2(sy - far_y, sx - far_x))
    p.links.append([p.to_ue(-44, 0), on_road(t, far_x, far_y)[0]])
    plans.append(st.ridge(p))
    code, title, houses, q = MARKET
    x, y = at(q)
    p = st.barony(st.Plan(code, title, "castle", 2, 762).place((x, y), to_road(t, x, y) + math.pi / 2), houses)
    p.links.append([p.to_ue(0, -150), on_road(t, x, y)[0]])
    plans.append(p)
    for k, (old, px, py, houses, _) in enumerate(s for s in west.w01.SETTLEMENTS if s[0] in TAIGA):
        (code, title), (x, y) = TAIGA[old], at((px, py))
        rank, count = 2 if houses >= 5 else 1, max(5, houses * 2)
        kind = st.choose(rank, 1e9, t._near_river(x, y)[0] / 100)

        def new(code=code, title=title, kind=kind, rank=rank, k=k):
            return st.Plan(code, title, kind, rank, 770 + k)
        plans.append(best_river(t, new, count, x, y) if kind == "river" else best_ring(t, near, new, count, x, y))
    code, title, q = SERAI
    x, y = at(q)
    p = st.serai(st.Plan(code, title, "serai", 0, 780).place((x, y), to_road(t, x, y) + math.pi / 2))
    p.links.append([p.to_ue(0, -56), on_road(t, x, y)[0]])
    plans.append(p)
    code, title, q = CRAB
    x, y = at(q)
    p = st.galleries(st.Plan(code, title, "galleries", 0, 781).place((x, y), to_road(t, x, y)))
    p.links.append([p.to_ue(94, 30), on_road(t, x, y)[0]])
    plans.append(p)
    code, title, q = GREAT
    plans.append(st.greatcamp(st.Plan(code, title, "greatcamp", 0, 782).place(at(q), to_road(t, *at(q)))))
    code, title, q = PASS
    plans.append(st.watch(st.Plan(code, title, "watch", 0, 783).place(at(q), 0.4)))
    return plans


def boom(t, city):
    """Цепь-бон через фьорд между двумя башнями: первое место ниже гавани, где берега сходятся ближе всего."""
    def wet(u, v):
        return t.coast(*t.p.to_map(*city.to_ue(u, v))) * t.p.cm < 0
    best = None
    for v in range(-900, -240, 20):
        if not wet(0, v):
            continue
        a, b = 0, 0
        while wet(a, v) and a > -400:
            a -= 4
        while wet(b, v) and b < 400:
            b += 4
        if best is None or b - a < best[1] - best[0]:
            best = (a, b, v)
    a, b, v = best
    n = math.ceil((b - a) / 12.0)
    for k in range(n):
        city.add("SeaChain", a + (b - a) * (k + 0.5) / n, v, 0)
    for u in (a - 14, b + 14):
        city.add("StoneTower", u, v, 0)


def cable(t, a, b):
    """Канатка между станциями планов a и b: высота троса над станциями и опорами, см UE. Трос нигде не ниже 7,5 м над землёй."""
    ends = []
    for p in (a, b):
        i = next(i for i in p.items if i[0] == "CableStation")
        ends.append(p.to_ue(*i[1:3]))
    (x0, y0), (x1, y1) = ends
    n = max(2, round(math.dist(*ends) / 26000.0))
    pts = [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n + 1)]
    zs = [a.levels[-1] + 385.0] + [t.ground(*q) + 1400.0 for q in pts[1:-1]] + [b.levels[0] + 385.0]
    for _ in range(60):
        for k in range(n):
            for i in range(1, 12):
                f = i / 12.0
                x, y = pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f
                low = t.ground(x, y) + 750.0 - (zs[k] + (zs[k + 1] - zs[k]) * f)
                near_end = math.dist((x, y), pts[0]) < 4000 or math.dist((x, y), pts[-1]) < 4000
                if low > 0 and not near_end:
                    if k > 0:
                        zs[k] += low * 0.6
                    if k + 1 < n:
                        zs[k + 1] += low * 0.6
    return [(x, y, z) for (x, y), z in zip(pts, zs)]


def tunnel(t, a, b, step=4000.0):
    """Ось туннеля по полу от устья a до устья b, см UE: плавная дуга, в глубине на 18 м ниже устьев. Точки через 40 м."""
    (x0, y0), (x1, y1) = a.to_ue(0, 0), b.to_ue(0, 0)
    pull = 1.1 * math.dist((x0, y0), (x1, y1))
    m0 = [-pull * math.cos(a.angle), -pull * math.sin(a.angle)]
    m1 = [pull * math.cos(b.angle), pull * math.sin(b.angle)]
    fine = []
    for k in range(2001):
        s = k / 2000.0
        h = (2 * s ** 3 - 3 * s * s + 1, s ** 3 - 2 * s * s + s, -2 * s ** 3 + 3 * s * s, s ** 3 - s * s)
        fine.append((h[0] * x0 + h[1] * m0[0] + h[2] * x1 + h[3] * m1[0], h[0] * y0 + h[1] * m0[1] + h[2] * y1 + h[3] * m1[1]))
    run = [0.0]
    for p, q in zip(fine, fine[1:]):
        run.append(run[-1] + math.dist(p, q))
    n, out, i = round(run[-1] / step), [], 0
    for k in range(n + 1):
        want = run[-1] * k / n
        while i < 1999 and run[i + 1] < want:
            i += 1
        f = (want - run[i]) / max(1.0, run[i + 1] - run[i])
        z = a.levels[1] + (b.levels[1] - a.levels[1]) * k / n
        z -= 1800.0 * wt.smooth(1200, 26000, min(want, run[-1] - want))
        out.append((fine[i][0] + (fine[i + 1][0] - fine[i][0]) * f, fine[i][1] + (fine[i + 1][1] - fine[i][1]) * f, z))
    return out


def ember_ring(t, plans):
    """Огни-молельни вдоль берега через 420 м: от них имя края. Огонь стоит на суше и никому не мешает."""
    line, fires, run = [t.p.to_ue(*q) for q in west.LAKE], [], 0.0
    busy = [p.to_ue(*i[1:3]) for p in plans if p.kind in ("posad", "fishers", "station", "halt", "river") for i in p.items] + [q[:2] for p in plans for q in p.deck_line]
    for a, b in zip(line, line[1:] + line[:1]):
        seg = math.dist(a, b)
        while run < seg:
            x, y = a[0] + (b[0] - a[0]) * run / seg, a[1] + (b[1] - a[1]) * run / seg
            run += 42000
            near = [(x + 3200 * math.cos(c), y + 3200 * math.sin(c)) for c in (n * 0.2618 for n in range(24))]
            x, y = max(near, key=lambda u: t.lake(*u))
            if (t._near_rail(x, y)[0] > 1500 and t._near_river(x, y)[0] > 2600 and t.p.is_land(*t.p.to_map(x, y))
                    and t.lake(x, y) > 600 and all(math.dist(q, (x, y)) > 1100 for q in busy)):
                fires.append((x, y))
        run -= seg
    return fires


def build(t=None):
    t = t or wt.Terrain()
    near = wt.Nearest([[(x, y, 0.0) for x, y in r] for r in t.roads], ROAD_REACH)
    plans, stations = [], t.network.stations
    for k, (name, (code, yards, trade)) in enumerate(STATIONS.items()):
        kind = st.choose(2 if yards else 0, 0, 1e9)
        plan = st.Plan(code, stations[name]["title"], kind, 2 if yards else 0, 500 + k).place(*hub_frame(stations[name]))
        plans.append(st.station(plan, yards, trade, STYLE.get(name, name)) if yards else st.halt(plan, STYLE.get(name, name)))
    for k, (code, px, py, houses, _) in enumerate(w05.SETTLEMENTS):
        x, y = t.p.to_ue(px, py)
        title, gap = min(((n, math.dist(s["dock"], (x, y))) for n, s in stations.items()), key=lambda q: q[1])
        rank = 2 if houses >= 4 else 1
        kind = st.choose(rank, gap / 100, t._near_river(x, y)[0] / 100)
        count = max(5, houses * 2)

        def new(code=code, kind=kind, rank=rank, k=k):
            return st.Plan(code, TITLES[code], kind, rank, 520 + k)
        if kind == "station":
            plan = st.station(new().place(*hub_frame(stations[title])), count, "tar", STYLE.get(title, title))
        elif kind == "river":
            plan = best_river(t, new, count, x, y)
        else:
            plan = best_ring(t, near, new, count, x, y)
        plans.append(plan)
    code, title, at, houses = HARBOUR
    plans.append(st.harbour(st.Plan(code, title, "harbour", 3, 560).place(t.p.to_ue(*at), 0.0, -1), houses))
    for k, (code, title, at) in enumerate(TOLLS):
        x, y = t.p.to_ue(*at)
        line, i = min(((r, i) for r in t.roads for i in range(1, len(r) - 1)), key=lambda q: math.dist(q[0][q[1]], (x, y)))
        a, b = line[i - 1], line[i + 1]
        plans.append(st.toll(st.Plan(code, title, "toll", 0, 570 + k).place(line[i][:2], math.atan2(b[1] - a[1], b[0] - a[0]))))
    for k, (code, title, at) in enumerate(SHRINES):
        plans.append(st.shrine(st.Plan(code, title, "shrine", 0, 580 + k).place(t.p.to_ue(*at), 0.0)))
    plans += ember(t, near) + zasevye(t, near) + hills(t, near) + north(t, near)
    plans += cr.build(t, near, plans)
    for plan in plans:
        level(t, plan.clear_doors())
    return plans


def level(t, plan):
    """Высота каждой площадки: у станции уровень полотна, иначе средняя земля, у реки не ниже 1,6 м над водой."""
    plan.levels = []
    rail = t._near_rail(*plan.to_ue(-20, -5.45))[1] if plan.kind in ("station", "halt") else None
    for n, (pts, half, _) in enumerate(plan.pads):
        mid = (sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts))
        zs = [t.ground(*plan.to_ue(mid[0] + r * half * math.cos(k), mid[1] + r * half * math.sin(k))) for k in range(6) for r in (0.3, 0.8)]
        z = sum(zs) / len(zs)
        if rail is not None and n == 0:
            z = rail
        if plan.kind == "river":
            z = max(z, plan.water + 160.0)
        if plan.kind in ("posad", "fishers"):
            z = max(z, plan.water + (240.0 if plan.kind == "posad" else 150.0))
        if plan.kind == "harbour":      # набережная над водой, дно гавани, башня на подсыпке
            z = (wt.SEA + 330.0, wt.SEA - 700.0, max(z, wt.SEA + 900.0) + 500.0)[n]
        plan.levels.append(z)
    if plan.kind == "terraces":
        plan.levels = [wt.SEA + 260.0 + 100.0 * st.TERRACE_RISE * k for k in range(st.TERRACES)]
    if plan.kind == "galleries":        # карьер
        plan.levels[1] = plan.levels[0] - 900.0
    if plan.kind == "mill":
        plan.levels[0] = max(plan.levels[0], plan.water + 160.0)
    if plan.kind == "mouth":            # вырез на уровне двора
        plan.levels[1] = plan.levels[0]
    if plan.kind == "veinbridge":       # ущелье: дно по точкам, у концов вровень с землёй
        z = plan.levels[0]
        ends = [t.ground(*plan.to_ue(*plan.pads[1][0][k])) for k in (0, -1)]
        plan.levels[1] = [ends[0], z - 2600.0, z - 2600.0, ends[1]]
    if plan.kind == "posad":            # площадки перекрываются: посад стоит на одном уровне
        plan.levels = [sum(plan.levels) / len(plan.levels)] * len(plan.levels)


def check(t, plans):
    bad = []
    for p in plans:
        bad += ["%s: %s" % (p.code, b) for b in p.check()]
        for it in p.items:
            if it[0] in ("WaterCrane", "Bridge", "Raft", "Jetty", "LogSlide", "StationHouse", "LampPost", "Stump", "Barrier", "Boat", "Reeds", "SeaChain", "StoneTower") and p.kind != "harbour":
                continue
            x, y = p.to_ue(it[1], it[2])
            if t._near_rail(x, y)[0] < 900:
                bad.append("%s: %s на рельсах (%.0f, %.0f)" % (p.code, it[0], it[1], it[2]))
            if p.kind != "harbour" and t.lake(x, y) < 300:
                bad.append("%s: %s в озере (%.0f, %.0f)" % (p.code, it[0], it[1], it[2]))
            if t._near_river(x, y)[0] < 2100:
                bad.append("%s: %s в реке (%.0f, %.0f)" % (p.code, it[0], it[1], it[2]))
            if p.kind not in ("harbour", "terraces", "fishers") and t.coast(*t.p.to_map(x, y)) * t.p.cm < 2500:
                bad.append("%s: %s у моря (%.0f, %.0f)" % (p.code, it[0], it[1], it[2]))
    for n, a in enumerate(plans):
        for b in plans[n + 1:]:
            if {a.code, b.code} == {"K1", "K2"}:       # два перрона одного пункта смотрят друг на друга
                crowd = [i for i in b.items if any(math.dist(b.to_ue(*i[1:3]), a.to_ue(*q[1:3])) < 1200 for q in a.items)]
                bad += ["перроны пропускного пункта тесны: %s" % (i,) for i in crowd[:5]]
            elif math.dist(a.origin, b.origin) < (44000 if b.kind in ("craft", "wayside") else 60000):
                bad.append("%s и %s слишком близко: %.0f м" % (a.code, b.code, math.dist(a.origin, b.origin) / 100))
    return bad


if __name__ == "__main__":
    terrain = wt.Terrain()
    result = build(terrain)
    for s in result:
        print("%s «%s» %s, ранг %d, домов %d, предметов %d, место (%.0f, %.0f) м, перепад %.1f м, площадки %s" % (
            s.code, s.title, s.kind, s.rank, len(s.houses()), len(s.items), s.origin[0] / 100, s.origin[1] / 100,
            spread(terrain, s)[0] / 100, [round(z / 100, 1) for z in s.levels if not isinstance(z, list)]))
    if len(sys.argv) > 1:
        st.draw_svg(result, sys.argv[1])
    for where in west.CODES:
        own = [s for s in result if getattr(s, "province", None) == where]
        print("%s: промыслов %d (нужно %d), точек добычи %d, придорожных мест %d (нужно %d)" % (
            where, sum(s.kind == "craft" for s in own), sum(c[2] for c in cr.CRAFTS[where]), sum(i[0].startswith("Raw") for s in own for i in s.items),
            sum(s.kind == "wayside" for s in own), cr.WAYSIDES[where]))
    problems = check(terrain, result)
    print("\n".join(problems) or "правило соблюдено")
    sys.exit(bool(problems))
