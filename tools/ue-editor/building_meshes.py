"""Модели зданий с интерьером по планировкам tools/world/buildings.py (правило: docs/41 §5.5).

Здание состоит из двух моделей. Оболочка: наружные стены, крыша, крыльцо. Нутро: полы, перегородки, лестницы, мебель; вдали оно не рисуется.
Сборка идёт в осях плана, в конце модель поворачивается входом на +X.
"""
import math

import build_kit_meshes as kit
import building_furniture as furniture
import buildings as bp
import dress_borpassazh_level as base

Mesh = base.Mesh
FLOOR, DEEP = 36.0, -260.0                      # пол над землёй: игрок поднимается без прыжка; фундамент уходит в склон
# Здание: стены по этажам, перегородки, крыша (участки в модулях: x, y, ширина, глубина, число скатных пролётов), знак.
SKIN = {
    "w-bor-izba": dict(walls=["log"], inner="plank", roof=[(0, 0, 4, 3, 1)], chimney="PaintCream"),
    "arch-tavern": dict(walls=["stone", "frame"], inner="cream", roof=[(0, 0, 8, 6, 2)], sign="mug"),
    "arch-shop": dict(walls=["frame"], inner="cream", roof=[(0, 0, 3, 4, 1)], sign="scales"),
    "arch-infirmary": dict(walls=["frame"], inner="cream", roof=[(0, 0, 8, 5, 2)], sign="flask"),
    "arch-chapel": dict(walls=["white"], inner="cream", roof=[(0, 4.5, 6, 1.5, 1), (1.5, 0, 3, 1, 1)], dome=(0, 1, 6, 3.5), sign="ark"),
    "arch-forge": dict(walls=["stone"], inner="plank", roof=[(0, 0, 6, 4, 1)], sign="hammer", low=True),
    "arch-warehouse": dict(walls=["plank"], inner="plank", roof=[(0, 0, 8, 4, 1)], low=True),
    "w-kapishche-hostel": dict(walls=["log"], inner="plank", roof=[(0, 0, 6, 4, 2)], sign="ark"),
    "w-bor-tar": dict(walls=["plank"], inner="plank", roof=[(2, 0, 4, 3, 1)], low=True),
    "w-bor-raft-office": dict(walls=["log"], inner="plank", roof=[(0, 0, 4, 2, 1)]),
    # Вокзалы: один кит, у каждой провинции своя кожа (docs/23 §4). tint: замена материалов оболочки, cover: кровля вместо досок с хвоей.
    "st-home": dict(walls=["stone", "frame"], inner="cream", roof=[(0, 0, 9, 2.5, 1)], cover="Tar", needles=True),
    "st-west": dict(walls=["plank"], inner="plank", roof=[(0, 0, 6, 2.5, 1)], tint={"Timber": "Tar"}, needles=True, cover="Timber"),
    "st-north_east": dict(walls=["log"], inner="plank", roof=[(0, 0, 6, 2.5, 1)], needles=True, cover="Timber"),
    "st-south": dict(walls=["frame"], inner="cream", roof=[(0, 0, 6, 2.5, 1)], cover="Tar", needles=True),
    "st-border": dict(walls=["stone", "log"], inner="plank", roof=[(0, 0, 9, 2.5, 1)], cover="GreyWood", low=True),
    "st-border_small": dict(walls=["log"], inner="plank", roof=[(0, 0, 6, 2.5, 1)], cover="GreyWood", low=True),
    "st-ford": dict(walls=["plank"], inner="plank", roof=[], tint={"Timber": "GreyWood", "FreshWood": "Patina"}),
    "st-harbour": dict(walls=["stone"], inner="cream", roof=[(0, 0, 9, 2.5, 1)], tint={"Stone": "Ashlar"}, cover="Patina", low=True),
    "st-meadow": dict(walls=["stone", "plank"], inner="plank", roof=[(0, 0, 9, 2.5, 1)], tint={"Timber": "GreyWood"}, cover="GreyWood", low=True),
    "st-castle": dict(walls=["stone"], inner="plank", roof=[(0, 0, 6, 2.5, 1)], tint={"Timber": "Tar"}, cover="Tar", low=True),
    "st-posad": dict(walls=["white"], inner="cream", roof=[(0, 0, 9, 2.5, 1)], tint={"PaintCream": "Lime"}, cover="Coal"),
    "st-pomor": dict(walls=["stone"], inner="cream", roof=[(0, 0, 9, 2.5, 1)], tint={"Stone": "Brick"}, cover="Tar"),
    "st-pomor_small": dict(walls=["stone"], inner="plank", roof=[(0, 0, 6, 2.5, 1)], tint={"Stone": "Brick"}, cover="Tar"),
    "e-pomor-home": dict(walls=["stone"], inner="plank", roof=[(0, 0, 4, 3, 1)], chimney="Brick", tint={"Stone": "Brick"}, cover="Tar"),
}
DECO = {}                                       # украшения вокзалов: их добавляет station_meshes.py
DEFAULT = dict(walls=["stone"], inner="cream", roof=None)
BODY = {"log": "Timber", "stone": "Stone", "frame": "PaintCream", "plank": "Timber", "white": "PaintCream", "cream": "PaintCream"}
STONE_FLOOR = ("Кухня", "Котельная", "Операционная", "Уголь")


