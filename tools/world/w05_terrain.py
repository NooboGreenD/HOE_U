#!/usr/bin/env python3
"""Рельеф всей провинции W05 по данным province_w05.py: берег, холмы, долины рек, полотно железной дороги.

  python tools/world/w05_terrain.py out.ppm     посчитать рельеф и нарисовать его с тенями

Единицы: сантиметры UE, начало координат в узле путей (Бор-Пассаж), уровень полотна там 0, уровень моря SEA.
Нужна только стандартная библиотека.
"""
import heapq
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import province_w05 as w05  # noqa: E402
import w05_rails  # noqa: E402
from world_atlas import Atlas  # noqa: E402

SEA = -4500.0
QUAD = 800.0                    # клетка ландшафта
UPSAMPLE = 3                    # высоты считаются через 24 м, между ними сглаживание
COMPONENT = 126 * QUAD          # 1008 м
X0, Y0 = -15 * COMPONENT, -13 * COMPONENT
NX, NY = 35, 27                 # участков по 1008 м
STEP = QUAD * UPSAMPLE
GW, GH = NX * 126 // UPSAMPLE + 1, NY * 126 // UPSAMPLE + 1
MARGIN = 80                     # поля вокруг карты в её пикселях


def _hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, seed):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(x, y, octaves, seed):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total += amp * noise(x, y, seed + o * 17)
        norm += amp
        amp *= 0.5
        x, y = x * 2.03, y * 2.03
    return total / norm


