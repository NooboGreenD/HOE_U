#!/usr/bin/env python3
"""Железная дорога запада без тупиков (docs/41 §4.1, §6.2): узел Бор-Пассажа, пропускной пункт на стыке трёх провинций, ветки в W06 и W04,
из W04 продолжение в W03: кольцо вокруг всего озера Капища Углей, по северному берегу оно проходит через W02.

Сеть — направленный граф. Линия начинается в стрелке node и кончается в стрелке next; по линии ездят только вперёд.
  0 -> 1   Бор-Пассаж, с юга на север: у перрона или в обход
  1        выбор направления: запад, северо-восток, юг
  fork     пропускной пункт, перрон на запад; дальше обратно, в Прибрежь (W06) или в Засевье (W04)
  w06_end  обратный конец ветки W06: в бор или прямо в Засевье
  w04_end  обратный конец ветки W04: в бор или прямо в Прибрежь
  castle_out  Чернокорье: развернуться или ехать дальше, к озеру в W03; w04_join  здесь обе дороги сходятся на обратном пути
  east     пропускной пункт, перрон на восток: сюда сходятся все три дороги, дальше домой
Все ветки двухпутные и кончаются разворотной петлёй; в W03 петлёй служит само кольцо вокруг озера. У каждой станции есть обходной путь.

  python tools/world/west_rails.py out.svg    проверить сеть и нарисовать её

Единицы: сантиметры UE, X на восток, Y на юг. Высоты добавляет west_terrain.py. Нужна только стандартная библиотека.
"""
import itertools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import west  # noqa: E402

HOME_X, HOME_Y = 1345.0, 40000.0    # перрон Бор-Пассажа стоит у прямой X = 1345, как на карте BorPassazh
RADIUS = 24000.0                    # дуги развязок и петель
MIN_RADIUS = 14000.0                # круче нельзя: столько было на первом тестовом кольце
GAUGE = 1200.0                      # между осями соседних путей
SPACING = 2000.0
LEAD = 20000.0                      # прямая между перегоном Бор-Пассажа и первой дугой
PLATFORM_HALF = 22000.0             # прямая у станции в обе стороны
HUB_FLAT = 90000.0                  # вокруг развязки всё полотно на высоте 0, поэтому пути пересекаются в одном уровне
BORDER, BORDER_FLAT = (55, 600), 178000.0   # стык трёх провинций (пиксели карты) и его ровный круг: все пути на одной высоте
STEADY = 3                          # столько точек у стрелки идут строго прямо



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


# Ветки сняты по карте в пикселях W05. На картах W06 и W04 рельсов нет: ветки проложены вдоль нарисованных дорог.
W06_AXIS = [(100, 650), (109, 659), (116, 672), (126, 688), (142, 704), (160, 715), (178, 721), (190, 724), (205, 728), (226, 731), (244, 727), (257, 724),
            (272, 726), (290, 731), (306, 736), (322, 739), (336, 738)]
W04_AXIS = [(-1, 586), (-17, 574), (-41, 554), (-66, 532), (-91, 514), (-116, 502), (-129, 497), (-156, 489), (-186, 476), (-211, 459), (-227, 438),
            (-234, 414), (-235, 390), (-236, 372), (-243, 352), (-256, 336), (-271, 322), (-281, 299), (-286, 264), (-289, 234), (-290, 214),
            (-290, 190), (-289, 165), (-287, 140), (-286, 118)]
W03_AXIS = [(-300, 66), (-303, 46), (-303, 28), (-299, 8), (-291, -14), (-279, -30), (-258, -37), (-228, -39), (-178, -43), (-128, -43), (-78, -43), (-48, -45)]
W03_RING = [(-20, -55), (-2, -75), (2, -105), (0, -135), (2, -162), (16, -185), (45, -193), (70, -193), (100, -195), (135, -200), (165, -212), (200, -218), (235, -205),
            (254, -175), (258, -140), (257, -105), (251, -70), (240, -42), (222, -20), (196, -5), (170, 5), (150, 25), (128, 41), (105, 42), (82, 28), (60, 4),
            (38, -18), (10, -34), (-18, -42)]     # вокруг озера по ходу часовой стрелки