# ---------------------------------------------------------------------------
# Стены
# ---------------------------------------------------------------------------
def bar(m, mat, w, t0, t1, z0, z1, thick, off=0.0):
    """Брус вдоль стены от t0 до t1."""
    if t1 - t0 < 1 or z1 - z0 < 1:
        return
    x, y = w.point((t0 + t1) / 2, off)
    m.box(mat, (x, y, (z0 + z1) / 2), (t1 - t0, thick, z1 - z0) if w.axis == "h" else (thick, t1 - t0, z1 - z0))


def solid(w, z0, z1, a, b):
    """Куски полосы z0..z1 между проёмами."""
    out, t = [], a
    for _, mid, width, lo, hi in sorted(w.holes, key=lambda h: h[1]):
        if lo < z1 and hi > z0:
            out.append((t, mid - width / 2))
            t = mid + width / 2
    out.append((t, b))
    return [q for q in out if q[1] - q[0] > 1]


def clear(w, t, gap):
    return all(abs(t - h[1]) > h[2] / 2 + gap for h in w.holes)


def wall(m, w, z, height, skin, outer):
    """Стена с проёмами. Полосы делятся по высоте окон и дверей, поэтому проёмы сквозные."""
    thick = bp.OUT if outer else bp.IN
    end = thick / 2 if outer else 0.0
    a, b = w.a - end, w.b + end
    cuts = sorted({0.0, height} | {v for h in w.holes for v in h[3:5]})
    core = thick - (12 if skin in ("log", "plank") else 8)
    for lo, hi in zip(cuts, cuts[1:]):
        for t0, t1 in solid(w, lo + 1, hi - 1, a, b):
            bar(m, BODY[skin], w, t0, t1, z + lo, z + hi, core)
    if skin == "log":
        n = max(1, round(height / 31.0))
        for k in range(n):
            c = min((k + 0.5) * height / n + (0 if w.axis == "h" else 8), height - 8)
            for t0, t1 in solid(w, c - 8, c + 8, a - 26, b + 26):
                m.tube("Timber", (*w.point(t0), z + c), (*w.point(t1), z + c), thick / 2 + 1, thick / 2 + 1, 8, "FreshWood")
    elif skin == "plank":
        n = max(1, int((b - a) // 36))
        size = (b - a) / n - 2.5
        for k in range(n):
            t, lo = a + (k + 0.5) * (b - a) / n, 0.0
            mat = "FreshWood" if not outer and k % 4 == 0 else "Timber"
            for h in sorted((h for h in w.holes if abs(h[1] - t) < h[2] / 2 + size / 2 - 3), key=lambda h: h[3]):
                bar(m, mat, w, t - size / 2, t + size / 2, z + lo, z + h[3], thick)
                lo = h[4]
            bar(m, mat, w, t - size / 2, t + size / 2, z + lo, z + height, thick)
    elif skin in ("frame", "cream"):
        n = max(1, round((b - a) / (200.0 if outer else 300.0)))
        for k in range(n + 1):
            t = min(max(a + k * (b - a) / n, a + 10), b - 10)
            if clear(w, t, 12):
                bar(m, "Timber", w, t - 10, t + 10, z, z + height, thick + 6)
        for lo, hi in ((0, 16), (height - 18, height)) + (((height * 0.6, height * 0.6 + 14),) if outer else ()):
            for t0, t1 in solid(w, lo, hi, a, b):
                bar(m, "Timber", w, t0, t1, z + lo, z + hi, thick + 8)
        cell = (b - a) / n
        for s, t in ((1, a), (-1, b)) if outer and n > 1 else ():          # раскосы у углов
            c = t + s * cell / 2
            if clear(w, c, 70):
                x, y = w.point(c)
                m.box("Timber", (x, y, z + height * 0.31), (math.hypot(height * 0.52, cell - 40), thick + 4, 13), 0 if w.axis == "h" else 90,
                      math.degrees(math.atan2(height * 0.56, cell - 24)) * s)
    elif skin == "stone":
        rng = m.rng
        for _ in range(int((b - a) * height / 26000)):                      # выступающие валуны
            t, c, half = rng.uniform(a + 40, b - 40), rng.uniform(20, height - 25), rng.uniform(18, 36)
            if all(abs(t - h[1]) > h[2] / 2 + 45 or not h[3] - 30 < c < h[4] + 30 for h in w.holes):
                bar(m, "Stone", w, t - half, t + half, z + c - 12, z + c + 12, thick + rng.uniform(2, 8))
    elif skin == "white":
        for lo, hi, out in ((0, 70, 14), (height - 30, height, 16)):
            for t0, t1 in solid(w, lo, hi, a, b):
                bar(m, "Stone", w, t0, t1, z + lo, z + hi, thick + out)
        n = max(1, round((b - a) / 400.0))
        for k in range(n + 1):
            t = min(max(a + k * (b - a) / n, a + 22), b - 22)
            if clear(w, t, 26):
                bar(m, "Stone", w, t - 22, t + 22, z, z + height, thick + 10)
    trim, deep = "FreshWood" if skin in ("log", "plank") else "Timber", thick + (14 if outer else 8)
    for kind, mid, width, lo, hi in w.holes:
        for s in (-1, 1):
            t = mid + s * (width / 2 - 3)
            bar(m, trim, w, t - 7, t + 7, z + lo, z + hi, deep)
        bar(m, trim, w, mid - width / 2 - 14, mid + width / 2 + 14, z + hi - 5, z + hi + 13, deep + 4)
        if kind == "window":
            bar(m, trim, w, mid - width / 2 - 16, mid + width / 2 + 16, z + lo - 9, z + lo + 4, deep + 10)
            bar(m, "Glow", w, mid - width / 2, mid + width / 2, z + lo, z + hi, 5)
            bar(m, trim, w, mid - 3, mid + 3, z + lo, z + hi, 12)
            bar(m, trim, w, mid - width / 2, mid + width / 2, z + (lo + hi) / 2 - 3, z + (lo + hi) / 2 + 3, 12)


def leaf(m, w, hole, z, shut):
    """Створки наружной двери: открытые прижаты к стене снаружи."""
    _, mid, width, lo, hi = hole
    halves = 2 if width > 180 else 1
    size = width / halves
    off = w.side * (2 if shut else bp.OUT / 2 + 14)
    for s in ((-1, 1) if halves == 2 else (1,)):
        c = mid + (s * size / 2 if halves == 2 else 0) if shut else mid + s * (width / 2 + size / 2 + 6)
        n = max(3, round(size / 28))
        for k in range(n):
            t = c - size / 2 + (k + 0.5) * size / n
            bar(m, "FreshWood", w, t - size / n / 2 + 1, t + size / n / 2 - 1, z + lo + 3, z + hi - 5, 7, off)
        for q in (lo + 40, hi - 45):
            bar(m, "BlackMetal", w, c - size / 2 + 6, c + size / 2 - 6, z + q - 5, z + q + 5, 11, off)
        m.blob("Brass", (*w.point(c - s * size * 0.36, off + w.side * 6), z + lo + 105), (6, 6, 6), 6, 4, 0.02)


# ---------------------------------------------------------------------------
# Полы, лестница, крыша
# ---------------------------------------------------------------------------
def minus(r, hole):
    """Прямоугольник без выреза: до четырёх кусков."""
    if not hole or not bp.hit(r, hole):
        return [r]
    x0, y0, x1, y1 = max(r[0], hole[0]), max(r[1], hole[1]), min(r[2], hole[2]), min(r[3], hole[3])
    return [q for q in ((r[0], r[1], r[2], y0), (r[0], y1, r[2], r[3]), (r[0], y0, x0, y1), (x1, y0, r[2], y1)) if q[2] - q[0] > 1 and q[3] - q[1] > 1]


def slab(m, mat, q, z0, z1):
    m.box(mat, ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2, (z0 + z1) / 2), (q[2] - q[0], q[3] - q[1], z1 - z0))


def floor_of(m, r, z, hole, plank, under):
    """Доски вдоль длинной стороны или каменные плиты. under: снизу комната, видны балки."""
    q = (r.x0, r.y0, r.x1, r.y1)
    for p in minus(q, hole):
        slab(m, "Timber" if plank else "Stone", p, z - 14, z - 3)
    along = 0 if r.x1 - r.x0 >= r.y1 - r.y0 else 1
    across = 1 - along
    length, width = q[along + 2] - q[along], q[across + 2] - q[across]
    n, c = max(1, round(width / (42.0 if plank else 100.0))), 1 if plank else max(1, round(length / 130.0))
    for k in range(n):
        for j in range(c):
            p = [0.0] * 4
            p[along], p[along + 2] = q[along] + length * j / c + 0.7, q[along] + length * (j + 1) / c - 0.7
            p[across], p[across + 2] = q[across] + width * k / n + 0.7, q[across] + width * (k + 1) / n - 0.7
            for e in minus(tuple(p), hole):
                slab(m, "FreshWood" if plank else "Stone", e, z - 4, z)
    if under:
        beams(m, q, z - 14, hole)


def beams(m, q, z, hole=None):
    along = q[2] - q[0] >= q[3] - q[1]
    n = max(1, round((q[2] - q[0] if along else q[3] - q[1]) / 220.0))
    for k in range(n + 1):
        c = (q[0] + (q[2] - q[0]) * k / n) if along else (q[1] + (q[3] - q[1]) * k / n)
        for p in minus((c - 9, q[1], c + 9, q[3]) if along else (q[0], c - 9, q[2], c + 9), hole):
            slab(m, "Timber", p, z - 20, z)


def stairs(m, stair, z):
    (x, y), (dx, dy), width, steps, tread = stair
    for k in range(steps):
        c, top = (k + 0.5) * tread, (k + 1) * 20.0
        m.box("FreshWood", (x + dx * c, y + dy * c, z + top - 4), (tread + 0.5, width, 8) if dx else (width, tread + 0.5, 8))
        m.box("Timber", (x + dx * (c - tread / 2 + 2), y + dy * (c - tread / 2 + 2), z + top - 13), (4, width - 8, 18) if dx else (width - 8, 4, 18))
    run, rise = steps * tread, steps * 20.0
    deg, yaw, slope = math.degrees(math.atan2(rise, run)), math.degrees(math.atan2(dy, dx)), math.hypot(run, rise)
    for s in (-1, 1):
        ox, oy = abs(dy) * s * (width / 2 - 3), abs(dx) * s * (width / 2 - 3)
        for dz, tall in ((-12, 30), (92, 8)):
            m.box("Timber", (x + dx * run / 2 + ox, y + dy * run / 2 + oy, z + rise / 2 + dz), (slope, 7, tall), yaw, deg)
        for k in range(1, steps, 4):
            c = (k + 0.5) * tread
            m.box("Timber", (x + dx * c + ox, y + dy * c + oy, z + k * 20 + 60), (6, 6, 100))


def railing(m, hole, z, stair):
    """Перила вокруг проёма, кроме верхней ступени."""
    x0, y0, x1, y1 = hole
    sides = {(0, -1): ((x0, y0), (x1, y0)), (0, 1): ((x0, y1), (x1, y1)), (-1, 0): ((x0, y0), (x0, y1)), (1, 0): ((x1, y0), (x1, y1))}
    for key, (p, q) in sides.items():
        if key == stair[1]:
            continue
        n = max(1, round(math.dist(p, q) / 45))
        for k in range(n + 1):
            m.box("Timber", (p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n, z + 48), (6, 6, 96))
        m.box("FreshWood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 98), (abs(q[0] - p[0]) + 8, abs(q[1] - p[1]) + 8, 8))


def gable_roof(m, area, z, skin, low, cover=None, needles=True):
    x, y, w, h = (v * bp.U for v in area[:4])
    spans, along = area[4], area[2] >= area[3] / area[4]                    # конёк вдоль длинной стороны пролёта
    lx, deep = (w, h / spans) if along else (h, w / spans)
    rise = deep / 2 * (0.72 if low or deep > 1300 else 1.0)
    up = 45.0 if spans > 1 else 0.0                                         # скаты в ендове не должны пробить потолок
    if up:
        for q in ((x - 18, y - 18, x + w + 18, y + 8), (x - 18, y + h - 8, x + w + 18, y + h + 18),
                  (x - 18, y, x + 8, y + h), (x + w - 8, y, x + w + 18, y + h)):
            slab(m, "Timber", q, z, z + up + 4)
    z += up
    for k in range(spans):
        r = Mesh(m.rng.randrange(10 ** 6))
        base.gable_roof(r, lx, deep, z, rise, 55)
        if cover:
            if not needles:
                r.parts.pop("Needles", None)
            r.parts[cover + "#"] = r.parts.pop("Timber")                    # решётка: tint эту деталь не перекрасит
        for s in (-1, 1):
            e = s * (lx / 2 + 12)
            r.face(BODY[skin], [(e, -deep / 2 - 14, z - 2), (e, deep / 2 + 14, z - 2), (e, 0, z + rise - 6)], (0, 0, z))
            r.box("Timber", (e, 0, z + rise * 0.4), (14, deep * 0.58, 15))
            r.box("Timber", (e, 0, z + rise * 0.45), (14, 18, rise * 0.88))
            r.box("Glow", (e + s * 3, deep * 0.11, z + rise * 0.2), (8, 56, 60))
            r.box("FreshWood", (e + s * 6, deep * 0.11, z + rise * 0.2), (8, 5, 66))
        c = (k + 0.5) * deep
        kit.merge(m, r, (x + w / 2, y + c, 0) if along else (x + c, y + h / 2, 0), 0 if along else 90)
    return z + rise


def dome(m, area, z):
    """Свинцовый купол нефа на барабане и тонкий шпиль с Печатью Ковчега."""
    x, y, w, h = (v * bp.U for v in area)
    cx, cy, rx, ry, seg, rings = x + w / 2, y + h / 2, w / 2 * 0.86, h / 2 * 0.95, 20, 6
    slab(m, "Stone", (x - 30, y - 30, x + w + 30, y + h + 30), z, z + 34)

    def row(f, zz):
        return [(cx + rx * f * math.cos(2 * math.pi * k / seg), cy + ry * f * math.sin(2 * math.pi * k / seg), zz) for k in range(seg)]
    rows = [row(1.0, z + 30)] + [row(math.cos(math.pi / 2 * k / rings), z + 170 + 470 * math.sin(math.pi / 2 * k / rings)) for k in range(rings)]
    for n, (p, q) in enumerate(zip(rows, rows[1:])):
        for k in range(seg):
            j = (k + 1) % seg
            m.face("PaintCream" if n == 0 else "Patina" if k % 5 == 0 else "BlackMetal", [p[k], p[j], q[j], q[k]], (cx, cy, z))
    m.face("BlackMetal", rows[-1], (cx, cy, z))
    for k in range(0, seg, 2):
        a = 2 * math.pi * (k + 0.5) / seg
        m.box("Glow", (cx + rx * 0.985 * math.cos(a), cy + ry * 0.985 * math.sin(a), z + 100), (14, 60, 84),
              math.degrees(math.atan2(math.sin(a) / ry, math.cos(a) / rx)))
    t = z + 600
    m.tube("PaintCream", (cx, cy, t), (cx, cy, t + 190), 92, 84, 8)
    m.tube("Brass", (cx, cy, t + 190), (cx, cy, t + 215), 108, 108, 8)
    m.tube("Brass", (cx, cy, t + 215), (cx, cy, t + 760), 80, 5, 8)
    furniture.seal(m, (cx, cy, t + 815), 64)


def porch(m, w, hole, z, sign, canopy):
    """Крыльцо: две ступени, навес на столбах, фонари и знак."""
    _, mid, width, _, hi = hole
    o = w.side
    for k, (deep, top) in enumerate(((150, z), (200, z - 18))):
        bar(m, "Stone", w, mid - width / 2 - 70 - 15 * k, mid + width / 2 + 70 + 15 * k, DEEP, top, deep, o * (bp.OUT / 2 + deep / 2 - 4))
    if not canopy:
        return
    half, reach, top = width / 2 + 60, 150.0, z + hi + 62
    for s in (-1, 1):
        m.box("Timber", (*w.point(mid + s * half, o * reach), (z + top - 18) / 2), (16, 16, top - 18 - z))
        kit.lantern(m, *w.point(mid + s * (half - 24), o * (reach - 4)), z + hi - 20, 30)
    bar(m, "Timber", w, mid - half - 14, mid + half + 14, top - 26, top - 10, 16, o * reach)
    for k in range(int((2 * half + 60) // 34)):
        t = mid - half - 13 + k * 34
        a, b, c, d = w.point(t - 16, o * 14), w.point(t + 16, o * 14), w.point(t + 16, o * (reach + 40)), w.point(t - 16, o * (reach + 40))
        up, dn, at = top + 40, top - 14, w.point(t, 0)
        m.face("Timber", [(*a, up), (*b, up), (*c, dn), (*d, dn)], (*at, z), 0.6 + 0.15 * (k % 3))
        m.face("Timber", [(*a, up - 6), (*b, up - 6), (*c, dn - 6), (*d, dn - 6)], (*at, top + 900), 0.5)
    if sign:
        hang(m, sign, w, mid, o * (reach + 12), top - 4)


def hang(m, sign, w, t, off, z):
    s = Mesh(5)
    SIGNS[sign](s)
    kit.merge(m, s, (*w.point(t, off), z), 0 if w.axis == "h" else 90)


def mug(m):
    m.tube("Brass", (0, 0, 0), (0, 0, 56), 24, 27, 12)
    m.tube("Paper", (0, 0, 56), (0, 0, 68), 29, 24, 12)
    kit.ring(m, "Brass", (32, 0, 30), 17, 4, 12, "y")


def scales(m):
    m.tube("Brass", (0, 0, 0), (0, 0, 76), 5, 4, 6)
    m.box("Brass", (0, 0, 70), (120, 6, 6))
    for s in (-1, 1):
        m.tube("Steel", (s * 56, 0, 70), (s * 56, 0, 28), 1.5, 1.5, 4)
        m.tube("Brass", (s * 56, 0, 18), (s * 56, 0, 28), 10, 26, 10)


def flask(m):
    """Ключ и ланцет накрест, под ними красный фонарь Жестянщиков."""
    m.box("Brass", (0, 0, 46), (112, 7, 10), 0, 40)
    m.box("Steel", (0, 0, 46), (112, 7, 8), 0, -40)
    kit.ring(m, "Brass", (46, 0, 84), 14, 4, 10, "y")
    m.blob("RedCloth", (0, 0, 14), (17, 17, 17), 10, 6, 0.02)


def hammer(m):
    m.box("FreshWood", (0, 0, 30), (10, 10, 90))
    m.box("BlackMetal", (0, 0, 78), (76, 26, 28))


def ark(m):
    furniture.seal(m, (0, 0, 40), 40)


SIGNS = {"ark": ark, "mug": mug, "scales": scales, "flask": flask, "hammer": hammer}


# ---------------------------------------------------------------------------
# Сборка здания
# ---------------------------------------------------------------------------
def spin(b, m):
    """Из осей плана в оси модели."""
    mid, out = Mesh(1), Mesh(1)
    kit.merge(mid, m, (-b.w / 2, -b.h / 2, 0))
    kit.merge(out, mid, yaw=b.turn())
    return out


def shell(b, shut=False):
    """Оболочка. shut: жилой дом с закрытой дверью, нутра у него нет."""
    s, m, ground = SKIN.get(b.look, DEFAULT), Mesh(sum(map(ord, b.look))), b.floors[0]
    for r in ground.rooms:
        if r.type != "water" and r.name not in bp.NO_WALLS:
            e = 0 if r.open else 22
            slab(m, "Stone", (r.x0 - e, r.y0 - e, r.x1 + e, r.y1 + e), DEEP, FLOOR - 14)
    for n, fl in enumerate(b.floors):
        skin, z = s["walls"][min(n, len(s["walls"]) - 1)], FLOOR + fl.z
        for w in (w for w in fl.walls if w.side):
            wall(m, w, z, fl.height, skin, True)
            for h in (h for h in w.holes if h[0] != "window"):
                main = h[0] == "entry"
                street = not any(r.open and r.has(*w.point(h[1], w.side * 60)) for r in fl.rooms)
                leaf(m, w, h, z, shut)
                if n == 0 and street:
                    porch(m, w, h, FLOOR, s.get("sign") if main else None, main and h[2] < 300)
                elif main and s.get("sign"):
                    hang(m, s["sign"], w, h[1], w.side * 40, z + h[4] + 20)
    top = peak = FLOOR + b.floors[-1].z + b.floors[-1].height
    for area in s["roof"] if s["roof"] is not None else [(0, 0, b.w / bp.U, b.h / bp.U, max(1, round(min(b.w, b.h) / 1300)))]:
        x, y, w, h = (v * bp.U for v in area[:4])
        q = (x, y, x + w, y + h)
        slab(m, "Timber", (x - 14, y - 14, x + w + 14, y + h + 14), top, top + 8)          # потолок закрывает чердак
        peak = max(peak, gable_roof(m, area, top, s["walls"][-1], s.get("low"), s.get("cover"), s.get("needles")))
        for r in ground.rooms:                                                              # столбы там, где крыша накрывает двор
            if r.open and bp.hit((r.x0, r.y0, r.x1, r.y1), q):
                for px in (max(r.x0, q[0]) + 14, min(r.x1, q[2]) - 14):
                    for py in (max(r.y0, q[1]) + 14, min(r.y1, q[3]) - 14):
                        if not any(not o.open and o.has(px, py, 30) for o in ground.rooms):
                            m.box("Timber", (px, py, (DEEP + top) / 2), (24, 24, top - DEEP))
    if s.get("dome"):
        dome(m, s["dome"], top)
    b.smoke = None
    for item in (i for i in b.items if i[0] in bp.FIRES):
        q, z1 = b.flue(item), peak + 70
        x, y = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
        slab(m, s.get("chimney", "Brick"), q, top - 4, z1)
        m.box("Stone", (x, y, z1 + 6), (q[2] - q[0] + 22, q[3] - q[1] + 22, 14))
        m.tube("Brass", (x, y, z1 + 12), (x, y, z1 + 62), 24, 20, 10)
        b.smoke = b.smoke or (*b.local(x, y), z1 + 80)
    if b.id == "w-bor-izba":                                                                # знак бора: латунный нарост на углу сруба
        for z, r in ((90, 34), (190, 24)):
            kit.ring(m, "Brass", (b.w + 26, 14, FLOOR + z), r, 8, 14, "x")
        m.tube("Flesh", (b.w + 26, 20, DEEP), (b.w + 26, 16, FLOOR + 240), 13, 4, 7)
        m.tube("Vein", (b.w + 37, 20, 0), (b.w + 33, 16, FLOOR + 200), 3.5, 2, 5)
    tint = s.get("tint", {})
    for slot in [k for k in m.parts if k in tint or k[-1] == "#"]:
        pour(m, slot, tint.get(slot) or slot[:-1])
    out = spin(b, m)
    if b.look in DECO:
        DECO[b.look](out, b, top, peak)
    return out


def pour(m, old, new):
    """Перелить детали из одного материала в другой."""
    pos, nrm, shade, tris = m.parts.pop(old)
    to = m.parts.setdefault(new, ([], [], [], []))
    n = len(to[0])
    to[0].extend(pos)
    to[1].extend(nrm)
    to[2].extend(shade)
    to[3].extend((a + n, b + n, c + n) for a, b, c in tris)


def inside(b):
    s, m = SKIN.get(b.look, DEFAULT), Mesh(1 + sum(map(ord, b.look)))
    roof = FLOOR + b.floors[-1].z + b.floors[-1].height
    for n, fl in enumerate(b.floors):
        z = FLOOR + fl.z
        for r in fl.rooms:
            if r.name in bp.NO_WALLS:
                continue
            stone = r.type in ("work", "sacred", "vein", "outdoor") or r.name.startswith(STONE_FLOOR)
            floor_of(m, r, z, fl.hole, not stone, n > 0)
            if n == len(b.floors) - 1 and not r.open:
                beams(m, (r.x0, r.y0, r.x1, r.y1), z + fl.height)
            if r.type == "water":
                for x in (r.x0 + 20, (r.x0 + r.x1) / 2, r.x1 - 20):
                    m.tube("Timber", (x, r.y1 - 20, DEEP - 240), (x, r.y1 - 20, z + 60), 14, 13, 8)
        for w in fl.walls:
            if not w.side:
                wall(m, w, z, fl.height, s["inner"], False)
        if fl.stair:
            stairs(m, fl.stair, z)
        if fl.hole:
            railing(m, fl.hole, z, b.floors[0].stair)
    for kind, x, y, yaw, n in b.items:
        fl = b.floors[n]
        z = 0.0 if any(r.name in bp.NO_WALLS and r.has(x, y) for r in fl.rooms) else FLOOR + fl.z
        if kind in bp.FIRES:                                                                # труба от печи до крыши, сквозь верхние этажи
            mat = {"rstove": "PaintCream", "range": "BlackMetal", "boiler": "BlackMetal", "hearth": "Brick"}.get(kind, "Stone")
            slab(m, mat, b.flue((kind, x, y, yaw, n)), z + min(bp.ITEMS[kind][2], fl.height) * 0.9, roof)
        if kind[0] != "@":
            part = Mesh(m.rng.randrange(10 ** 6))
            getattr(furniture, "f_" + kind)(part)
            if kind == "post":
                for pos, _, _, _ in part.parts.values():
                    pos[:] = [(p[0], p[1], p[2] + (fl.height - 400 if p[2] > 250 else 0)) for p in pos]
            kit.merge(m, part, (x, y, z), yaw)
    for x, y, z, _, _ in b.lights:
        kit.lantern(m, x, y, FLOOR + z, 70)
    return spin(b, m)