def smooth(a, b, v):
    t = min(1.0, max(0.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def distance_field(inside, w, h):
    """Расстояние в клетках до ближайшей клетки, где inside ложно (два прохода)."""
    inf, r2 = 1e6, math.sqrt(2)
    d = [inf if v else 0.0 for v in inside]
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if d[i]:
                if x:
                    d[i] = min(d[i], d[i - 1] + 1)
                if y:
                    d[i] = min(d[i], d[i - w] + 1, d[i - w - 1] + r2 if x else inf, d[i - w + 1] + r2 if x < w - 1 else inf)
    for y in range(h - 1, -1, -1):
        for x in range(w - 1, -1, -1):
            i = y * w + x
            if d[i]:
                if x < w - 1:
                    d[i] = min(d[i], d[i + 1] + 1)
                if y < h - 1:
                    d[i] = min(d[i], d[i + w] + 1, d[i + w + 1] + r2 if x < w - 1 else inf, d[i + w - 1] + r2 if x else inf)
    return d


def spline(pts, spacing):
    """Плавная кривая через точки (Catmull-Rom), шаг около spacing; работает с любым числом координат."""
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        n = max(1, round(math.dist(p1[:2], p2[:2]) / spacing))
        for k in range(n):
            t = k / n
            out.append(tuple(b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(map(float, pts[-1]))]


class Nearest:
    """(расстояние, высота) ближайшей точки линий в пределах reach."""

    def __init__(self, lines, reach):
        self.reach, self.cells = reach, {}
        for line in lines:
            for a, b in zip(line, line[1:]):
                for i in range(int((min(a[0], b[0]) - reach) // reach), int((max(a[0], b[0]) + reach) // reach) + 1):
                    for j in range(int((min(a[1], b[1]) - reach) // reach), int((max(a[1], b[1]) + reach) // reach) + 1):
                        self.cells.setdefault((i, j), []).append((a, b))

    def __call__(self, x, y):
        best, z = self.reach ** 2, 0.0
        for a, b in self.cells.get((int(x // self.reach), int(y // self.reach)), ()):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
            d = (x - a[0] - t * dx) ** 2 + (y - a[1] - t * dy) ** 2
            if d < best:
                best, z = d, a[2] + (b[2] - a[2]) * t
        return math.sqrt(best), z


class Terrain:
    def __init__(self):
        self.p = w05.Province()
        self._coast()
        self.rivers = self._rivers()
        self._near_river = Nearest(self.rivers, 60000.0)
        self._near_rail = None
        self.rails = self._rails()
        self._near_rail = Nearest(self.rails.values(), 60000.0)
        self.roads = [spline([self.p.to_ue(*q) for q in r], 3000.0) for r in w05.ROADS]

    def _coast(self):
        """Расстояние до берега по карте провинции, а за её границей по карте мира: соседняя провинция не море."""
        p, atlas = self.p, Atlas(w05.ROOT)
        src = next(s for s in atlas.source["provinces"] if s["id"] == "W05")
        ox, oy = src["offset_px"]
        own = atlas.ids.index("W05") + 1
        self.w, self.h = p.w + 2 * MARGIN, p.h + 2 * MARGIN
        land = []
        for y in range(-MARGIN, p.h + MARGIN):
            for x in range(-MARGIN, p.w + MARGIN):
                ok = p.is_land(x, y)
                if not ok:
                    u, v = int((x + ox) // 4), int((y + oy) // 4)
                    k = atlas.label(u, v)
                    ok = k not in (0, own) or (k == own and any(
                        atlas.label(u + i, v + j) not in (0, own) for i in (-2, 0, 2) for j in (-2, 0, 2)))
                land.append(ok)
        inner, outer = distance_field(land, self.w, self.h), distance_field([not v for v in land], self.w, self.h)
        self.dist = [a - b for a, b in zip(inner, outer)]

    def coast(self, px, py):
        """Пикселей до берега: больше нуля на суше, меньше нуля в море."""
        u, v = min(max(px + MARGIN - 0.5, 0), self.w - 1.001), min(max(py + MARGIN - 0.5, 0), self.h - 1.001)
        i, j = int(u), int(v)
        u, v, k, d = u - i, v - j, j * self.w + i, self.dist
        return (d[k] * (1 - u) + d[k + 1] * u) * (1 - v) + (d[k + self.w] * (1 - u) + d[k + self.w + 1] * u) * v

    def _rivers(self):
        """Вода течёт к устью: высота растёт вместе с длиной пути по руслу от моря или от границы провинции."""
        links, ends = {}, {}
        for line in w05.RIVERS:
            for a, b in zip(line, line[1:]):
                links.setdefault(a, []).append(b)
                links.setdefault(b, []).append(a)
            for q in (line[0], line[-1]):
                ends[q] = line
        mouths = [q for q in ends if len(links[q]) == 1 and self.coast(*q) < 9]
        # Через границу с соседней провинцией река уходит дальше вглубь суши, поэтому вода там уже высоко.
        border = [q for q in ends if len(links[q]) == 1 and q not in mouths and not self._inside(q, 9)]

        def inland(q):
            return 4.0 + 170.0 * smooth(3, 60, self.coast(*q))
        up, heap = {}, [(4.0, q) for q in mouths] + [(inland(q), q) for q in border]
        heapq.heapify(heap)

        def flood():
            while heap:
                d, q = heapq.heappop(heap)
                if q in up:
                    continue
                up[q] = d
                for n in links[q]:
                    if n not in up:
                        heapq.heappush(heap, (d + math.dist(q, n), n))
        flood()
        while len(up) < len(links):     # река кончается на равнине: устьем служит конец, ближний к берегу
            q = min((e for e in ends if e not in up), key=lambda e: self.coast(*e))
            heap.append((inland(q), q))
            flood()
        self.mouths = mouths
        out = []
        for line in w05.RIVERS:
            pts = [(*q, SEA + 16.0 * up[q]) for q in line]
            for at in (0, -1):
                if line[at] in mouths:      # русло доходит до моря
                    a, b = line[at], line[1 if at == 0 else -2]
                    k = 12.0 / math.dist(a, b)
                    tail = (a[0] + (a[0] - b[0]) * k, a[1] + (a[1] - b[1]) * k, SEA)
                    pts = [tail] + pts if at == 0 else pts + [tail]
            out.append(spline([(*self.p.to_ue(x, y), z) for x, y, z in pts], 2400.0))
        return out

    def _inside(self, q, r):
        return all(self.p.is_land(q[0] + i, q[1] + j) for i in (-r, 0, r) for j in (-r, 0, r))

    def ground(self, x, y):
        """Земля без русел и полотна (их прорезает ландшафт на клетке 8 м)."""
        px, py = self.p.to_map(x, y)
        d = self.coast(px, py) + 5.0 * (fbm(x / 30000, y / 30000, 2, 5) - 0.5)
        if d < 0:
            return SEA - 120 - 3600 * smooth(0, 30, -d)
        h = SEA + 60 + 400 * smooth(0, 5, d) + 3600 * smooth(3, 60, d)
        wood = self.p.forest(px, py)
        h += smooth(4, 45, d) * (15000 * (fbm(x / 230000, y / 230000, 3, 40) - 0.42) + 3200 * wood * fbm(x / 70000, y / 70000, 3, 71))
        h += smooth(1, 14, d) * 900 * fbm(x / 14000, y / 14000, 3, 3)
        h = max(h, SEA + 60 + 120 * smooth(0, 5, d))
        for s in w05.SETTLEMENTS:      # у поселений ровнее
            far = math.dist((px, py), s[1:3])
            if far < 26:
                h += (self._level(s) - h) * (1 - smooth(9, 26, far))
        wide = 60000.0
        if self._near_rail:             # широкая полоса вдоль рельсов подходит к ним без стен и обрывов
            dt, z = self._near_rail(x, y)
            if dt < 60000:
                h = z + (h - z) * smooth(2500, 60000, dt)
                wide = 9000.0 + 51000.0 * smooth(3000, 50000, dt)
        dr, z = self._near_river(x, y)
        return z + 170 + (h - z - 170) * smooth(1800, wide, dr) if dr < wide else h

    def _level(self, s):
        if not hasattr(self, "_levels"):
            self._levels = {}
        if s[0] not in self._levels:
            d = self.coast(*s[1:3])
            self._levels[s[0]] = 0.0 if s[0] == "S1" else SEA + 500 + 3600 * smooth(3, 60, d)
        return self._levels[s[0]]

    def _rails(self):
        """Высоты путей: сглаженная земля, уклон до 1,2 %, над рекой не ниже 7 м, у развязки ровно 0."""
        def fits(x, y):
            return self.coast(*self.p.to_map(x, y)) > 5 and self._near_river(x, y)[0] > 5000
        self.network = net = w05_rails.Network(self.p, fits)
        limit, out, arms = 0.012, {}, {}
        for name, line in net.lines.items():
            if name.startswith("home"):
                out[name] = [(x, y, 0.0) for x, y in line["points"]]
        for arm in net.loops:
            parts = [net.lines[arm + k]["points"] for k in ("_out", "_platform", "_back")]
            pts = parts[0] + parts[1][1:] + parts[2][1:]
            z = [max(self.ground(x, y), SEA + 500) for x, y in pts]
            z = [sum(z[max(0, i - 30):i + 31]) / len(z[max(0, i - 30):i + 31]) for i in range(len(z))]
            for i, (x, y) in enumerate(pts):
                d, water = self._near_river(x, y)
                if d < 4000:
                    z[i] = min(max(z[i], water + 700), water + 1300)
            # Соседние пути идут на одной высоте.
            cells = {}
            for i, q in enumerate(pts):
                cells.setdefault((int(q[0] // 8000), int(q[1] // 8000)), []).append(i)
            level = []
            for i, q in enumerate(pts):
                u, v = int(q[0] // 8000), int(q[1] // 8000)
                other = [k for a in (-1, 0, 1) for b in (-1, 0, 1) for k in cells.get((u + a, v + b), ()) if abs(k - i) > 60]
                k = min(other, key=lambda m: math.dist(pts[m], q), default=None)
                w = 0.5 * (1 - smooth(3500, 8000, math.dist(pts[k], q))) if k is not None else 0.0
                level.append(z[i] + ((z[k] - z[i]) * w if w else 0.0))
            z = level
            for order in (range(1, len(z)), range(len(z) - 2, -1, -1)):     # опустить высокое до допустимого уклона
                for i in order:
                    j = i - 1 if order.step > 0 else i + 1
                    z[i] = min(z[i], z[j] + limit * math.dist(pts[i], pts[j]))
            # Развязка лежит на высоте 0, перрон станции ровный.
            mid = len(parts[0]) - 1 + len(parts[1]) // 2
            for c, r, zc in ((pts[mid], w05_rails.PLATFORM_HALF, z[mid]), ((0.0, 0.0), w05_rails.HUB_FLAT, 0.0)):
                for i, q in enumerate(pts):
                    top = limit * max(0.0, math.dist(q, c) - r)
                    z[i] = min(max(z[i], zc - top), zc + top)
            a, b = len(parts[0]), len(parts[0]) + len(parts[1]) - 1
            full = [(x, y, v) for (x, y), v in zip(pts, z)]
            arms[arm] = full
            out[arm + "_out"], out[arm + "_platform"], out[arm + "_back"] = full[:a], full[a - 1:b], full[b - 1:]
            out[arm + "_bypass"] = [(x, y, q[2]) for (x, y), q in zip(net.lines[arm + "_bypass"]["points"], full[a - 1:b])]
        return out

    def heights(self):
        return [self.ground(X0 + i * STEP, Y0 + j * STEP) for j in range(GH) for i in range(GW)]


def draw(t, h, path):
    img = bytearray()
    for j in range(GH):
        for i in range(GW):
            v = h[j * GW + i]
            dx = h[j * GW + min(i + 1, GW - 1)] - h[j * GW + max(i - 1, 0)]
            dy = h[min(j + 1, GH - 1) * GW + i] - h[max(j - 1, 0) * GW + i]
            s = min(1.4, max(0.4, 1.0 - (dx + dy) / (2 * STEP) * 4))
            k = min(1.0, max(0.0, (v - SEA) / 14000))
            c = (60, 100, 170) if v < SEA else (90 + 130 * k, 130 + 60 * k, 70 + 90 * k)
            img += bytes(min(255, int(q * s)) for q in c)
    for lines, c in ((t.rivers, (20, 60, 255)), (t.roads, (240, 210, 60)), (t.rails.values(), (220, 0, 0))):
        for line in lines:
            for q in line:
                i, j = round((q[0] - X0) / STEP), round((q[1] - Y0) / STEP)
                if 0 <= i < GW and 0 <= j < GH:
                    img[(j * GW + i) * 3:(j * GW + i) * 3 + 3] = bytes(c)
    with open(path, "wb") as f:
        f.write(b"P6 %d %d 255\n" % (GW, GH) + img)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    terrain = Terrain()
    grid = terrain.heights()
    print("замечания к путям:", terrain.network.check() or "нет")
    for x in terrain.rails.values():
        for q in x:
            d, water = terrain._near_river(q[0], q[1])
            if d < 1500 and q[2] < water + 400:
                print("мост низко над водой: %.0f см, точка %.0f %.0f" % (q[2] - water, q[0], q[1]))
    print("grid %dx%d, heights %.0f..%.0f cm" % (GW, GH, min(grid), max(grid)))
    for name, r in terrain.rails.items():
        steep = max(abs(b[2] - a[2]) / math.dist(a[:2], b[:2]) for a, b in zip(r, r[1:]) if a[:2] != b[:2])
        gap = [q[2] - terrain.ground(q[0], q[1]) for q in r]
        print(name, "z %.0f..%.0f" % (min(q[2] for q in r), max(q[2] for q in r)), "grade %.3f" % steep, "fill %.0f cut %.0f" % (max(gap), min(gap)))
    if len(sys.argv) > 1:
        draw(terrain, grid, sys.argv[1])