LINKS = [   # имя, куда ведёт, от стрелки, до стрелки, через какие точки
    ("to_w06", "в Лиловую Прибрежь", "fork", "w06_start", [(68, 573), (57, 582), (53, 596), (60, 615), (78, 632)]),
    ("to_w04", "в Засевье", "fork", "w04_start", [(66, 570), (45, 579), (24, 589), (11, 591)]),
    ("w06_home", "в Пепельный бор", "w06_end", "east", [(86, 634), (79, 618), (80, 602), (88, 588)]),
    ("w06_to_w04", "напрямую в Засевье", "w06_end", "w04_start", [(82, 639), (60, 634), (36, 624), (16, 603)]),
    ("w04_home", "в Пепельный бор", "w04_end", "east", [(12, 597), (30, 603), (50, 603), (72, 597), (86, 588)]),
    ("w04_to_w06", "напрямую в Лиловую Прибрежь", "w04_end", "w06_start", [(10, 599), (24, 617), (40, 632), (62, 641), (84, 643)]),
]


class Network:
    """lines: name -> {title, node, next, points}; stations: код -> {title, dock, heading, province}; switches: стрелка -> станция, где стоит пост."""

    def __init__(self, province, fits):
        """fits(x, y): можно ли класть здесь петлю (суша с запасом)."""
        self.p, self.fits, self.lines, self.stations, self.loops, self.nodes = province, fits, {}, {}, {}, {"home_in": 0, "home_out": 1}
        self.ends = {}          # стрелка -> (место, направление)
        self._home()
        self._west()
        self._branch("w06", "W06", "Лиловая Прибрежь", W06_AXIS, [("harbour", "Полукружье", (304, 735), True), ("ford", "Посад у Брода", (214, 730), True)])
        self._branch("w04", "W04", "Засевье", W04_AXIS, [("meadow", "Луговое", (-234, 404), False), ("castle", "Чернокорье", (-289, 172), False)])
        self._lake()
        self._border()
        self.switches = {1: "home", self.nodes["fork"]: "border_west", self.nodes["w06_end"]: "ford", self.nodes["castle_out"]: "castle",
                         self.nodes["w04_end"]: "meadow"}

    # --- бор ---------------------------------------------------------------
    def _home(self):
        p = self.p
        north, south = (HOME_X, -HOME_Y), (HOME_X, HOME_Y)
        n = int(2 * HOME_Y / SPACING)
        home = [(HOME_X, HOME_Y - 2 * HOME_Y * k / n) for k in range(n + 1)]
        self._add("home", "через Бор-Пассаж", "home_in", "home_out", home)
        self._add("home_bypass", "Бор-Пассаж, обход", "home_in", "home_out", offset(home, lambda i: GAUGE * self._bump(i, n, 8)))
        self._station("home", "Бор-Пассаж", "W05", (HOME_X, 1300.0), (0.0, -1.0))
        self.north, self.south = north, south
        self.ue = {k: [p.to_ue(*q) for q in r] for k, r in west.RAILS.items()}
        out = [q for q in self.ue["old_west"][::-1] if q[0] < -2.2 * RADIUS]
        self.west_out = [north] + arc((HOME_X - RADIUS, -HOME_Y - LEAD), 0.0, -math.pi / 2) + out
        # Порядок линий у стрелки 1 задаёт порядок выбора: запад, северо-восток, юг.
        line, marks = self._stops(relax(self.west_out), [("border_west", (111, 557))])
        self._chain("west_out", "на запад, к пропускному пункту", line[:marks[0][2] + 1], marks, "home_out", "fork", "W05",
                    {"border_west": "Тройной Кордон"})
        ne = [q for q in self.ue["main_north_east"] if math.hypot(*q) > 3.4 * RADIUS]
        self._arm("north_east", "северо-восточная линия", *self._pair(
            ne, [north] + arc((HOME_X + RADIUS, -HOME_Y - LEAD), math.pi, math.pi / 2),
            arc((HOME_X + RADIUS, HOME_Y + LEAD), 0.0, math.pi) + [south]), "Северо-восточная", west.SETTLEMENTS[2][1:3])
        # Поселение S2 стоит у самой развязки, поэтому южная станция дальше, на полуострове.
        so = [q for q in self.ue["south"] if math.hypot(*q) > 4.2 * RADIUS]
        self._arm("south", "южная линия", *self._pair(
            so, [north] + arc((HOME_X + RADIUS, -HOME_Y - LEAD), math.pi, math.pi),
            [(HOME_X, HOME_Y + LEAD), south]), "Южная", (621, 596))

    def _west(self):
        """Дорога домой: перрон на восток, станция «Западная», развязка."""
        back = [q for q in self.ue["main_west"] if q[0] < -2.2 * RADIUS] + arc(
            (HOME_X - RADIUS, HOME_Y + LEAD), math.pi / 2, -math.pi / 2) + [self.south]
        s5 = west.SETTLEMENTS[4]
        line, marks = self._stops(relax(back), [("border_east", (116, 570)), ("west", s5[1:3])])
        cut = marks[0][1]
        self._chain("west_back", "домой, в Бор-Пассаж", line[cut:], [(m[0], m[1] - cut, m[2] - cut, m[3] - cut) for m in marks], "east", "home_in", "W05",
                    {"border_east": "Тройной Кордон", "west": "Западная"})

    # --- ветки и стык провинций -------------------------------------------
    def _branch(self, name, code, title, axis, stops):
        out, back, h = self._pair([self.p.to_ue(*q) for q in axis], [], [])
        ring, self.loops[name] = balloon(out[-1], back[0], h, -1)
        whole = relax(out + ring + back)
        line, marks = self._stops(whole, [(c, at) for c, _, at, _ in stops], [b for *_, b in stops])
        self._chain(name, title, line, marks, name + "_start", name + "_end", code, {c: t for c, t, _, _ in stops})

    def _lake(self):
        """Из Чернокорья в Угольный Край: путь туда обходит петлю W04 слева, обратный справа, поэтому они не пересекаются."""
        loop = self.lines.pop("w04_back")
        pts, (cx, cy) = loop["points"], self.loops["w04"]
        far = max(range(len(pts)), key=lambda i: -pts[i][1])
        i = next(k for k in range(far, len(pts)) if pts[k][1] > cy + 3.4 * RADIUS)
        self._add("w04_turn", "развернуться в Чернокорье", "castle_out", "w04_join", pts[:i + 1])
        self._add("w04_back", "Засевье, обратно", "w04_join", "w04_end", pts[i:])
        axis = relax([self.p.to_ue(*q) for q in W03_AXIS])
        (pa, ha), (pb, hb) = self.ends["castle_out"], self.ends["w04_join"]
        whole = [move(pa, ha, k * SPACING) for k in range(STEADY + 1)] + [(cx - 1.7 * RADIUS, cy + 0.6 * RADIUS), (cx - 1.8 * RADIUS, cy - 0.8 * RADIUS)] +             offset(axis, -GAUGE / 2) + [self.p.to_ue(*q) for q in W03_RING] +             offset(axis, lambda k: GAUGE / 2 + GAUGE * self._bump(k, len(axis) - 1, 25))[::-1] +             [(cx + 1.0 * RADIUS, cy - 2.2 * RADIUS), (cx + 1.8 * RADIUS, cy - 0.6 * RADIUS), (cx + 1.7 * RADIUS, cy + 0.8 * RADIUS)] + [move(pb, hb, -k * SPACING) for k in range(STEADY, -1, -1)]
        line, marks = self._stops(relax(whole, 7, 3), [("posad", (0, -141))])
        line[0], line[-1] = pa, pb
        self._chain("w03", "в Угольный Край", line, marks, "castle_out", "w04_join", "W03", {"posad": "Капище Углей"})

    def _border(self):
        fork, east = self.ends["fork"], self.ends["east"]
        p, q, h = move(*fork, 2 * SPACING), move(*east, -2 * SPACING), unit(east[1], fork[1])
        ring, self.loops["border"] = balloon(p, q, h, 1)
        self._link("turn", "обратно, в Бор-Пассаж", "fork", "east", ring, True)
        for name, title, a, b, way in LINKS:
            self._link(name, title, a, b, [self.p.to_ue(*w) for w in way])

    def _link(self, name, title, a, b, way, plain=False):
        (pa, ha), (pb, hb) = self.ends[a], self.ends[b]
        lead = 2 if plain else STEADY
        pts = [move(pa, ha, k * SPACING) for k in range(lead + 1)] + list(way) + [move(pb, hb, -k * SPACING) for k in range(lead, -1, -1)]
        line = relax(pts, 4, 2) if plain else relax(pts, 12, 4)
        line[0], line[-1] = pa, pb
        self._add(name, title, a, b, line)

    # --- общее -------------------------------------------------------------
    @staticmethod
    def _bump(i, n, ramp):
        """0 у концов, 1 в середине: съезд на соседний путь за ramp точек."""
        t = min(1.0, min(i, n - i) / ramp)
        return t * t * (3 - 2 * t)

    def node(self, name):
        return self.nodes.setdefault(name, len(self.nodes))

    def _add(self, name, title, node, nxt, pts):
        pts = [tuple(q) for q in pts]
        self.lines[name] = {"title": title, "node": self.node(node), "next": self.node(nxt), "points": pts}
        self.ends.setdefault(node, (pts[0], unit(pts[0], pts[1])))
        self.ends.setdefault(nxt, (pts[-1], unit(pts[-2], pts[-1])))

    def _station(self, code, title, province, dock, heading):
        self.stations[code] = {"title": title, "province": province, "dock": dock, "heading": heading}

    def _stops(self, line, stops, on_back=None):
        """Прямые участки у станций. on_back: какую половину линии искать, туда или обратно. Метка: код, начало, конец, середина."""
        marks, half, n = [], len(line) // 2, int(PLATFORM_HALF / SPACING) + 8
        for k, (code, at) in enumerate(stops):
            at = self.p.to_ue(*at)
            span = range(len(line)) if on_back is None else range(half, len(line)) if on_back[k] else range(half)
            i = min(span, key=lambda j: math.dist(line[j], at))
            line, i = straighten(line, line[i], PLATFORM_HALF)
            marks.append((code, i - n, i + n, i))
        return line, sorted(marks, key=lambda m: m[1])

    def _chain(self, name, title, line, marks, first, last, province, titles):
        """Линия со станциями по дороге: перегон, перрон или обход, следующий перегон."""
        at, node = 0, first
        for k, (code, a, b, i) in enumerate(marks):
            if a > at:
                self._add(name if k == 0 else "%s_%d" % (name, k + 1), title, node, code + "_in", line[at:a + 1])
                node = code + "_in"
            end = last if b >= len(line) - 1 else code + "_out"
            part = line[a:b + 1]
            self._add(code + "_platform", titles[code] + ", перрон", node, end, part)
            self._add(code + "_bypass", titles[code] + ", обход", node, end, offset(part, lambda j, m=len(part) - 1: GAUGE * self._bump(j, m, 8)))
            self._station(code, titles[code], province, line[i], unit(line[i - 1], line[i + 1]))
            at, node = b, end
        if at < len(line) - 1:
            self._add(name + "_back", title + ", обратно" if len(marks) and name[0] != "w" else title, node, last, line[at:])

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

    def _arm(self, name, title, out, back, h, station, place):
        ring, self.loops[name] = balloon(out[-1], back[0], h, -1)
        line, marks = self._stops(relax(out + ring + back), [(name, place)], [False])
        line[0], line[-1] = out[0], back[-1]
        self._chain(name + "_out", title, line, marks, "home_out", "home_in", "W05", {name: station})

    def route(self, choice):
        """Маршрут, как его строит AHoeRailNetwork::WalkRoute: стрелку, которую поезд уже прошёл, он второй раз не выбирает."""
        after, seen, node, out = self.after(), set(), 0, []
        while True:
            seen.add(node)
            ways = after[node]
            first = choice.get(node, 0)
            for k in range(len(ways)):
                name = ways[(first + k) % len(ways)]
                nxt = self.lines[name]["next"]
                if nxt == 0 or nxt not in seen:
                    break
            else:
                return None
            out.append(name)
            node = nxt
            if node == 0:
                return out

    def after(self):
        out = {}
        for n, l in self.lines.items():
            out.setdefault(l["node"], []).append(n)
        return out

    def check(self):
        """Правило «без тупиков»: из любой линии можно вернуться на неё же, едучи только вперёд; стыки гладкие, дуги пологие."""
        bad = []
        after = self.after()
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
        forks = [n for n in after if n in self.switches]
        for pick in itertools.product(*(range(len(after[n])) for n in forks)):
            if self.route(dict(zip(forks, pick))) is None:
                bad.append("стрелки %s не возвращают поезд домой" % (dict(zip(forks, pick)),))
        return bad


