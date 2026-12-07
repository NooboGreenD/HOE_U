#!/usr/bin/env python3
"""Железная дорога W05 без тупиков (docs/21 §4.1): развязка у Бор-Пассажа, два пути на каждом направлении, разворотные петли.

Сеть — направленный граф. Линия начинается в стрелке node и кончается в стрелке next; по линии ездят только вперёд.
  0 -> 1  Бор-Пассаж, с юга на север: у перрона или в обход
  1       выбор направления: запад, северо-восток, юг; каждое уходит по одному пути, разворачивается в петле и возвращается в 0
На каждом направлении есть станция с обходным путём: остановка одного поезда не закрывает дорогу другим.

Единицы: сантиметры UE, X на восток, Y на юг. Высоты добавляет w05_terrain.py. Нужна только стандартная библиотека.
"""
import math

import province_w05 as w05

HOME_X, HOME_Y = 1345.0, 40000.0    # перрон Бор-Пассажа стоит у прямой X = 1345, как на карте BorPassazh
RADIUS = 24000.0                    # дуги развязок и петель
MIN_RADIUS = 14000.0                # круче нельзя: столько было на первом тестовом кольце
GAUGE = 1200.0                      # между осями соседних путей
SPACING = 2000.0
LEAD = 20000.0                      # прямая между перегоном Бор-Пассажа и первой дугой
PLATFORM_HALF = 22000.0             # прямая у станции в обе стороны
HUB_FLAT = 90000.0                  # вокруг развязки всё полотно на высоте 0, поэтому пути пересекаются в одном уровне


def unit(a, b):
    d = math.dist(a, b)
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def right(h):
    return -h[1], h[0]


def move(p, h, along, side=0.0):
    r = right(h)
    return p[0] + h[0] * along + r[0] * side, p[1] + h[1] * along + r[1] * side


def resample(pts, spacing=SPACING):
    total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    n = max(2, round(total / spacing))
    out, i, run = [tuple(pts[0])], 0, 0.0
    for k in range(1, n):
        want = total * k / n
        while run + math.dist(pts[i], pts[i + 1]) < want:
            run += math.dist(pts[i], pts[i + 1])
            i += 1
        t = (want - run) / math.dist(pts[i], pts[i + 1])
        out.append(tuple(a + (b - a) * t for a, b in zip(pts[i], pts[i + 1])))
    return out + [tuple(pts[-1])]


def relax(pts, reach=7, passes=3):
    """Скользящее среднее: углы ломаной превращаются в дуги. Концы и направление у концов не меняются."""
    pts = resample(pts)
    for _ in range(passes):
        n, out = len(pts), []
        for i in range(n):
            r = min(reach, i, n - 1 - i)
            part = pts[i - r:i + r + 1]
            out.append(tuple(sum(q[c] for q in part) / len(part) for c in range(2)))
        pts = out
    return resample(pts)


def offset(line, side):
    """Параллельный путь; side больше нуля — вправо по ходу. side может быть функцией номера точки."""
    out = []
    for i, p in enumerate(line):
        h = unit(line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)])
        out.append(move(p, h, 0, side(i) if callable(side) else side))
    return out


def arc(center, start, sweep):
    """Точки дуги от угла start; положительный sweep поворачивает вправо (ось Y смотрит на юг)."""
    n = max(2, int(abs(sweep) * RADIUS / SPACING))
    return [(center[0] + RADIUS * math.cos(start + sweep * k / n), center[1] + RADIUS * math.sin(start + sweep * k / n)) for k in range(n + 1)]


def balloon(p, q, h, side):
    """Петля от конца пути p до начала обратного пути q; h — направление на петлю, side = 1, если путь p справа."""
    c = move(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), h, RADIUS * 2.2)

    def touch(a, s):        # точка касания окружности из a, с правой (s = 1) или левой стороны
        d, base = math.dist(a, c), math.atan2(a[1] - c[1], a[0] - c[0])
        return base - s * math.acos(RADIUS / d)
    a0, a1 = touch(p, side), touch(q, -side)
    sweep = (a1 - a0) % (2 * math.pi) if side < 0 else -((a0 - a1) % (2 * math.pi))
    return arc(c, a0, sweep), c


def straighten(line, at, half):
    """Прямой участок для перрона вокруг точки at: линия проецируется на хорду и плавно возвращается на место."""
    i = min(range(len(line)), key=lambda k: math.dist(line[k], at))
    n = int(half / SPACING)
    if i - 2 * n < 0 or i + 2 * n >= len(line):
        raise ValueError("станция слишком близко к концу линии")
    h = unit(line[i - n], line[i + n])
    mid = ((line[i - n][0] + line[i + n][0]) / 2, (line[i - n][1] + line[i + n][1]) / 2)
    out = list(line)
    for k in range(i - 2 * n, i + 2 * n + 1):
        along = (line[k][0] - mid[0]) * h[0] + (line[k][1] - mid[1]) * h[1]
        flat, t = move(mid, h, along), max(0.0, abs(k - i) / n - 1.0)
        t = t * t * (3 - 2 * t)
        out[k] = tuple(a + (b - a) * t for a, b in zip(flat, line[k]))
    return out, i


