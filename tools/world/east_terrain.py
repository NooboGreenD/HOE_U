#!/usr/bin/env python3
"""Рельеф и пути E09 и островов пролива по данным east.py (docs/41 §6.11).

  python tools/world/east_terrain.py out     посчитать, проверить и нарисовать out_e09.ppm и out_isles.ppm

Поморье низкое: топи, протоки, реки, озеро и каналы Пристани прорезаны ниже моря, поэтому вода в них та же, что в проливе.
Единицы и начало координат те же, что у west_terrain.py.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import east  # noqa: E402
import west_rails as wr  # noqa: E402
from west_terrain import COMPONENT, QUAD, SEA, STEP, UPSAMPLE, Nearest, distance_field, fbm, smooth, spline  # noqa: E402
from world_atlas import Atlas  # noqa: E402
import west  # noqa: E402

DEPTH = SEA - 3720.0            # ровное дно вдали от берега, как на западе
RAIL = SEA + 650.0              # полотно над топью
MARGIN = 90


class Grid:
    """Прямоугольник ландшафта: целое число участков по 1008 м."""

    def __init__(self, x0, y0, nx, ny):
        self.x0, self.y0, self.nx, self.ny = x0, y0, nx, ny
        self.gw, self.gh = nx * 126 // UPSAMPLE + 1, ny * 126 // UPSAMPLE + 1
        self.size = nx * COMPONENT, ny * COMPONENT

    def points(self):
        for j in range(self.gh):
            for i in range(self.gw):
                yield self.x0 + i * STEP, self.y0 + j * STEP

    def holds(self, x, y, pad=0.0):
        return self.x0 + pad < x < self.x0 + self.size[0] - pad and self.y0 + pad < y < self.y0 + self.size[1] - pad


class Network(wr.Network):
    """Три двухпутные ветки сходятся в Поморской Стрелке: север (E03), юг (E12) и Пристань. Каждая кончается разворотной петлёй.

    С любой ветки можно уйти на две другие: треугольник ref-103. Вечный Состав сюда пока не ходит, сеть ждёт Переправы."""
    ARMS = {
        "north": ("на север, к E03", [(408, 396), (400, 382), (384, 364), (369, 345), (361, 320), (358, 290), (359, 255), (363, 215), (370, 185), (386, 160), (408, 138), (424, 118),
                                      (429, 96), (424, 76)], []),
        "south": ("на юг, к E12", [(410, 470), (405, 490), (388, 512), (368, 535), (358, 555), (360, 580), (365, 610), (368, 640), (370, 670), (377, 700), (389, 735), (403, 768),
                                   (420, 795)], [("most", "Мглицкий Мост", (363, 598), False)]),
        "west": ("к Мглистой Пристани", [(375, 437), (355, 426), (330, 410), (305, 401), (280, 403), (255, 415), (228, 433), (200, 444), (170, 444), (140, 438), (112, 441), (92, 442),
                                         (78, 436), (71, 424), (69.5, 410), (69.5, 396)],
                 [("pristan", "Крановая Галерея", (69.5, 414), False), ("shlyuz", "Ряжевый Шлюз", (242, 424), True), ("strelka", "Поморская Стрелка", (345, 419), True)]),
    }
    LINKS = [("north", "south", [(412, 415), (414, 435), (413, 455)]), ("south", "north", [(416, 455), (417, 435), (415, 415)]),
             ("north", "west", [(407, 412), (400, 428), (388, 438)]), ("west", "north", [(392, 438), (404, 427), (410, 410)]),
             ("south", "west", [(408, 455), (401, 442), (389, 438)]), ("west", "south", [(390, 441), (401, 445), (408, 458)])]

    def __init__(self, province, first):
        """first: номер первой стрелки. Обе сети лежат в одном AHoeRailNetwork, запад занимает номера до first."""
        self.p, self.first = province, first
        self.lines, self.stations, self.loops, self.nodes, self.ends, self.switches = {}, {}, {}, {}, {}, {}
        for name, (title, axis, stops) in self.ARMS.items():
            self._arm_to(name, title, axis, stops)
        for a, b, way in self.LINKS:
            self._link("e_%s_%s" % (a, b), self.ARMS[b][0], a + "_in", b + "_out", [self.at(q) for q in way])

    def at(self, q):
        return self.p.to_ue(*east.moved(q))

    def node(self, name):
        return self.nodes.setdefault(name, self.first + len(self.nodes))

    def _arm_to(self, name, title, axis, stops):
        axis = wr.relax([self.at(q) for q in axis])
        h = wr.unit(axis[-4], axis[-1])
        out, back = wr.offset(axis, -wr.GAUGE / 2), wr.offset(axis, lambda k: wr.GAUGE / 2 + wr.GAUGE * self._bump(k, len(axis) - 1, 25))[::-1]
        ring, self.loops[name] = wr.balloon(out[-1], back[0], h, -1)
        line, marks = self._stops(wr.relax(out + ring + back), [(c, east.moved(q)) for c, _, q, _ in stops], [b for *_, b in stops] or None)
        self._chain("e_" + name, title, line, marks, name + "_out", name + "_in", "E09", {c: t for c, t, _, _ in stops})
        if not stops:
            self.lines["e_" + name] = self.lines.pop("e_%s_back" % name)

    def _link(self, name, title, a, b, way, plain=False):
        """Кривые треугольника короткие: у стрелок прямая длиннее, чем на западе, иначе виден излом."""
        (pa, ha), (pb, hb) = self.ends[a], self.ends[b]
        pts = [wr.move(pa, ha, k * wr.SPACING) for k in range(6)] + list(way) + [wr.move(pb, hb, -k * wr.SPACING) for k in range(5, -1, -1)]
        line = wr.relax(pts, 8, 3)
        line[0], line[-1] = pa, pb
        self._add(name, title, a, b, line)

    def route(self, choice):
        return []       # маршрутов от Бор-Пассажа здесь нет


class Terrain:
    """E09. Имена те же, что у west_terrain.Terrain: этим пользуются планировки поселений."""

    def __init__(self, first=100):
        p = self.p = east.Province()
        x0, y0 = p.to_ue(*east.moved((-62, -34)))
        self.grid = Grid(x0, y0, 18, 27)
        self._coast()
        self.rivers = [spline([(*p.to_ue(*east.moved(q)), SEA) for q in line], 2400.0) for line, _ in east.RIVERS]
        self.river_half = [half * 100.0 for _, half in east.RIVERS]
        self._rivers = [(Nearest([line], 60000.0), half) for line, half in zip(self.rivers, self.river_half)]
        self.roads = [spline([p.to_ue(*east.moved(q)) for q in r], 3000.0) for r in east.ROADS]
        self._near_road = Nearest([[(x, y, 0.0) for x, y in r] for r in self.roads], 9000.0)
        self.network = Network(p, first)
        self.rails = {n: [(x, y, self.rail_level(y)) for x, y in line["points"]] for n, line in self.network.lines.items()}
        self._near_rail = Nearest(self.rails.values(), 60000.0)

    def _coast(self):
        """Пикселей до берега: суша E09, а за её границей карта мира, потому что соседняя провинция не море."""
        p, atlas = self.p, Atlas(west.ROOT)
        ox, oy = next(s for s in atlas.source["provinces"] if s["id"] == "W05")["offset_px"]
        own = atlas.ids.index(east.CODE) + 1
        self.x0, self.y0 = east.OFFSET[0] - MARGIN, east.OFFSET[1] - MARGIN
        self.w, self.h = p.w + 2 * MARGIN, p.h + 2 * MARGIN
        land, known = [], {}

        def beyond(u, v):
            near = {atlas.label(u + i, v + j) for i in (-2, 0, 2) for j in (-2, 0, 2)}
            return atlas.label(u, v) not in (0, own) or atlas.label(u, v) == own and bool(near - {0, own})
        for y in range(self.y0, self.y0 + self.h):
            for x in range(self.x0, self.x0 + self.w):
                ok = p.is_land(x, y)
                if not ok and not any(west.inside(s, x - east.OFFSET[0], y - east.OFFSET[1]) for s in east.SEA):
                    cell = (x + ox) // 4, (y + oy) // 4
                    if cell not in known:
                        known[cell] = beyond(*cell)
                    ok = known[cell]
                land.append(ok)
        inner, outer = distance_field(land, self.w, self.h), distance_field([not v for v in land], self.w, self.h)
        self.dist = [a - b for a, b in zip(inner, outer)]

    def coast(self, px, py):
        u, v = min(max(px - self.x0 - 0.5, 0), self.w - 1.001), min(max(py - self.y0 - 0.5, 0), self.h - 1.001)
        i, j = int(u), int(v)
        u, v, k, d = u - i, v - j, j * self.w + i, self.dist
        return (d[k] * (1 - u) + d[k + 1] * u) * (1 - v) + (d[k + self.w] * (1 - u) + d[k + self.w + 1] * u) * v

    def lake(self, x, y):
        return 1e9              # озеро Оттиск стоит на уровне моря, отдельной глади нет

    def _near_river(self, x, y):
        """Как на западе: у широкой Мглицы расстояние считается от её кромки плюс 9 м."""
        return min(near(x, y)[0] - half + 900.0 for near, half in self._rivers), SEA

    def rail_level(self, y):
        """Высота полотна зависит только от широты: соседние пути и развязка всегда вровень. К холмам подъём 0,7 %, у моста через Мглицу горб."""
        ty = self.p.to_map(0, y)[1] - east.OFFSET[1]
        return RAIL + 2600.0 * (1 - smooth(110, 335, ty)) + 420.0 * (smooth(490, 530, ty) - smooth(560, 600, ty))

    def ground(self, x, y):
        px, py = self.p.to_map(x, y)
        d = self.coast(px, py) + 3.0 * (fbm(x / 26000, y / 26000, 2, 5) - 0.5)
        if d < 0:
            return SEA - 120 - 3600 * smooth(0, 30, -d)
        dry = SEA + 110 + 330 * smooth(0, 4, d) + smooth(1, 8, d) * (620 * fbm(x / 60000, y / 60000, 3, 301) + 170 * fbm(x / 9000, y / 9000, 2, 302))
        m = self.p.marsh(px, py) * smooth(2, 9, d)
        h = dry
        if m > 0.02:            # протоки лентами, между ними кочкарник чуть выше воды и круглые окна
            lane = abs(2 * fbm(x / 52000, y / 52000, 3, 311) - 1)
            pool = smooth(0.60, 0.70, fbm(x / 13000, y / 13000, 2, 312))
            wet = SEA - 170 + 330 * smooth(0.02, 0.13, lane) + 110 * (fbm(x / 6000, y / 6000, 2, 313) - 0.4) - 260 * pool
            h += (wet - h) * smooth(0.25, 0.65, m)
        k = self.p.heath(px, py)
        if k > 0:
            h += smooth(0, 45, k) * smooth(1, 14, d) * (2400 + 5600 * fbm(x / 110000, y / 110000, 3, 321) + 900 * fbm(x / 24000, y / 24000, 3, 322))
        lx, ly, water, crest, foot = east.LAKE
        r = math.dist((px, py), east.moved((lx, ly))) * self.p.cm / 100.0
        if r < foot + 60:       # кратер: вода, кольцевой вал, посередине остров
            wall = 1300 * smooth(water, crest, r) * (1 - smooth(crest, foot, r)) * (0.8 + 0.4 * fbm(x / 9000, y / 9000, 2, 331))
            h = max(h, SEA + 140) + wall if r > water else SEA - 60 - 480 * smooth(0, 70, water - r)
            if r < 75:
                h = max(h, SEA - 400 + 800 * (1 - smooth(38, 75, r)))
        if math.dist((px, py), east.moved(east.HARBOUR)) < 24:
            h = max(h, SEA + 300)
        road = self._near_road(x, y)[0]
        if road < 7000:         # тракт идёт по гати
            h = max(h, SEA + 210 - 420 * smooth(900, 5000, road))
        dt, z = self._near_rail(x, y)
        if dt < 14000:
            h = z + (h - z) * smooth(1800, 14000, dt)
        for near, half in self._rivers:
            dr = near(x, y)[0]
            if dr < half + 3600:
                h += (min(h, SEA - 380) - h) * (1 - smooth(half * 0.55, half + 700, dr))
        return h

    def heights(self):
        return [self.ground(x, y) if self.coast(*self.p.to_map(x, y)) > -36 else DEPTH for x, y in self.grid.points()]


class Isles:
    """Пять островов пролива на своём малом ландшафте."""

    def __init__(self):
        self.p = east.Province()
        self.rivers, self.roads, self.rails, self.network = [], [], {}, None
        (cx, cy), (ux, uy) = east.isle_axis()
        self.angle = math.atan2(uy, ux)
        x, y = self.p.to_ue(cx, cy)
        self.grid = Grid(x - 3 * COMPONENT, y - 2 * COMPONENT, 6, 4)
        self.isles = [(name, *self.p.to_ue(a, b), rx * 100.0, ry * 100.0, top) for name, a, b, rx, ry, top in east.isles()]

    def off(self, x, y):
        """(сантиметров от берега вглубь ближайшего острова, он сам); в море меньше нуля."""
        best = None
        for isle in self.isles:
            c, s = math.cos(self.angle), math.sin(self.angle)
            u, v = (x - isle[1]) * c + (y - isle[2]) * s, -(x - isle[1]) * s + (y - isle[2]) * c
            q = math.hypot(u / isle[3], v / isle[4])
            d = (1 - q) * min(isle[3], isle[4]) * (1.0 if q < 1 else 1.3)
            if best is None or d > best[0]:
                best = d, isle
        return best[0] + 5200 * (fbm(x / 15000, y / 15000, 3, 351) - 0.5), best[1]

    def ground(self, x, y):
        d, isle = self.off(x, y)
        if d < 0:
            return SEA - 150 - 3570 * smooth(0, 26000, -d)
        rock = fbm(x / 8000, y / 8000, 3, 352)
        if isle[0] == "Таможенный остров":      # вокруг скалы, наверху ровная терраса под форт и посёлок
            return SEA + 120 + isle[5] * smooth(400, 5200, d) * 0.8 + 380 * rock * smooth(300, 3000, d)
        return SEA + 120 + isle[5] * smooth(200, 0.8 * min(isle[3], isle[4]), d) * (0.65 + 0.7 * rock)

    def coast(self, px, py):
        return self.off(*self.p.to_ue(px, py))[0] / self.p.cm

    def lake(self, x, y):
        return 1e9

    def _near_river(self, x, y):
        return 1e9, SEA

    _near_rail = _near_river

    def heights(self):
        return [self.ground(x, y) for x, y in self.grid.points()]


def draw(t, h, path):
    g, img = t.grid, bytearray()
    for j in range(g.gh):
        for i in range(g.gw):
            v = h[j * g.gw + i]
            dx = h[j * g.gw + min(i + 1, g.gw - 1)] - h[j * g.gw + max(i - 1, 0)]
            dy = h[min(j + 1, g.gh - 1) * g.gw + i] - h[max(j - 1, 0) * g.gw + i]
            s = min(1.4, max(0.5, 1.0 - (dx + dy) / (2 * STEP) * 5))
            k = min(1.0, max(0.0, (v - SEA) / 7000))
            c = (60, 100, 170) if v < SEA else (100 + 110 * k, 130 + 40 * k, 80 + 60 * k)
            img += bytes(min(255, int(q * s)) for q in c)
    for lines, c in ((t.roads, (240, 210, 60)), (t.rails.values(), (220, 0, 0))):
        for q in (q for line in lines for q in line):
            i, j = round((q[0] - g.x0) / STEP), round((q[1] - g.y0) / STEP)
            if 0 <= i < g.gw and 0 <= j < g.gh:
                img[(j * g.gw + i) * 3:(j * g.gw + i) * 3 + 3] = bytes(c)
    with open(path, "wb") as f:
        f.write(b"P6 %d %d 255\n" % (g.gw, g.gh) + img)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    land, bad = Terrain(), []
    for name, line in land.network.lines.items():
        print("%-18s %d -> %d %5.1f км, радиус от %.0f м" % (name, line["node"], line["next"], sum(math.dist(a, b) for a, b in zip(line["points"], line["points"][1:])) / 1e5,
                                                             wr.curve_radius(line["points"]) / 100))
        wet = [q for q in line["points"] if land.coast(*land.p.to_map(*q)) < 2 or not land.grid.holds(*q, 20000)]
        bad += ["%s у моря или у края: %d точек, %s" % (name, len(wet), [round(a - b) for a, b in zip(land.p.to_map(*wet[0]), east.OFFSET)])] if wet else []
        r = land.rails[name]
        steep = max(abs(b[2] - a[2]) / math.dist(a[:2], b[:2]) for a, b in zip(r, r[1:]))
        bad += ["%s: уклон %.3f" % (name, steep)] if steep > 0.013 else []
    bad += land.network.check()
    for t, name in ((land, "e09"), (Isles(), "isles")):
        grid = t.heights()
        print("%s: %d x %d, высоты %.0f..%.0f см" % (name, t.grid.gw, t.grid.gh, min(grid), max(grid)))
        if len(sys.argv) > 1:
            draw(t, grid, "%s_%s.ppm" % (sys.argv[1], name))
    print("\n".join(bad) or "пути без тупиков, замечаний нет")
    sys.exit(bool(bad))