def draw(net, path, box=(west.X_MIN, west.Y_MIN, west.X_MAX - west.X_MIN, west.Y_MAX - west.Y_MIN)):
    """Пути поверх карт провинций; box в пикселях карты W05."""
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="%d %d %d %d" style="background:#bcd">' % box]
    tiles = os.path.join(west.ROOT, "docs", "assets", "maps", "provinces").replace(os.sep, "/")
    for code, (w, h) in (("W05", (1195, 912)), ("W06", (388, 204)), ("W04", (1012, 911)), ("W03", (832, 598)), ("W02", (1375, 923)), ("W01", (1337, 744))):
        out.append('<image href="file:///%s/%s.png" x="%d" y="%d" width="%d" height="%d"/>' % (tiles, code, *west.OFFSETS[code], w, h))
    wide = box[2] / 1400.0
    for name, l in net.lines.items():
        pts = " ".join("%.1f,%.1f" % net.p.to_map(*q[:2]) for q in l["points"])
        out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.2f"/>' % (pts, "#d00" if l["node"] not in net.switches else "#06f", wide))
    for s in net.stations.values():
        x, y = net.p.to_map(*s["dock"])
        out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fd0" stroke="#000" stroke-width="%.2f"/><text x="%.1f" y="%.1f" font-size="%.1f" stroke="#fff" stroke-width="%.2f" paint-order="stroke">%s</text>' % (
            x, y, wide * 4, wide, x + wide * 6, y - wide * 4, wide * 14, wide * 3, s["title"]))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "</svg>")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    prov = west.Province()
    net = Network(prov, lambda x, y: all(prov.is_land(*(a + d for a, d in zip(prov.to_map(x, y), s)))
                                         for s in ((4, 0), (-4, 0), (0, 4), (0, -4))))
    for key, v in net.lines.items():
        wet = sum(not prov.is_land(*prov.to_map(*q)) for q in v["points"])
        print("%-20s %2d -> %2d  %5.1f км  радиус от %.0f м%s" % (key, v["node"], v["next"], sum(
            math.dist(a, b) for a, b in zip(v["points"], v["points"][1:])) / 1e5, curve_radius(v["points"]) / 100, "  В МОРЕ %d" % wet if wet else ""))
    print("петли:", {k: [round(c) for c in prov.to_map(*v)] for k, v in net.loops.items()})
    print("замечания:", net.check() or "нет")
    if len(sys.argv) > 1:
        draw(net, sys.argv[1], *[tuple(map(int, sys.argv[2:6]))] if len(sys.argv) > 5 else [])
