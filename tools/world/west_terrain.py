#!/usr/bin/env python3
"""Рельеф западного материка по данным west.py: берег, обрывы, горы, фьорды, ледник, озеро, дюны, долины рек, полотно железной дороги.

  python tools/world/west_terrain.py out.ppm     посчитать рельеф и нарисовать его с тенями

Единицы: сантиметры UE, начало координат в узле путей (Бор-Пассаж), уровень полотна там 0, уровень моря SEA.
Нужна только стандартная библиотека.
"""
import heapq
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import west  # noqa: E402
import west_rails  # noqa: E402
from world_atlas import Atlas  # noqa: E402

SEA = -4500.0
QUAD = 800.0                    # клетка ландшафта
UPSAMPLE = 3                    # высоты считаются через 24 м, между ними сглаживание
COMPONENT = 126 * QUAD          # 1008 м
X0, Y0 = -41 * COMPONENT, -41 * COMPONENT
NX, NY = 61, 55                 # участков по 1008 м
STEP = QUAD * UPSAMPLE
GW, GH = NX * 126 // UPSAMPLE + 1, NY * 126 // UPSAMPLE + 1
LAKE = SEA + 16.0 * (4.0 + sum(math.dist(a, b) for a, b in zip(west.OUTLET, west.OUTLET[1:])))      # уровень озера: выше устья на длину стока
PEAK = 22000.0                  # выше горы сжимаются: предел ландшафта 384 м
MARGIN = 80                     # поля вокруг карты в её пикселях


