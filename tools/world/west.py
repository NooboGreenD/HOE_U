#!/usr/bin/env python3
"""Весь западный материк одним куском: провинции W01-W06 (docs/41 §6, решения D13 и D14).

  python tools/world/west.py    проверить данные шести карт

Все координаты даны в пикселях карты W05, начало координат UE то же (развязка Бор-Пассажа). Соседняя провинция подключается
своим файлом province_*.py со смещением OFFSET: её данные переводятся сюда, а суша всех карт сшивается без щелей.
Имена (RIVERS, ROADS, ...) те же, что в province_w05.py, поэтому рельеф, пути и поселения считают весь запад сразу.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import province_w01 as w01  # noqa: E402
import province_w02 as w02  # noqa: E402
import province_w03 as w03  # noqa: E402
import province_w04 as w04  # noqa: E402
import province_w05 as w05  # noqa: E402
import province_w06 as w06  # noqa: E402
import w05_districts  # noqa: E402

ROOT, RATIO, ANCHOR = w05.ROOT, w05.RATIO, w05.ANCHOR
BOR, HEATH, SPORE, MEADOW, TAIGA, SNOW, DUNE, BEECH = range(8)        # что растёт: те же числа у UHoeBiomeMap
CODES = ("W05", "W06", "W04", "W03", "W02", "W01")
TITLES = {"W05": "Пепельный бор", "W06": "Лиловая Прибрежь", "W04": "Засевье", "W03": "Угольный Край", "W02": "Мостовые Горы",
          "W01": "Веерная Тайга"}
DATA = {"W06": w06, "W04": w04, "W03": w03, "W02": w02, "W01": w01}
OFFSETS = {"W05": (0, 0), **{code: m.OFFSET for code, m in DATA.items()}}
X_MIN, Y_MIN, X_MAX, Y_MAX = -960, -1012, 1196, 913


def moved(m, q):
    """Точка соседней карты (x, y, ...) в пикселях карты W05; остальные числа не меняются."""
    return (q[0] + m.OFFSET[0], q[1] + m.OFFSET[1]) + tuple(q[2:])


def rounded(poly, passes=2):
    """Срезать углы замкнутого контура (Chaikin): берег без изломов."""
    for _ in range(passes):
        poly = [(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for a, b in zip(poly, poly[1:] + poly[:1]) for k in (0.25, 0.75)]
    return poly


def lines(name):
    return [[moved(m, q) for q in line] for m in DATA.values() for line in getattr(m, name, ())]


def _rivers():
    """Две большие реки W06 начинаются в бору: общая точка связывает их с руслами W05."""
    out = lines("RIVERS")
    for r in out[:2]:
        r.insert(0, min((line[-1] for line in w05.RIVERS), key=lambda q: math.dist(q, r[0])))
    return w05.RIVERS + out


RAILS = w05.RAILS
RIVERS = _rivers()
ROADS = w05.ROADS + lines("ROADS") + [
    [(54, 599), (44, 602)],                                     # тракт из бора в Засевье
    [(118, 620), (118, 608), (103, 598)],                       # тракт из бора в Прибрежь
]
SETTLEMENTS = w05.SETTLEMENTS + [(s[0], *moved(m, s[1:3]), *s[3:]) for m in DATA.values() for s in m.SETTLEMENTS]
KILNS, TAR_PITS = w05.KILNS, w05.TAR_PITS
SHARDS = w05.SHARDS + [moved(m, q) for m in DATA.values() for q in m.SHARDS]
CLIFFS, SEA = lines("CLIFFS"), lines("SEA")
HILLS = [moved(m, q) for m in DATA.values() for q in m.HILLS]
GROVES = [(g[0], *moved(m, g[1:3]), *g[3:]) for m in DATA.values() for g in m.GROVES]
PLACES = [(n, *moved(m, (x, y))) for m in DATA.values() for n, x, y in m.PLACES]
GLADES = [moved(m, q) for m in DATA.values() for q in getattr(m, "GLADES", ())]
FJORDS = [([moved(w01, q) for q in line], half) for line, half in w01.FJORDS]
GLACIERS = [([moved(w01, q) for q in line], half) for line, half in w01.GLACIERS]
DUNES = [moved(w01, q) for q in w01.DUNES]
LAKE, OUTLET = rounded([moved(w03, q) for q in w03.LAKE]), [moved(w03, q) for q in w03.OUTLET]
ISLES = [moved(w03, q) for q in w03.ISLES]
DISTRICTS = [("W05",) + d for d in w05_districts.DISTRICTS] + [
    (code, d[0], d[1], d[2], [moved(m, q) for q in d[3]]) for code, m in DATA.items() for d in m.DISTRICTS]


def inside(poly, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def to_line(q, line):
    best = 1e9
    for a, b in zip(line, line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = min(1.0, max(0.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
        best = min(best, math.hypot(q[0] - a[0] - t * dx, q[1] - a[1] - t * dy))
    return best


class Near:
    """Круги и овалы, которые могут задевать точку: без перебора всех холмов и рощ материка."""

    def __init__(self, items, reach, cell=32):
        self.cell, self.cells = cell, {}
        for it in items:
            x, y, rx, ry = reach(it)
            for i in range(math.floor((x - rx) / cell), math.floor((x + rx) / cell) + 1):
                for j in range(math.floor((y - ry) / cell), math.floor((y + ry) / cell) + 1):
                    self.cells.setdefault((i, j), []).append(it)

    def __call__(self, px, py):
        return self.cells.get((math.floor(px / self.cell), math.floor(py / self.cell)), ())


near_hills = Near(HILLS, lambda h: (h[0], h[1], h[2], h[2]))
near_groves = Near(GROVES, lambda g: (g[1], g[2], 1.2 * g[3] + 3, 1.2 * g[4] + 3))
near_glades = Near(GLADES, lambda g: (g[0], g[1], 1.4 * g[2], 1.4 * g[2]))


class Province(w05.Province):
    """Суша шести провинций, лес и биом в точке; перевод координат унаследован от карты W05."""

    def __init__(self):
        super().__init__()
        self.gw, self.gh = X_MAX - X_MIN, Y_MAX - Y_MIN
        self.zone = bytearray(self.gw * self.gh)        # 0 вне провинций, иначе номер в CODES + 1
        for k, code in enumerate(CODES):
            w, h, rows = (self.w, self.h, self.rows) if code == "W05" else w05.read_png(os.path.join(os.path.dirname(w05.TILE), code + ".png"))
            ox, oy = OFFSETS[code]
            for y, row in enumerate(rows):
                base = (y + oy - Y_MIN) * self.gw + ox - X_MIN
                for x in range(w):
                    if row[x * 4 + 3] > 127 and not self.zone[base + x]:
                        self.zone[base + x] = k + 1
        self._close_gaps()
        for poly in SEA:
            for y in range(int(min(q[1] for q in poly)), int(max(q[1] for q in poly)) + 1):
                for x in range(int(min(q[0] for q in poly)), int(max(q[0] for q in poly)) + 1):
                    if inside(poly, x + 0.5, y + 0.5) and self.zone_at(x, y):
                        self.zone[(y - Y_MIN) * self.gw + x - X_MIN] = 0
        for line, half in FJORDS:
            for y in range(int(min(q[1] for q in line) - half), int(max(q[1] for q in line) + half) + 1):
                for x in range(int(min(q[0] for q in line) - half), int(max(q[0] for q in line) + half) + 1):
                    if to_line((x + 0.5, y + 0.5), line) < half:
                        self.zone[(y - Y_MIN) * self.gw + x - X_MIN] = 0
        self.spore = [[moved(w06, q) for q in r] for r in w06.RIVERS[:2]]      # долины двух больших рек

    def _close_gaps(self, reach=4):
        """Контуры карт сходятся с точностью до пары пикселей: щель между двумя провинциями тоже суша."""
        z, w, ring = self.zone, self.gw, []
        for r in range(1, reach + 1):
            ring += [(i, j) for i in (-r, 0, r) for j in (-r, 0, r) if i or j]
        fill = {}
        for y in range(reach, self.gh - reach):
            row = z[y * w:(y + 1) * w]
            if not any(row):
                continue
            for x in range(reach, w - reach):
                if not row[x]:
                    near = [z[(y + j) * w + x + i] for i, j in ring]
                    kinds = {k for k in near if k}
                    if len(kinds) > 1:
                        fill[y * w + x] = next(k for k in near if k)
        for i, k in fill.items():
            z[i] = k
        self.filled = len(fill)

    def zone_at(self, px, py):
        x, y = int(math.floor(px)) - X_MIN, int(math.floor(py)) - Y_MIN
        return self.zone[y * self.gw + x] if 0 <= x < self.gw and 0 <= y < self.gh else 0

    def code(self, px, py):
        k = self.zone_at(px, py)
        return CODES[k - 1] if k else None

    def is_land(self, px, py):
        return bool(self.zone_at(px, py))

    def forest(self, px, py):
        """Лес бора редеет за границей сам, рощи соседей нарисованы овалами: на стыке провинций нет ступеньки."""
        bor = super().forest(px, py) if -8 < px < self.w + 8 and -8 < py < self.h + 8 else 0.0
        wood = max([bor] + [self._grove(g, px, py) for g in near_groves(px, py)])
        for x, y, r in near_glades(px, py):
            wood *= min(1.0, max(0.0, (math.dist((px, py), (x, y)) / r - 0.8) / 0.4))
        return wood

    @staticmethod
    def mount(px, py):
        """Высота гор карты в точке, см: выше 60 м на севере лежит снег."""
        return sum(h[3] * (1 - min(1.0, math.dist((px, py), h[:2]) / h[2])) for h in near_hills(px, py) if h[2] < 100)

    @staticmethod
    def _grove(g, px, py):
        d = math.hypot((px - g[1]) / (g[3] + 2.0), (py - g[2]) / (g[4] + 2.0))
        return (0.55 if g[0] == "pine" else 0.9) * min(1.0, max(0.0, (1.15 - d) / 0.4))

    def biome(self, px, py):
        """Сосны у границы растут из семян бора, поэтому сосновая роща считается бором."""
        k = self.zone_at(px, py)
        if k < 2:
            return BOR
        if any(g[0] == "pine" and self._grove(g, px, py) > 0.2 for g in near_groves(px, py)):
            return BOR
        code = CODES[k - 1]
        if code == "W01":
            if self.mount(px, py) > 6000 or any(to_line((px, py), line) < half + 2 for line, half in GLACIERS):
                return SNOW
            return DUNE if inside(DUNES, px, py) else TAIGA
        if code == "W02":
            return BEECH
        if code in ("W03", "W04"):
            return MEADOW
        return SPORE if min(to_line((px, py), r) for r in self.spore) < 7.0 else HEATH

    def land_pixels(self, code=None):
        return sum(1 for k in self.zone if k and (code is None or CODES[k - 1] == code))


def check(p):
    bad = []
    for title, group in (("река", RIVERS), ("дорога", ROADS)):
        for line in group:
            bad += ["%s вне суши: %s" % (title, q) for q in line[1:-1] if not p.is_land(*q)]
    bad += ["место вне суши: %s" % (s,) for s in SETTLEMENTS if not p.is_land(*s[1:3])]
    bad += ["место вне суши: %s" % (s,) for s in PLACES + [("Shard", *q) for q in SHARDS] if not p.is_land(*s[1:3])]
    for d in DISTRICTS:
        bad += ["район %s: точка %s не в %s" % (d[2], q, d[0]) for q in d[4] if p.code(*q) != d[0]]
    return bad


def districts(p, step=9, side=5.0):
    """Районы с добавочными точками по обе стороны границ провинций: ближайшая точка тогда меняет хозяина ровно на границе."""
    out = [[*d[:4], list(d[4])] for d in DISTRICTS]
    taken = []
    for y in range(Y_MIN + 1, Y_MAX - 1):
        for x in range(X_MIN + 1, X_MAX - 1):
            a = p.zone_at(x, y)
            b = next((k for k in (p.zone_at(x + 1, y), p.zone_at(x, y + 1)) if k and k != a), 0) if a else 0
            if not b or any(abs(x - q[0]) < step and abs(y - q[1]) < step and math.dist((x, y), q) < step for q in taken):
                continue
            # Направление поперёк границы: от середины своих клеток к середине чужих.
            near = [(i, j, p.zone_at(x + i, y + j)) for i in range(-6, 7) for j in range(-6, 7)]
            mid = [[sum(q[c] for q in near if q[2] == k) / sum(q[2] == k for q in near) for c in (0, 1)] for k in (a, b)]
            n = math.dist(*mid)
            if n < 1.0:
                continue
            taken.append((x, y))
            h = (mid[1][0] - mid[0][0]) / n, (mid[1][1] - mid[0][1]) / n
            for k, s in ((a, -side), (b, side)):
                q = round(x + 0.5 + h[0] * s, 1), round(y + 0.5 + h[1] * s, 1)
                if p.zone_at(*q) == k:
                    own = [d for d in out if d[0] == CODES[k - 1]]
                    min(own, key=lambda d: min(math.dist(q, w) for w in d[4][:8]))[4].append(q)
    return [tuple(d) for d in out]


def border_errors(p, found, step=4):
    """Сколько суши приписано соседней провинции, км²."""
    pts, bad = [(x, y, d[0]) for d in found for x, y in d[4]], 0
    for y in range(Y_MIN, Y_MAX, step):
        for x in range(X_MIN, X_MAX, step):
            c = p.code(x, y)
            bad += bool(c) and min(pts, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)[2] != c
    return bad * (step * w05.KM_PER_PIXEL / RATIO) ** 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    prov = Province()
    km = w05.KM_PER_PIXEL / RATIO
    for c in CODES:
        print(c, TITLES[c], "суша %.1f км²" % (prov.land_pixels(c) * km * km))
    print("сшито точек между провинциями:", prov.filled)
    found = districts(prov)
    print("районов %d, точек %d, приписано не той провинции %.2f км²" % (len(found), sum(len(d[4]) for d in found), border_errors(prov, found)))
    problems = check(prov)
    print("\n".join(problems) or "данные карт согласованы")
    sys.exit(bool(problems))
