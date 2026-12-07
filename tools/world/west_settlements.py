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
import west_terrain as wt  # noqa: E402

TITLES = {"S1": "Смольный Двор", "S2": "Малые Печи", "S3": "Двудворье", "S4": "Сплавная", "S5": "Дальний Хутор", "S6": "Угольная Слобода"}
# Станция -> код, число дворов, промысел. Без дворов это полустанок. S3 стоит на своей станции.
STATIONS = {"home": ("BP", 10, "tar"), "west": ("H1", 0, ""), "south": ("H2", 0, ""), "border_west": ("K1", 8, "customs"), "border_east": ("K2", 0, ""),
            "ford": ("L2", 9, "market"), "harbour": ("H3", 0, ""), "meadow": ("H4", 0, ""), "castle": ("H5", 0, ""),
            "posad": ("E1", 12, "market")}
HARBOUR = ("L1", "Полукружье", (319, 798.5), 86)    # середина гавани на карте W05; сёла и замок W04, города и сёла W01-W03 ещё не построены
TOLLS = [("T1", "Застава Засевья", (62, 599)), ("T2", "Трактовая застава", (120, 622))]
SHRINE = ("Y1", "Молельный холм", (252, 674))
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


def best_ring(t, near, plan_of, houses, x, y):
    best = None
    for i in range(40):
        a, r = i * 2.4, 2500.0 * math.sqrt(i)
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        g = road_angles(near, px, py, 9000.0)
        plan = plan_of().place((px, py), 0.0)
        st.ring(plan, houses, [g, g + 165.0])
        drop, trouble = spread(t, plan)
        # Дорога проходит у ворот, а не сквозь дворы.
        crossing = near(px, py)[0] < 9000.0
        score = drop + trouble * 4000 + r * 0.03 + crossing * 2500
        if best is None or score < best[0]:
            best = (score, plan)
    return best[1]


def best_river(t, plan_of, yards, x, y):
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
                st.river(plan, yards)
                drop, trouble = spread(t, plan)
                score = drop + trouble * 4000 + d * 0.02 + max(0.0, bend - 300) * 6
                if best is None or score < best[0]:
                    plan.water = q[2]
                    best = (score, plan)
    return best[1]


def build(t=None):
    t = t or wt.Terrain()
    near = wt.Nearest([[(x, y, 0.0) for x, y in r] for r in t.roads], ROAD_REACH)
    plans, stations = [], t.network.stations
    for k, (name, (code, yards, trade)) in enumerate(STATIONS.items()):
        kind = st.choose(2 if yards else 0, 0, 1e9)
        plan = st.Plan(code, stations[name]["title"], kind, 2 if yards else 0, 500 + k).place(*hub_frame(stations[name]))
        plans.append(st.station(plan, yards, trade) if yards else st.halt(plan))
    for k, (code, px, py, houses, _) in enumerate(w05.SETTLEMENTS):
        x, y = t.p.to_ue(px, py)
        title, gap = min(((n, math.dist(s["dock"], (x, y))) for n, s in stations.items()), key=lambda q: q[1])
        rank = 2 if houses >= 4 else 1
        kind = st.choose(rank, gap / 100, t._near_river(x, y)[0] / 100)
        count = max(5, houses * 2)

        def new(code=code, kind=kind, rank=rank, k=k):
            return st.Plan(code, TITLES[code], kind, rank, 520 + k)
        if kind == "station":
            plan = st.station(new().place(*hub_frame(stations[title])), count)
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
    plans.append(st.shrine(st.Plan(SHRINE[0], SHRINE[1], "shrine", 0, 580).place(t.p.to_ue(*SHRINE[2]), 0.0)))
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
        if plan.kind == "harbour":      # набережная над водой, дно гавани, башня на подсыпке
            z = (wt.SEA + 330.0, wt.SEA - 700.0, max(z, wt.SEA + 900.0) + 500.0)[n]
        plan.levels.append(z)


def check(t, plans):
    bad = []
    for p in plans:
        bad += ["%s: %s" % (p.code, b) for b in p.check()]
        for it in p.items:
            if it[0] in ("WaterCrane", "Bridge", "Raft", "Jetty", "LogSlide", "StationHouse", "LampPost", "Stump", "Barrier"):
                continue
            x, y = p.to_ue(it[1], it[2])
            if t._near_rail(x, y)[0] < 900:
                bad.append("%s: %s на рельсах (%.0f, %.0f)" % (p.code, it[0], it[1], it[2]))
            if t._near_river(x, y)[0] < 2100:
                bad.append("%s: %s в реке (%.0f, %.0f)" % (p.code, it[0], it[1], it[2]))
            if p.kind != "harbour" and t.coast(*t.p.to_map(x, y)) * t.p.cm < 2500:
                bad.append("%s: %s у моря (%.0f, %.0f)" % (p.code, it[0], it[1], it[2]))
    for n, a in enumerate(plans):
        for b in plans[n + 1:]:
            if {a.code, b.code} == {"K1", "K2"}:       # два перрона одного пункта смотрят друг на друга
                crowd = [i for i in b.items if any(math.dist(b.to_ue(*i[1:3]), a.to_ue(*q[1:3])) < 1200 for q in a.items)]
                bad += ["перроны пропускного пункта тесны: %s" % (i,) for i in crowd[:5]]
            elif math.dist(a.origin, b.origin) < 60000:
                bad.append("%s и %s ближе 600 м" % (a.code, b.code))
    return bad


if __name__ == "__main__":
    terrain = wt.Terrain()
    result = build(terrain)
    for s in result:
        print("%s «%s» %s, ранг %d, домов %d, предметов %d, место (%.0f, %.0f) м, перепад %.1f м, площадки %s" % (
            s.code, s.title, s.kind, s.rank, len(s.houses()), len(s.items), s.origin[0] / 100, s.origin[1] / 100,
            spread(terrain, s)[0] / 100, [round(z / 100, 1) for z in s.levels]))
    if len(sys.argv) > 1:
        st.draw_svg(result, sys.argv[1])
    problems = check(terrain, result)
    print("\n".join(problems) or "правило соблюдено")
    sys.exit(bool(problems))