DUNE_ZONE = west.CODES.index("W01") + 1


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
        self.p = west.Province()
        self._coast()
        self._near_cliff = Nearest([[(*self.p.to_ue(*q), 0.0) for q in c] for c in west.CLIFFS], 40000.0)
        self._near_lake = Nearest([[(*self.p.to_ue(*q), 0.0) for q in west.LAKE + west.LAKE[:1]]], 90000.0)
        self._near_ice = [(Nearest([spline([(*self.p.to_ue(*q[:2]), SEA + q[2]) for q in line], 3000.0)], 60000.0), half * self.p.cm) for line, half in west.GLACIERS]
        self.rivers = self._rivers()
        self._near_river = Nearest(self.rivers, 60000.0)
        self._near_rail = None
        self.rails = self._rails()
        self._near_rail = Nearest(self.rails.values(), 60000.0)
        self.roads = [spline([self.p.to_ue(*q) for q in r], 3000.0) for r in west.ROADS]

    def _coast(self):
        """Расстояние до берега: суша трёх провинций, а за их границей карта мира, потому что соседняя провинция не море."""
        p, atlas = self.p, Atlas(west.ROOT)
        ox, oy = next(s for s in atlas.source["provinces"] if s["id"] == "W05")["offset_px"]
        own = {atlas.ids.index(c) + 1 for c in west.CODES}
        self.x0, self.y0 = west.X_MIN - MARGIN, west.Y_MIN - MARGIN
        self.w, self.h = p.gw + 2 * MARGIN, p.gh + 2 * MARGIN
        land, known = [], {}

        def beyond(u, v):
            k = atlas.label(u, v)
            return k not in own and k != 0 or (k in own and any(
                atlas.label(u + i, v + j) not in own | {0} for i in (-2, 0, 2) for j in (-2, 0, 2)))
        for y in range(self.y0, self.y0 + self.h):
            for x in range(self.x0, self.x0 + self.w):
                ok = p.is_land(x, y)
                if not ok:
                    cell = (x + ox) // 4, (y + oy) // 4
                    if cell not in known:
                        known[cell] = beyond(*cell)
                    ok = known[cell]
                land.append(ok)
        inner, outer = distance_field(land, self.w, self.h), distance_field([not v for v in land], self.w, self.h)
        self.dist = [a - b for a, b in zip(inner, outer)]

    def coast(self, px, py):
        """Пикселей до берега: больше нуля на суше, меньше нуля в море."""
        u, v = min(max(px - self.x0 - 0.5, 0), self.w - 1.001), min(max(py - self.y0 - 0.5, 0), self.h - 1.001)
        i, j = int(u), int(v)
        u, v, k, d = u - i, v - j, j * self.w + i, self.dist
        return (d[k] * (1 - u) + d[k + 1] * u) * (1 - v) + (d[k + self.w] * (1 - u) + d[k + self.w + 1] * u) * v

    def lake(self, x, y):
        """Сантиметров до берега озера: меньше нуля в воде, у острова снова больше нуля."""
        d = self._near_lake(x, y)[0]
        if d >= 90000.0 and not west.inside(self._lake_box, *self.p.to_map(x, y)):
            return d
        px, py = self.p.to_map(x, y)
        if not west.inside(west.LAKE, px, py):
            return d
        return max([-d] + [(r - math.dist((px, py), (ix, iy))) * self.p.cm for ix, iy, r, _ in west.ISLES])

    _lake_box = [(min(q[0] for q in west.LAKE), min(q[1] for q in west.LAKE)), (max(q[0] for q in west.LAKE), min(q[1] for q in west.LAKE)),
                 (max(q[0] for q in west.LAKE), max(q[1] for q in west.LAKE)), (min(q[0] for q in west.LAKE), max(q[1] for q in west.LAKE))]

    def _rivers(self):
        """Вода течёт к устью: высота растёт вместе с длиной пути по руслу от моря или от границы провинции."""
        links, ends = {}, {}
        for line in west.RIVERS:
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
        level = (LAKE - SEA) / 16.0
        shore = [q for q in ends if west.to_line(q, west.LAKE + west.LAKE[:1]) < 8 and q != west.OUTLET[0]]      # реки, впадающие в озеро
        mouths = [q for q in mouths if q not in shore]
        border = [q for q in border if q not in shore]
        up, heap = {}, [(level, q) for q in shore] + [(4.0, q) for q in mouths] + [(inland(q), q) for q in border]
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
        for line in west.RIVERS:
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
        if self.p.zone_at(px, py) == DUNE_ZONE and west.inside(west.DUNES, px, py):     # гряды поперёк ветра с моря
            wave = 1 - abs(2 * noise(x / 60000 + 1.2 * fbm(x / 120000, y / 120000, 2, 33), y / 22000, 31) - 1)
            h += smooth(1, 10, d) * 1500 * wave * wave
        for hx, hy, r, top in west.near_hills(px, py):
            if abs(px - hx) < r and abs(py - hy) < r:
                k = 1 - smooth(0.0, 1.0, math.hypot(px - hx, py - hy) / r)
                wave = 26000 if r < 40 else 52000
                ridge = 1.0 if r >= 100 else 0.55 + 0.9 * abs(fbm(x / wave, y / wave, 3, 90) - 0.5) * 2 + 0.3 * k      # нагорье гладкое, у гор гребни
                h += smooth(2, 12, d) * k * top * ridge
        if h > PEAK:
            h = PEAK + 13000 * (1 - math.exp((PEAK - h) / 13000))
        for near, half in self._near_ice:       # ледник заполняет долину ровным языком
            di, zi = near(x, y)
            if di < 60000:
                zi += 500 * fbm(x / 9000, y / 9000, 2, 51)
                h = h + (zi - h) * (1 - smooth(half, half + 22000, di)) * smooth(0.5, 4, d)
        cliff = self._near_cliff(x, y)[0]
        if cliff < 40000:               # обрыв: берег сразу встаёт стеной
            h = max(h, SEA + 60 + (1 - smooth(9000, 40000, cliff)) * smooth(1.2, 3.0, d) * (2300 + 1400 * fbm(x / 30000, y / 30000, 3, 61)))
        h = max(h, SEA + 60 + 120 * smooth(0, 5, d))
        for s in west.SETTLEMENTS:      # у поселений ровнее
            far = math.dist((px, py), s[1:3])
            if far < 26:
                h += (self._level(s) - h) * (1 - smooth(9, 26, far))
        wide = 60000.0
        if self._near_rail:             # широкая полоса вдоль рельсов подходит к ним без стен и обрывов
            dt, z = self._near_rail(x, y)
            if dt < 60000:
                h = z + (h - z) * smooth(2500, 60000, dt)
                wide = 9000.0 + 51000.0 * smooth(3000, 50000, dt)
        dl = self.lake(x, y)
        if dl < 60000:
            h = self._lakeside(h, dl, x, y)
        dr, z = self._near_river(x, y)
        if dl < 0:
            return h
        return z + 170 + (h - z - 170) * smooth(1800, wide, dr) if dr < wide else h

    def _lakeside(self, h, dl, x, y):
        """Дно озера, пологий берег выше воды, скала острова."""
        if dl < 0:
            return LAKE - 60 - 2200 * smooth(0, 28000, -dl)
        px, py = self.p.to_map(x, y)
        for ix, iy, r, top in west.ISLES:
            if math.dist((px, py), (ix, iy)) < r:
                return LAKE + 60 + top * smooth(0, 0.55 * r * self.p.cm, dl) * (0.85 + 0.3 * fbm(x / 6000, y / 6000, 3, 81))
        floor = LAKE + 60 + 650 * smooth(0, 16000, dl)
        return floor + (max(h, floor) - floor) * smooth(0, 60000, dl) + min(0.0, h - floor) * smooth(30000, 60000, dl)

    def _level(self, s):
        if not hasattr(self, "_levels"):
            self._levels = {}
        if s[0] not in self._levels:
            d = self.coast(*s[1:3])
            self._levels[s[0]] = 0.0 if s[0] == "S1" else SEA + 500 + 3600 * smooth(3, 60, d)
        return self._levels[s[0]]

    def _rails(self):
        """Высоты путей по всей сети сразу: сглаженная земля, уклон до 1,2 %, над рекой не ниже 7 м, перроны и развязки ровные."""
        def fits(x, y):
            return self.coast(*self.p.to_map(x, y)) > 5 and self.lake(x, y) > 5000 and self._near_river(x, y)[0] > 5000
        self.network = net = west_rails.Network(self.p, fits)
        limit, pts, index, links = 0.012, [], {}, []
        for name, line in net.lines.items():
            if name.endswith("_bypass"):
                continue
            ids = []
            for k, q in enumerate(line["points"]):
                end = line["node"] if k == 0 else line["next"] if k == len(line["points"]) - 1 else None
                if end is None or ("node", end) not in index:
                    pts.append(q)
                    links.append([])
                    if end is not None:
                        index["node", end] = len(pts) - 1
                ids.append(len(pts) - 1 if end is None else index["node", end])
            index[name] = ids
            for a, b in zip(ids, ids[1:]):
                links[a].append(b)
                links[b].append(a)
        # Соседние пути идут на одной высоте: связь с ближайшей точкой другого пути.
        cells, beside = {}, []
        for i, q in enumerate(pts):
            cells.setdefault((int(q[0] // 8000), int(q[1] // 8000)), []).append(i)
        for i, q in enumerate(pts):
            own, edge = {i}, [i]
            for _ in range(8):
                edge = [n for e in edge for n in links[e] if n not in own]
                own.update(edge)
            u, v = int(q[0] // 8000), int(q[1] // 8000)
            other = [k for a in (-1, 0, 1) for b in (-1, 0, 1) for k in cells.get((u + a, v + b), ()) if k not in own]
            k = min(other, key=lambda m: math.dist(pts[m], q), default=None)
            w = 1 - smooth(3500, 8000, math.dist(pts[k], q)) if k is not None else 0.0
            beside.append((k, 2.0 * w) if w > 0 else (i, 0.0))
        z = [max(self.ground(x, y), SEA + 500) for x, y in pts]
        for _ in range(320):
            z = [(z[i] + sum(z[n] for n in links[i]) + beside[i][1] * z[beside[i][0]]) / (1 + len(links[i]) + beside[i][1]) for i in range(len(z))]
        for i, (x, y) in enumerate(pts):
            if 0 < self.lake(x, y) < 60000:
                z[i] = max(z[i], LAKE + 500)
            d, water = self._near_river(x, y)
            if d < 4000:
                z[i] = min(max(z[i], water + 700), water + 1300)
        for i, (k, w) in enumerate(beside):
            if w > 1.0:
                links[i].append(k)
                links[k].append(i)
        heap, done = [(v, i) for i, v in enumerate(z)], set()       # опустить высокое до допустимого уклона
        heapq.heapify(heap)
        while heap:
            v, i = heapq.heappop(heap)
            if i in done:
                continue
            done.add(i)
            z[i] = v
            for n in links[i]:
                top = v + limit * math.dist(pts[i], pts[n])
                if n not in done and top < z[n]:
                    z[n] = top
                    heapq.heappush(heap, (top, n))
        self.border_level = level = min(z[index["node", net.nodes["fork"]]], 1600.0)     # выше нельзя: спуски к рекам W06 и W04 стали бы эстакадами
        flat = [((0.0, 0.0), west_rails.HUB_FLAT, 0.0), (self.p.to_ue(*west_rails.BORDER), west_rails.BORDER_FLAT, level)]
        for code in net.stations:
            if code == "home":
                continue
            ids = index[code + "_platform"]
            mid = ids[len(ids) // 2]
            flat.append((pts[mid], west_rails.PLATFORM_HALF, level if code.startswith("border") else z[mid]))
        for c, r, zc in flat[2:] + flat[:2]:
            for i, q in enumerate(pts):
                top = limit * max(0.0, math.dist(q, c) - r)
                z[i] = min(max(z[i], zc - top), zc + top)
        out = {}
        for name, line in net.lines.items():
            ids = index[name.replace("_bypass", "_platform") if name != "home_bypass" else "home"] if name.endswith("_bypass") else index[name]
            out[name] = [(x, y, z[i]) for (x, y), i in zip(line["points"], ids)]
        return out

    def heights(self):
        """Вдали от берега море ровное, поэтому там счёт не нужен."""
        out = []
        for j in range(GH):
            y = Y0 + j * STEP
            for i in range(GW):
                x = X0 + i * STEP
                out.append(self.ground(x, y) if self.coast(*self.p.to_map(x, y)) > -36 else SEA - 3720.0)
        return out


def draw(t, h, path):
    img = bytearray()
    for j in range(GH):
        for i in range(GW):
            v = h[j * GW + i]
            dx = h[j * GW + min(i + 1, GW - 1)] - h[j * GW + max(i - 1, 0)]
            dy = h[min(j + 1, GH - 1) * GW + i] - h[max(j - 1, 0) * GW + i]
            s = min(1.4, max(0.4, 1.0 - (dx + dy) / (2 * STEP) * 4))
            k = min(1.0, max(0.0, (v - SEA) / 30000))
            c = (60, 100, 170) if v < SEA or v < LAKE and t.lake(X0 + i * STEP, Y0 + j * STEP) < 0 else (90 + 130 * k, 130 + 60 * k, 70 + 90 * k)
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