def curve_radius(line):
    """Наименьший радиус линии по тройкам точек через 60 м."""
    best = 1e9
    for a, b, c in zip(line, line[3:], line[6:]):
        area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if area > 1e-3:
            best = min(best, math.dist(a, b) * math.dist(b, c) * math.dist(a, c) / (2 * area))
    return best


class Network:
    """lines: name -> {title, node, next, points}; stations: name -> {at, heading}."""

    def __init__(self, province, fits):
        """fits(x, y): можно ли класть здесь петлю (суша с запасом)."""
        self.p, self.fits, self.lines, self.stations, self.loops = province, fits, {}, {}, {}
        north, south = (HOME_X, -HOME_Y), (HOME_X, HOME_Y)
        n = int(2 * HOME_Y / SPACING)
        home = [(HOME_X, HOME_Y - 2 * HOME_Y * k / n) for k in range(n + 1)]
        self._add("home", "через Бор-Пассаж", 0, 1, home)
        self._add("home_bypass", "Бор-Пассаж, обход", 0, 1, offset(home, lambda i: GAUGE * self._bump(i, n, 8)))
        self.station("Бор-Пассаж", (HOME_X, 1300.0), (0.0, -1.0))

        ue = {k: [province.to_ue(*q) for q in r] for k, r in w05.RAILS.items()}
        # Запад: на карте уже два пути. Туда по северному, обратно по южному.
        out = [q for q in ue["old_west"][::-1] if q[0] < -2.2 * RADIUS]
        back = [q for q in ue["main_west"] if q[0] < -2.2 * RADIUS]
        out = [north] + arc((HOME_X - RADIUS, -HOME_Y - LEAD), 0.0, -math.pi / 2) + out
        back = back + arc((HOME_X - RADIUS, HOME_Y + LEAD), math.pi / 2, -math.pi / 2) + [south]
        self._arm("west", "западная линия", out, back, 1, 2, w05.SETTLEMENTS[4], on_back=True)
        # Северо-восток и юг: на карте один путь, в игре два рядом.
        ne = [q for q in ue["main_north_east"] if math.hypot(*q) > 3.4 * RADIUS]
        self._arm("north_east", "северо-восточная линия", *self._pair(
            ne, [north] + arc((HOME_X + RADIUS, -HOME_Y - LEAD), math.pi, math.pi / 2),
            arc((HOME_X + RADIUS, HOME_Y + LEAD), 0.0, math.pi) + [south]), -1, 4, w05.SETTLEMENTS[2])
        # Поселение S2 стоит у самой развязки, поэтому южная станция дальше, на полуострове.
        so = [q for q in ue["south"] if math.hypot(*q) > 4.2 * RADIUS]
        self._arm("south", "южная линия", *self._pair(
            so, [north] + arc((HOME_X + RADIUS, -HOME_Y - LEAD), math.pi, math.pi),
            [(HOME_X, HOME_Y + LEAD), south]), -1, 6, ("", 621, 596))

    @staticmethod
    def _bump(i, n, ramp):
        """0 у концов, 1 в середине: съезд на соседний путь за ramp точек."""
        t = min(1.0, min(i, n - i) / ramp)
        return t * t * (3 - 2 * t)

    def _add(self, name, title, node, nxt, pts):
        self.lines[name] = {"title": title, "node": node, "next": nxt, "points": [tuple(q) for q in pts]}

    def station(self, title, dock, heading):
        self.stations[title] = {"dock": dock, "heading": heading}

    def _loop_site(self, axis):
        """Самое дальнее место на линии, где петля целиком ложится на сушу; петлю можно отклонить в сторону до 60°."""
        for i in range(len(axis) - 1, len(axis) // 2, -1):
            h = unit(axis[i - 4], axis[i])
            for deg in (0, 15, -15, 30, -30, 45, -45, 60, -60):
                a = math.radians(deg)
                g = (h[0] * math.cos(a) - h[1] * math.sin(a), h[0] * math.sin(a) + h[1] * math.cos(a))
                c = move(axis[i], g, RADIUS * 2.2)
                if all(self.fits(c[0] + RADIUS * math.cos(k * 0.4), c[1] + RADIUS * math.sin(k * 0.4)) for k in range(16)):
                    return i, g
        raise ValueError("для петли нет места")

    def _pair(self, axis, lead, tail):
        """Одна линия карты -> путь туда (слева) и обратно; lead и tail связывают их с развязкой."""
        axis = relax(axis)
        i, h = self._loop_site(axis)
        axis = axis[:i + 1]
        out = offset(axis, -GAUGE / 2)
        # Обратный путь отходит дальше там, где между путями ляжет обход станции.
        back = offset(axis, lambda k: GAUGE / 2 + GAUGE * self._bump(k, len(axis) - 1, 25))[::-1]
        return lead + out, back + tail, h

    def _arm(self, name, title, out, back, *rest, on_back=False):
        h = rest[0] if isinstance(rest[0], tuple) else None
        side, node, place = rest[-3:]
        if h is None:       # запад: у каждого пути своя линия, петля между их концами
            h = unit(out[-2], out[-1])
            back_start = 0
            while not all(self.fits(*move(out[-1], h, RADIUS * 3.4, s * RADIUS)) for s in (-1, 0, 1)):
                cut = move(out[-1], h, -SPACING)
                if math.dist(out[-2], out[-1]) < 2 * SPACING:
                    out = out[:-1]
                else:
                    out = out[:-1] + [cut]
                h = unit(out[-2], out[-1])
            while math.dist(back[back_start], out[-1]) > math.dist(back[back_start + 1], out[-1]):
                back_start += 1
            back = back[back_start:]
        ring, center = balloon(out[-1], back[0], h, side)
        self.loops[name] = center
        whole = relax(out + ring + back)
        at, half = self.p.to_ue(place[1], place[2]), len(whole) // 2
        i = min(range(half, len(whole)) if on_back else range(half), key=lambda k: math.dist(whole[k], at))
        whole, i = straighten(whole, whole[i], PLATFORM_HALF)
        whole[0], whole[-1] = out[0], back[-1]
        n = int(PLATFORM_HALF / SPACING) + 8
        a, b = i - n, i + n
        self._add(name + "_out", title, 1, node, whole[:a + 1])
        self._add(name + "_platform", title + ", перрон", node, node + 1, whole[a:b + 1])
        self._add(name + "_bypass", title + ", обход", node, node + 1,
                  offset(whole[a:b + 1], lambda k: GAUGE * self._bump(k, b - a, 8)))
        self._add(name + "_back", title + ", обратно", node + 1, 0, whole[b:])
        self.station({"west": "Западная", "north_east": "Северо-восточная", "south": "Южная"}[name], whole[i], unit(whole[i - 1], whole[i + 1]))

    def check(self):
        """Правило «без тупиков»: из любой линии можно вернуться на неё же, едучи только вперёд; стыки гладкие, дуги пологие."""
        bad = []
        after = {}
        for n, l in self.lines.items():
            after.setdefault(l["node"], []).append(n)
        for n, l in self.lines.items():
            seen, todo = set(), [l["next"]]
            while todo:
                k = todo.pop()
                if k not in seen:
                    seen.add(k)
                    todo += [self.lines[m]["next"] for m in after.get(k, [])]
            if l["node"] not in seen:
                bad.append("тупик: " + n)
            for m in after.get(l["next"], []):
                a, b = l["points"], self.lines[m]["points"]
                ha, hb = unit(a[-2], a[-1]), unit(b[0], b[1])
                turn = math.degrees(math.acos(max(-1.0, min(1.0, ha[0] * hb[0] + ha[1] * hb[1]))))
                if math.dist(a[-1][:2], b[0][:2]) > 1.0 or turn > 9.0:
                    bad.append("стык %s -> %s: %.0f см, %.1f°" % (n, m, math.dist(a[-1][:2], b[0][:2]), turn))
            r = curve_radius(l["points"])
            if r < MIN_RADIUS:
                bad.append("радиус %s: %.0f м" % (n, r / 100))
        return bad


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    prov = w05.Province()
    net = Network(prov, lambda x, y: all(prov.is_land(*(a + d for a, d in zip(prov.to_map(x, y), s)))
                                         for s in ((4, 0), (-4, 0), (0, 4), (0, -4))))
    for key, v in net.lines.items():
        print("%-20s %d -> %d  %5.1f км  радиус от %.0f м" % (key, v["node"], v["next"], sum(
            math.dist(a, b) for a, b in zip(v["points"], v["points"][1:])) / 1e5, curve_radius(v["points"]) / 100))
    print("петли:", {k: [round(c) for c in prov.to_map(*v)] for k, v in net.loops.items()})
    print("замечания:", net.check() or "нет")
    if len(sys.argv) > 1:
        w05.RAILS = {k: [prov.to_map(*q) for q in v["points"]] for k, v in net.lines.items()}
        w05.draw(prov, sys.argv[1])
