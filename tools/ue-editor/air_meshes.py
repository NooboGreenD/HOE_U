"""Воздушный транспорт (docs/22 §3.5-3.6, docs/23 §1-2, docs/44): модели SM_Kit_*. Ставит build_airways.py.

Лайнер: начало в середине оболочки на её оси, нос на +X. Мачта: начало на полу цоколя, лайнер встаёт с её стороны +X.
Жилолёт: начало на земле, носом на +X, сиденье и рычаги там же, где у паромотоколяски: посадка седока одна.
Размеры повторяют HoeAirship.cpp, HoeAirMast.cpp, HoeMount.cpp и tools/world/airways.py, менять вместе.
"""
import math

import build_kit_meshes as kit
import dress_borpassazh_level as base
import pomor_meshes as pm
import transport_meshes as tm

Mesh = base.Mesh

# ---------------------------------------------------------------------------
# Лайнер, 110 м
# ---------------------------------------------------------------------------
FLOOR, HEAD = -1560.0, 262.0            # пол гондолы от оси оболочки и высота салона
SALON, FORE, AFT = 1500.0, 2100.0, -2100.0
RAMP_X, RAMP_Z = 5235.0, -770.0         # верх носового мостика: вровень с галереей мачты
GATE = 75.0                             # половина прохода
PROP = (-3440.0, 0.0, -1310.0)
HULL = [(5500, 20), (5430, 190), (5250, 420), (5000, 575), (4500, 735), (4000, 862), (3500, 985), (3000, 1080), (2400, 1140), (1500, 1150), (0, 1150), (-1500, 1150),
        (-2500, 1085), (-3500, 890), (-4400, 590), (-5100, 290), (-5420, 110), (-5500, 15)]
BENCHES = [(450, -296, 90), (450, 296, -90), (720, -296, 90), (720, 296, -90), (990, -296, 90), (990, 296, -90), (60, 0, 0), (-1340, -296, 90), (-1340, 296, -90),
           (-1070, -296, 90), (-1070, 296, -90), (-820, 0, 180), (-2040, -150, 180), (-2040, 150, 180)]


def radius(x):
    for (a, ra), (b, rb) in zip(HULL, HULL[1:]):
        if b <= x <= a:
            return rb + (ra - rb) * (x - b) / (a - b)
    return 0.0


def skin(x, deg, out=0.0):
    r, a = radius(x) + out, math.radians(deg)
    return x, r * math.cos(a), r * math.sin(a)


def oval(m, mat, x, deg, r, thick, n=16):
    """Кольцо на оболочке вокруг точки (x, угол)."""
    big = radius(x)
    pts = [skin(x + r * math.cos(t), deg + math.degrees(r * math.sin(t) / big), 6) for t in (2 * math.pi * k / n for k in range(n))]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        m.tube(mat, a, b, thick, thick, 6)


def envelope(m):
    tm.loft(m, "PaintCream", [(x, 0, 0, r, r) for x, r in HULL], 40, 0.92)
    for x in (5250, 4500, 3500, 2400, 1500, 500, -500, -1500, -2500, -3500, -4400, -5100):        # шпангоуты наружу латунью
        kit.ring(m, "Brass", (x, 0, 0), radius(x) + 3, 11, 40, "x")
    for k in range(12):                                         # стрингеры
        line = [skin(x, 15 + 30 * k, 2) for x, _ in HULL[1:-1]]
        for a, b in zip(line, line[1:]):
            m.tube("Canvas", a, b, 7, 7, 4)
    for k in range(46):                                         # заплаты
        x, deg = m.rng.uniform(-4200, 4300), m.rng.uniform(0, 360)
        w, h = m.rng.uniform(90, 240), m.rng.uniform(60, 170)
        big = max(200.0, radius(x))
        q = [skin(x + sx * w, deg + sy * math.degrees(h / big), 9) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m.face("Canvas" if k % 3 else "Paper", q, (x, 0, 0))
    for s in (0, 1):                                            # проёмы с жильными ячейками: они и держат лайнер
        for x in (2700, 1750, 750, -250, -1250, -2250):
            for deg in ((-38, 38) if x in (1750, -1250) else (-38,)):
                d = deg if s == 0 else 180 - deg
                m.tube("Coal", skin(x, d, -60), skin(x, d, 8), 235, 235, 18)
                oval(m, "Brass", x, d, 240, 16)
                for k in range(5):
                    a = 2 * math.pi * k / 5
                    m.blob("Flesh", skin(x + 125 * math.cos(a), d + math.degrees(125 * math.sin(a) / 1150), 10), (78, 70, 78), 8, 5, 0.14)
                    m.blob("Vein", skin(x + 60 * math.cos(a + 0.6), d + math.degrees(60 * math.sin(a + 0.6) / 1150), 34), (20, 20, 20), 6, 4, 0.1)
                for k in range(-2, 3):
                    m.tube("Brass", skin(x + 95 * k, d - 11, 52), skin(x + 95 * k, d + 11, 52), 5, 5, 5)
    for s in (-1, 1):
        kit.sign(m, "ВОЗДУШНОЕ БЮРО", (0, s * 1154, 20), 230, s, "PaintRust")
    fin = [(-3800, 820), (-4500, 1240), (-5350, 1240), (-5480, 900), (-5300, 180)]
    for a in (0, 90, 180, 270):                                 # хвостовое оперение
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        for side in (-1, 1):
            oy, oz = -s * 14 * side, c * 14 * side
            m.face("PaintRust", [(x, r * c + oy, r * s + oz) for x, r in fin], (-4800, 800 * c - oy * 9, 800 * s - oz * 9), 0.85)
        for p, q in zip(fin, fin[1:]):
            m.tube("Brass", (p[0], p[1] * c, p[1] * s), (q[0], q[1] * c, q[1] * s), 16, 16, 6)
        m.tube("Brass", (-5000, 300 * c, 300 * s), (-5000, 1240 * c, 1240 * s), 12, 12, 6)
    m.tube("Brass", (5440, 0, 0), (5540, 0, 0), 120, 40, 14)     # причальный штырь


def gondola(m):
    """Киль, палуба, салон, площадки спереди и сзади."""
    z = FLOOR
    top, low = [(-2150, 250), (-1900, 345), (1900, 345), (2130, 250)], [(-1950, 120), (-1750, 210), (1750, 210), (1950, 120)]
    ring = [(x, y, z - 18) for x, y in top] + [(x, -y, z - 18) for x, y in top[::-1]]
    keel = [(x, y, z - 88) for x, y in low] + [(x, -y, z - 88) for x, y in low[::-1]]
    for k in range(8):
        j = (k + 1) % 8
        m.face("CabWood", [ring[k], ring[j], keel[j], keel[k]], (0, 0, z - 50))
        m.tube("Brass", ring[k], ring[j], 8, 8, 6)
    m.face("CabWood", keel, (0, 0, z))
    m.box("FreshWood", (0, 0, z - 10), (FORE - AFT, 690, 20))
    pm.cabin(m, -SALON, SALON, 330, z, HEAD, 15, (-700.0, -100.0, 110.0))
    m.box("PaintCream", (0, 0, z + HEAD + 2), (2 * SALON + 20, 680, 6))
    m.box("CabWood", (0, 0, z + HEAD + 13), (2 * SALON + 120, 730, 16))
    for s in (-1, 1):
        m.box("Brass", (0, s * 366, z + HEAD + 13), (2 * SALON + 120, 6, 20))
        pm.rail(m, [(SALON + 10, s * 335), (FORE - 8, s * 335), (FORE - 8, s * GATE)], z)
        for x in range(-1400, 1500, 560):                       # подвеска
            m.tube("Brass", (x, s * 300, z + HEAD + 20), (x, s * 520, -radius(x) * 0.88), 9, 9, 6)
            m.tube("Steel", (x, s * 300, z + HEAD + 20), (x + 280, s * 520, -1012), 4, 4, 4)
        for x in (1560, 2080, -2080):
            m.tube("Brass", (x, s * 335, z), (x, s * 420, -radius(x) * 0.90), 7, 7, 6)
        m.tube("BlackMetal", (-1900, s * 290, z), (-1900, s * 290, z + 118), 12, 5, 8)          # подзорные трубы на корме
        m.tube("Brass", (-1914, s * 276, z + 124), (-1890, s * 330, z + 134), 5, 9, 10)
    pm.rail(m, [(-SALON - 10, -335), (AFT + 8, -335), (AFT + 8, 335), (-SALON - 10, 335)], z)
    for n, (x, y, yaw) in enumerate(BENCHES):
        pm.bench(m, x, y, z, yaw, n < 12)
    for x, y in ((585, -292), (585, 292), (855, -292), (855, 292), (-1205, -292), (-1205, 292)):
        pm.table(m, x, y, z, 20)
    m.box("CabWood", (1290, 262, z + 52), (230, 46, 104))        # буфет
    m.box("Brass", (1290, 262, z + 106), (240, 56, 5))
    m.tube("Brass", (1240, 262, z + 108), (1240, 262, z + 158), 17, 13, 12)
    for k in range(5):
        m.tube("PaintCream", (1290 + 22 * k, 258, z + 108), (1290 + 22 * k, 258, z + 118), 4, 5, 8)
    for x, y in ((1200, 0), (600, 0), (-400, -220), (-400, 220), (-1080, 0)):
        kit.lantern(m, x, y, z + 212, 18)
    kit.lantern(m, 1800, 0, z + 330, 200)


def liner():
    m, z = Mesh(1201), FLOOR
    envelope(m)
    gondola(m)
    # Носовой мостик под оболочкой: от галереи мачты вниз к гондоле.
    run, rise = RAMP_X - FORE, RAMP_Z - z
    deg, n = math.degrees(math.atan2(rise, run)), 62
    m.box("Timber", ((RAMP_X + FORE) / 2, 0, (RAMP_Z + z) / 2 - 14), (math.hypot(run, rise) + 6, 2 * GATE + 24, 14), 0, deg)
    for k in range(n):
        f = (k + 0.5) / n
        m.box("FreshWood" if k % 5 else "CabWood", (FORE + run * f, 0, z + rise * f - 4), (run / n - 3, 2 * GATE + 18, 8), 0, deg)
    for s in (-1, 1):
        pts = [(FORE + run * k / 8, s * (GATE + 6), z + rise * k / 8) for k in range(9)]
        pm.rail(m, pts)
        for x, y, h in pts[1:]:
            m.tube("Brass", (x, y, h + 100), (x, s * min(210, radius(x) * 0.4), -radius(x) * 0.91), 5, 5, 6)
            m.tube("Brass", (x, y, h - 24), (x, -y, h - 24), 5, 5, 6)
    # Машина на корме: котёл, винт, две трубы.
    c = PROP[2]
    tm.loft(m, "Copper", [(-3380, 0, c, 40, 40), (-3330, 0, c, 95, 95), (-3200, 0, c, 135, 135), (-2700, 0, c, 140, 140), (-2560, 0, c, 110, 110), (-2500, 0, c, 30, 30)], 24)
    for x in (-3200, -2950, -2700):
        kit.ring(m, "Brass", (x, 0, c), 142, 8, 24, "x")
        for s in (-1, 1):
            m.tube("BlackMetal", (x, s * 120, c + 60), (x, s * 420, -radius(x) * 0.86), 11, 11, 6)
    m.tube("Steel", (-3460, 0, c), (-3370, 0, c), 16, 16, 10)
    for s in (-1, 1):
        pipe = [(-2850, s * 110, c + 20), (-2880, s * 330, c - 10), (-2990, s * 480, c + 60), (-3110, s * 520, c + 170)]
        for a, b in zip(pipe, pipe[1:]):
            m.tube("Copper", a, b, 34, 34, 12)
        m.tube("BlackMetal", pipe[-1], (-3150, s * 530, c + 215), 42, 46, 12)
    return m


def propeller(r, hub, width, mat="CabWood", blades=4):
    """Винт вокруг оси X, начало на оси."""
    m = Mesh(1203)
    m.tube("Brass", (-hub * 0.7, 0, 0), (hub * 0.7, 0, 0), hub, hub, 14)
    m.tube("Brass", (-hub * 1.6, 0, 0), (-hub * 0.7, 0, 0), hub * 0.2, hub, 14)
    for k in range(blades):
        a = 2 * math.pi * k / blades
        u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        rows = []
        for f, w, t in ((0.06, 0.5, 48), (0.3, 1.0, 36), (0.7, 0.95, 22), (0.95, 0.6, 15), (1.0, 0.25, 13)):
            c, s = math.cos(math.radians(t)) * width * w / 2, math.sin(math.radians(t)) * width * w / 2
            rows.append([(e * s, r * f * u[0] + e * c * v[0], r * f * u[1] + e * c * v[1]) for e in (-1, 1)])
        for p, q in zip(rows, rows[1:]):
            mid = [sum(w[i] for w in p + q) / 4 for i in range(3)]
            for side in (-1, 1):
                m.face(mat, [p[0], p[1], q[1], q[0]], (mid[0] + side * 50, mid[1], mid[2]), 0.8)
    return m


def liner_gate():
    """Калитка мостика в плоскости YZ, начало на полу."""
    m = Mesh(1204)
    for z in (8, 56, 106):
        m.tube("Brass", (0, -GATE, z), (0, GATE, z), 3.5, 3.5, 6)
    for k in range(9):
        y = -GATE + GATE * k / 4
        m.tube("Brass", (0, y, 4), (0, y, 108), 2.2, 2.2, 5)
    m.box("PaintRust", (0, 0, 80), (3, 70, 26))
    return m


def liner_plank():
    """Сходня с галереи на мостик: вдоль X, начало посередине на уровне пола."""
    m = Mesh(1205)
    for k in range(5):
        m.box("FreshWood", (-56 + 28 * k, 0, 2), (26, 140, 4))
    for s in (-1, 1):
        m.tube("Brass", (-70, s * 72, 4), (70, s * 72, 4), 3, 3, 6)
    return m


# ---------------------------------------------------------------------------
# Мачта
# ---------------------------------------------------------------------------
TIER, GALLERY = 2000.0, 4300.0          # ярус жилолётов и галерея лайнера
CONE = (350.0, 5070.0)
SHAFT = 130.0                           # половина шахты подъёмника, дверь на +X
PAD = (-2200.0, -800.0, 700.0)          # взлётная площадка: от, до, половина ширины
LEVELS = (0.0, TIER, GALLERY)
# Вид: решётка, башня до яруса, площадки, пояса, кровли.
LOOKS = {"Larch": ("Timber", None, "FreshWood", "Brass", "Needles"), "Granite": ("BlackMetal", "Stone", "Timber", "Brass", "PaintRust"), "White": ("BlackMetal", "PaintCream", "FreshWood", "Brass", "Coal"),
         "Light": ("BlackMetal", "Stone", "FreshWood", "Patina", "PaintTeal"), "Iron": ("BlackMetal", None, "Timber", "Brass", "PaintRust")}


def floor(m, mat, x0, x1, half, z, hole=SHAFT):
    for a, b, c, d in ((x0, -hole, -half, half), (hole, x1, -half, half), (-hole, hole, -half, -hole), (-hole, hole, hole, half)):
        m.box(mat, ((a + b) / 2, (c + d) / 2, z - 12), (b - a, d - c, 24))


def frame(m, mat, z0, z1, w0, w1, brace=True):
    """Пролёт решётки вокруг оси: четыре ноги, пояс наверху, раскосы."""
    def at(i, j, t):
        w = w0 + (w1 - w0) * t
        return i * w, j * w, z0 + (z1 - z0) * t
    c = ((-1, -1), (-1, 1), (1, 1), (1, -1))
    for p, q in zip(c, c[1:] + c[:1]):
        m.tube(mat, at(*p, 0), at(*p, 1), 22, 22, 7)
        m.tube(mat, at(*p, 1), at(*q, 1), 13, 13, 6)
        if brace:
            m.tube(mat, at(*p, 0), at(*q, 1), 9, 9, 5)
            m.tube(mat, at(*q, 0), at(*p, 1), 9, 9, 5)


def corners(m, mat, rows, size):
    for z, w in rows:
        for i in (-1, 1):
            for j in (-1, 1):
                m.box(mat, (i * w, j * w, z), (size, size, 26))


def air_mast(look):
    lattice, tower, planks, band, roof = LOOKS[look]
    m = Mesh(1210 + len(look))
    for k in range(16):                                         # цоколь ступенями на все стороны: место бывает с уклоном
        half = 950 + 30 * k
        m.box("Stone", (0, 0, -20 * k - (10 if k < 15 else 60)), (2 * half, 2 * half, 20 if k < 15 else 120))
    # Шахта подъёмника
    for i in (-1, 1):
        for j in (-1, 1):
            m.box(lattice, (i * 146, j * 146, (GALLERY + 290) / 2), (20, 20, GALLERY + 290))
    n = 22
    for k in range(n):
        a, b = (GALLERY + 280) * k / n, (GALLERY + 280) * (k + 1) / n
        for p, q in (((-146, -146), (-146, 146)), ((-146, -146), (146, -146)), ((-146, 146), (146, 146)), ((146, -146), (146, 146))):
            if not (p[0] == 146 and any(a < z + 262 and b > z - 5 for z in LEVELS)):
                m.tube(lattice, (*p, a), (*q, b), 6, 6, 5)
                m.tube(lattice, (*p, b), (*q, b), 6, 6, 5)
    for z in LEVELS:
        m.box(band, (150, 0, z + 258), (26, 310, 14))
    # Опора: решётка от земли или каменная башня до яруса
    if tower:
        h, w = TIER - 24, 430
        for s in (-1, 1):
            m.box(tower, (0, s * w, h / 2), (2 * w + 60, 60, h))
            m.box(tower, (w, s * (w + 110) / 2, h / 2), (60, w - 110, h))
            for z in (700, 1200, 1680):
                m.box("Glow", (0, s * (w + 31), z), (70, 4, 140))
                m.box("CabWood", (0, s * (w + 33), z), (8, 6, 150))
            for z in (500, 980, 1460, 1930):
                m.box(band, (0, s * (w + 34), z), (2 * w + 80, 12, 30))
                m.box(band, (s * (w + 34), 0, z), (12, 2 * w + 80, 30))
        m.box(tower, (-w, 0, h / 2), (60, 2 * w, h))
        m.box(tower, (w, 0, (h + 270) / 2), (60, 220, h - 270))
        m.box(band, (w + 32, 0, 276), (10, 260, 16))
        for z in (700, 1200, 1680):
            m.box("Glow", (w + 31, 0, z), (4, 70, 140))
            m.box("CabWood", (w + 33, 0, z), (6, 8, 150))
        kit.lantern(m, 290, 0, 330, 60)
    else:
        frame(m, lattice, 0, 330, 800, 743, False)
        frame(m, lattice, 330, 1050, 743, 619)
        frame(m, lattice, 1050, TIER - 24, 619, 455)
        corners(m, band, ((330, 743), (1050, 619)), 58)
    frame(m, lattice, TIER - 24, TIER + 330, 455, 420, False)
    frame(m, lattice, TIER + 330, 3250, 420, 290)
    frame(m, lattice, 3250, GALLERY - 24, 290, 190)
    corners(m, band, ((TIER + 330, 420), (3250, 290)), 54)
    mast_tier(m, lattice, planks)
    mast_gallery(m, lattice, planks, band, roof)
    if look in ("Granite", "Iron"):
        for k in range(4):
            a = math.pi * (2 * k + 1) / 4
            m.tube("Coal", (200 * math.cos(a), 200 * math.sin(a), 3900), (1120 * math.cos(a), 1120 * math.sin(a), TIER), 4, 4, 4)
    mast_yard(m, band)
    return m


def mast_tier(m, lattice, planks):
    """Ярус жилолётов с площадкой на сторону -X."""
    floor(m, planks, -800, 800, 800, TIER)
    x0, x1, half = PAD
    mid = (x0 + x1) / 2
    m.box(planks, (mid, 0, TIER - 12), (x1 - x0, 2 * half, 24))
    pm.rail(m, [(x1, 700), (-800, 800), (800, 800), (800, -800), (-800, -800), (x1, -700)], TIER)
    for s in (-1, 1):
        pm.rail(m, [(x1, s * 700), (x0, s * 700)], TIER)
        m.box("PaintRust", (x0 + 10, s * 350, TIER + 4), (20, 690, 8))
        for x in (x0 + 120, x1 - 300):
            m.tube(lattice, (x, s * 600, -380), (x, s * 600, TIER - 24), 22, 20, 7)
            m.box("Stone", (x, s * 600, -230), (120, 120, 380))
        m.tube(lattice, (x0 + 120, s * 600, 500), (x1 - 300, s * 600, TIER - 60), 11, 11, 6)
        m.tube(lattice, (x1 - 300, s * 600, 500), (x0 + 120, s * 600, TIER - 60), 11, 11, 6)
        m.box("PaintCream", (mid, s * 130, TIER + 0.5), (360, 34, 3))
        m.tube(lattice, (s * 700, -790, TIER), (s * 700, -790, TIER + 225), 5, 5, 6)
        m.tube(lattice, (s * 700, -790, TIER + 222), (s * 700, -735, TIER + 222), 4, 4, 6)
        kit.lantern(m, s * 700, -740, TIER + 190, 10)
    for x in (x0 + 120, x1 - 300):
        m.tube(lattice, (x, -600, TIER - 40), (x, 600, TIER - 40), 16, 16, 6)
        m.tube(lattice, (x, -600, 700), (x, 600, TIER - 60), 10, 10, 6)
    kit.ring(m, "PaintRust", (mid, 0, TIER - 4), 460, 7, 36)
    m.box("PaintCream", (mid, 0, TIER + 0.5), (34, 230, 3))
    m.tube("PaintCream", (-860, 740, TIER), (-860, 740, TIER + 560), 6, 4, 8)                    # ветроуказатель
    for k in range(5):
        m.tube("RedCloth" if k % 2 == 0 else "PaintCream", (-860 - 46 * k, 740 + 12 * k, TIER + 540 - 6 * k), (-906 - 46 * k, 752 + 12 * k, TIER + 534 - 6 * k), 30 - 4 * k, 26 - 4 * k, 10)


def mast_gallery(m, lattice, planks, band, roof):
    """Галерея лайнера: проход на +X закрывает калитка мачты. Над ней поворотный причальный конус."""
    floor(m, planks, -600, 600, 600, GALLERY)
    pm.rail(m, [(600, GATE), (600, 600), (-600, 600), (-600, -600), (600, -600), (600, -GATE)], GALLERY)
    for i in (-1, 1):
        for j in (-1, 1):
            m.tube(lattice, (i * 240, j * 240, GALLERY - 520), (i * 570, j * 570, GALLERY - 24), 14, 14, 6)
    for s in (-1, 1):
        m.box(band, (0, s * 604, GALLERY - 12), (1216, 8, 26))
        m.box(band, (s * 604, 0, GALLERY - 12), (8, 1216, 26))
        m.tube(lattice, (-540, s * 540, GALLERY), (-540, s * 540, GALLERY + 240), 6, 6, 6)
        m.tube(lattice, (-540, s * 540, GALLERY + 240), (-496, s * 540, GALLERY + 240), 4, 4, 6)
        kit.lantern(m, -500, s * 540, GALLERY + 200, 20)
    h = CONE[1]
    m.box(roof, (0, 0, GALLERY + 300), (360, 360, 20))
    m.tube(lattice, (0, 0, GALLERY + 300), (0, 0, h + 60), 48, 34, 12)
    for k in range(4):
        a = math.pi / 4 + math.pi * k / 2
        m.tube(lattice, (160 * math.cos(a), 160 * math.sin(a), GALLERY + 310), (0, 0, h - 140), 12, 10, 6)
    m.tube("Brass", (0, 0, h - 70), (0, 0, h + 70), 62, 62, 16)
    m.tube("Brass", (40, 0, h), (230, 0, h), 34, 34, 12)
    m.tube("Brass", (230, 0, h), (CONE[0] - 10, 0, h), 40, 130, 18)
    m.tube(lattice, (0, 0, h + 70), (0, 0, h + 330), 12, 6, 8)
    m.blob("Glow", (0, 0, h + 350), (30, 30, 34), 10, 6, 0.04)
    kit.ring(m, "Brass", (0, 0, h + 350), 42, 3, 14)


def mast_yard(m, band):
    """Кормовая теплица: ячейки лайнера едят живую руду. Рядом уголь и ящики."""
    gx, gw, gd, gh = -700, 420, 640, 250
    m.box("Brick", (gx, 0, 35), (gw, gd, 70))
    for i in (-1, 1):
        for k in range(7):
            y = -gd / 2 + gd * k / 6
            m.box(band, (gx + i * gw / 2, y, 70 + (gh - 70) / 2), (8, 8, gh - 70))
            m.tube(band, (gx + i * gw / 2, y, gh), (gx, y, gh + 130), 4, 4, 5)
        for z in (72, 160, gh):
            m.box(band, (gx + i * gw / 2, 0, z), (8, gd, 8))
            m.box(band, (gx, i * gd / 2, z), (gw, 8, 8))
    m.tube(band, (gx, -gd / 2, gh + 130), (gx, gd / 2, gh + 130), 7, 7, 6)
    for k in range(5):
        y = -240 + 120 * k
        for x in (gx - 100, gx + 100):
            m.box("Copper", (x, y, 78), (90, 90, 16))
            cage(m, x, y, 88, 38, 92)
    m.tube("Copper", (gx, -260, gh - 24), (gx, 260, gh - 24), 9, 9, 8)
    m.box("Timber", (60, -760, 45), (420, 12, 90))
    m.box("Timber", (60, -900, 45), (420, 12, 90))
    m.box("Timber", (-150, -830, 45), (12, 140, 90))
    for k in range(7):
        m.blob("Coal", (-100 + 50 * k, -830, 40), (62, 60, 42), 8, 5, 0.2)
    for x, y, s, a, z in ((560, -640, 90, 12, 0), (670, -560, 70, 40, 0), (565, -635, 60, 60, 90)):
        m.box("FreshWood", (x, y, z + s / 2), (s, s, s), a)
        m.box("Brass", (x, y, z + s / 2), (s + 2, 8, s + 2), a)


def air_lift():
    """Кабина парового подъёмника: начало на полу, дверь на +X."""
    m, w = Mesh(1220), 122
    m.box("Timber", (0, 0, -6), (2 * w, 2 * w, 12))
    for i in (-1, 1):
        for j in (-1, 1):
            m.box("Brass", (i * (w - 5), j * (w - 5), 125), (9, 9, 250))
    for s in (-1, 1):
        m.box("CabWood", (0, s * (w - 5), 50), (2 * w - 14, 6, 100))
        for k in range(8):
            m.tube("Brass", (-100 + 28 * k, s * (w - 5), 100), (-100 + 28 * k, s * (w - 5), 246), 1.8, 1.8, 5)
    m.box("CabWood", (-w + 5, 0, 50), (6, 2 * w - 14, 100))
    for k in range(8):
        m.tube("Brass", (-w + 5, -100 + 28 * k, 100), (-w + 5, -100 + 28 * k, 246), 1.8, 1.8, 5)
    m.box("CabWood", (0, 0, 252), (2 * w, 2 * w, 8))
    kit.lantern(m, 0, 0, 214, 12)
    m.box("BlackMetal", (-60, -w + 16, 112), (30, 16, 40))         # рычаг подъёмника
    m.tube("Brass", (-60, -w + 24, 112), (-44, -w + 34, 148), 2.2, 2.2, 6)
    m.blob("RedCloth", (-43, -w + 35, 151), (5, 5, 5), 8, 5, 0.02)
    return m


def air_gate():
    """Решётка проёма шахты в плоскости YZ, начало на полу."""
    m = Mesh(1221)
    for k in range(13):
        y = -120 + 20 * k
        m.tube("BlackMetal", (0, y, 3), (0, y, 168), 2.4, 2.4, 5)
    for z in (6, 84, 166):
        m.box("Brass", (0, 0, z), (6, 246, 7))
    return m


def air_booth():
    """Восьмигранная касса Воздушного бюро с рыжей кровлей: окошко на +X, начало на полу под окошком."""
    m, r, cx = Mesh(1222), 105, -115
    q = [(cx + r * math.cos(math.radians(22.5 + 45 * k)), r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    for k in range(8):
        a, b = q[k], q[(k + 1) % 8]
        m.face("CabWood", [(*a, 0), (*b, 0), (*b, 105), (*a, 105)], (cx, 0, 60))
        m.face("Glow" if k % 2 else "PaintCream", [(*a, 105), (*b, 105), (*b, 205), (*a, 205)], (cx, 0, 150), 0.6)
        m.face("CabWood", [(*a, 205), (*b, 205), (*b, 235), (*a, 235)], (cx, 0, 220))
        m.tube("Brass", (*a, 0), (*a, 238), 5, 5, 6)
        e = [(cx + (p[0] - cx) * 1.28, p[1] * 1.28) for p in (a, b)]
        m.face("Needles", [(*e[0], 230), (*e[1], 230), (cx, 0, 350)], (cx, 0, 230))
        m.face("CabWood", [(*e[0], 230), (*e[1], 230), (cx, 0, 236)], (cx, 0, 400))
    m.tube("Brass", (cx, 0, 345), (cx, 0, 400), 5, 2, 8)
    m.box("Brass", (-10, 0, 108), (34, 84, 5))
    m.box("Paper", (-8, 22, 111), (16, 24, 1), 12)
    board = Mesh(1223)
    board.box("CabWood", (0, 0, 0), (190, 8, 42))
    kit.sign(board, "БИЛЕТЫ", (0, 7, 0), 26, 1)
    kit.merge(m, board, (18, 0, 256), -90)
    m.box("CabWood", (-60, 178, 130), (8, 110, 150))            # доска с расписанием
    m.tube("BlackMetal", (-62, 178, 0), (-62, 178, 60), 4, 4, 6)
    for k in range(2):
        m.box("Paper", (-55, 154 + 48 * k, 138), (2, 42, 112))
        for j in range(8):
            m.box("Coal", (-53.6, 154 + 48 * k, 184 - 12 * j), (1, 32 - 7 * (j % 3), 2.4))
    return m


def flyer_desk():
    """Стойка смотрителя яруса: прилавок, кормовой бак, запасные ячейки. Лицом на +X, начало перед прилавком."""
    m = Mesh(1224)
    m.box("CabWood", (-40, 0, 50), (46, 190, 100))
    m.box("FreshWood", (-40, 0, 103), (62, 204, 6))
    m.box("Leather", (-36, -30, 109), (30, 40, 5))
    m.box("Paper", (-36, -30, 112), (28, 37, 2))
    m.tube("Brass", (-40, -78, 106), (-40, -78, 116), 9, 6, 10)
    m.tube("Glow", (-40, -78, 116), (-40, -78, 134), 5, 6, 8)
    tm.loft(m, "Copper", [(-62, 62, 130, 4, 4), (-60, 62, 130, 18, 18), (-30, 62, 130, 22, 22), (0, 62, 130, 18, 18), (2, 62, 130, 4, 4)], 18)
    m.tube("Brass", (-2, 62, 122), (14, 62, 114), 3, 3, 8)
    for y in (140, 184):
        m.box("Timber", (-50, y, 10), (60, 38, 20))
        cage(m, -50, y, 25, 15, 50)
    return m


# ---------------------------------------------------------------------------
# Лёгкий жилолёт (tr-17)
# ---------------------------------------------------------------------------
FLYER_PROP = (-176.0, 0.0, 112.0)


def cage(m, x, y, z, r=17.0, h=52.0):
    """Жильная ячейка в латунной клетке."""
    m.tube("Brass", (x, y, z - 5), (x, y, z), r + 2, r + 2, 14)
    for k in range(8):
        a = math.pi * k / 4
        m.tube("Brass", (x + r * math.cos(a), y + r * math.sin(a), z), (x + r * math.cos(a), y + r * math.sin(a), z + h), r * 0.07, r * 0.07, 5)
    m.blob("Flesh", (x, y, z + h * 0.48), (r * 0.72, r * 0.72, h * 0.42), 10, 7, 0.12)
    for k in range(3):
        a = 2.1 * k
        m.blob("Vein", (x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), z + h * (0.3 + 0.2 * k)), (r * 0.27, r * 0.27, r * 0.35), 6, 4, 0.1)
    m.tube("Brass", (x, y, z + h), (x, y, z + h + 6), r + 2, r * 0.6, 14)


def wing(m, s):
    """Холщовое крыло на рейках: корень у рамы, конец на 460 см, чуть вверх."""
    ribs = []
    for k in range(8):
        f = k / 7
        y, z = s * (18 + 442 * f), 206 + 16 * f
        lead, trail = 46 - 26 * f, -94 + 34 * f * f
        ribs.append([(lead, y, z), (lead * 0.5 + trail * 0.12, y, z + 10), (trail * 0.45, y, z + 8), (trail, y, z - 4)])
    for a, b in zip(ribs, ribs[1:]):
        for p, q in zip(range(3), range(1, 4)):
            quad = [a[p], a[q], b[q], b[p]]
            mid = [sum(v[i] for v in quad) / 4 for i in range(3)]
            m.face("Canvas", quad, (mid[0], mid[1], mid[2] - 50), 0.95)
            m.face("Canvas", [(v[0], v[1], v[2] - 1.2) for v in quad], (mid[0], mid[1], mid[2] + 50), 0.6)
        m.tube("CabWood", a[0], b[0], 2.8, 2.8, 7)
        m.tube("CabWood", a[2], b[2], 1.6, 1.6, 6)
    for r in ribs:
        for p, q in zip(r, r[1:]):
            m.tube("CabWood", (p[0], p[1], p[2] + 1), (q[0], q[1], q[2] + 1), 1.3, 1.3, 5)
    for x, z, i in ((34, 60, 0), (-50, 70, 2)):                   # подкосы и расчалки
        m.tube("Brass", (x, s * 26, z), ribs[4][i], 1.8, 1.8, 6)
        m.tube("Steel", (x, s * 26, z), ribs[6][i], 0.6, 0.6, 4)


def flyer_body():
    m = Mesh(1230)
    for s in (-1, 1):
        rail = [(128, s * 10, 62), (104, s * 24, 44), (30, s * 27, 42), (-90, s * 27, 46), (-150, s * 20, 70)]      # рама
        for a, b in zip(rail, rail[1:]):
            m.tube("Brass", a, b, 3.2, 3.2, 8)
        for x, z in ((40, 43), (-62, 45)):                                              # стойки к крылу
            m.tube("Brass", (x, s * 27, z), (x * 0.7, s * 18, 206), 2.6, 2.4, 8)
        m.tube("Brass", (40, s * 27, 120), (-62, s * 27, 120), 1.6, 1.6, 6)
        m.box("Timber", (10, s * 24, 36), (50, 18, 4))                                  # подножка
        for x in (4, -44):                                                              # ячейки по бокам пилота
            cage(m, x, s * 54, 66)
        m.tube("Brass", (30, s * 54, 60), (-70, s * 54, 60), 2.2, 2.2, 7)
        for x in (20, -58):
            m.tube("Brass", (x, s * 27, 50), (x, s * 54, 60), 2, 2, 6)
        m.tube("Copper", (4, s * 54, 128), (-44, s * 54, 128), 2, 2, 7)
        m.tube("Copper", (-44, s * 54, 128), (-92, s * 22, 122), 2, 2, 7)
        # Шасси: два колеса, сзади полоз
        m.tube("Steel", (34, s * 27, 44), (44, s * 62, 22), 2.4, 2.4, 7)
        m.tube("Steel", (0, s * 27, 44), (44, s * 62, 22), 1.8, 1.8, 7)
        kit.ring(m, "Rubber", (44, s * 66, 22), 19, 3, 20, "y")
        for k in range(8):
            a = math.pi * k / 4
            m.tube("Brass", (44, s * 66, 22), (44 + 18 * math.cos(a), s * 66, 22 + 18 * math.sin(a)), 0.7, 0.7, 4)
        # Хвостовые балки по сторонам винта
        boom = [(-60, s * 100, 208), (-200, s * 100, 196), (-360, s * 88, 186)]
        for a, b in zip(boom, boom[1:]):
            m.tube("CabWood", a, b, 3, 2.6, 8)
        m.tube("Brass", (-110, s * 27, 52), (-200, s * 100, 196), 1.6, 1.6, 6)
        fin = [(-318, s * 89, 186), (-392, s * 88, 186), (-402, s * 88, 250), (-360, s * 88, 262)]
        for side in (-1, 1):
            m.face("Canvas", fin, (-360, s * 88 + side * 40, 220), 0.9)
        for a, b in zip(fin, fin[1:] + fin[:1]):
            m.tube("CabWood", a, b, 1.7, 1.7, 6)
        wing(m, s)
        m.tube("Brass", (12, s * 20, 46), (-10, s * 21, 110), 1.6, 1.6, 7)               # рычаги
        m.tube("Leather", (-12, s * 21, 111.4), (-22, s * 21, 110.5), 2.3, 2.3, 8)
    for side in (-1, 1):
        m.face("Canvas", [(-310, -92, 186), (-310, 92, 186), (-385, 96, 184), (-385, -96, 184)], (-350, 0, 186 + side * 40), 0.9)
    m.tube("CabWood", (-310, -92, 186), (-310, 92, 186), 2, 2, 6)
    m.tube("CabWood", (-385, -96, 184), (-385, 96, 184), 1.6, 1.6, 6)
    m.tube("Brass", (28, -18, 206), (28, 18, 206), 2.4, 2.4, 7)
    for x in (104, 30, -30, -90):
        m.tube("Brass", (x, -26, 44), (x, 26, 44), 2.4, 2.4, 7)
    m.box("Timber", (-10, 0, 47), (130, 50, 4))
    m.tube("Steel", (-120, 0, 50), (-168, 0, 8), 2.4, 2.4, 7)
    m.tube("Steel", (-168, 0, 8), (-186, 0, 3), 2.6, 2.6, 7)
    # Нос: плетёный обтекатель, фонарь, приборы
    tm.loft(m, "Wattle", [(62, 0, 60, 24, 14), (90, 0, 62, 22, 18), (116, 0, 64, 15, 15), (134, 0, 66, 7, 8), (138, 0, 66, 2, 2)], 16)
    m.tube("Brass", (126, 0, 84), (138, 0, 84), 7, 9, 12)
    m.tube("Glow", (138, 0, 84), (138.6, 0, 84), 7.6, 7.6, 12)
    m.tube("Brass", (60, 0, 72), (46, 0, 96), 2, 2, 6)
    m.box("CabWood", (44, 0, 99), (6, 46, 22), 0, 20)
    for y in (-13, 0, 13):
        tm.gauge(m, 41, y, 100, 5.4)
    # Сиденье: то же место, что у паромотоколяски
    tm.loft(m, "Leather", [(-52, 0, 75, 16, 4), (-48, 0, 75, 22, 6), (-28, 0, 75, 23, 6), (-10, 0, 74, 21, 5.5), (-6, 0, 74, 14, 3)], 14)
    tm.loft(m, "Leather", [(-50, 0, 76, 20, 5), (-55, 0, 92, 23, 5.5), (-59, 0, 108, 21, 5), (-61, 0, 116, 12, 3)], 14)
    m.box("CabWood", (-30, 0, 60), (44, 36, 22))
    # Котёл за спиной, труба, вал винта
    z = FLYER_PROP[2]
    tm.loft(m, "Copper", [(-78, 0, z, 5, 5), (-80, 0, z, 18, 18), (-86, 0, z, 24, 24), (-138, 0, z, 24, 24), (-145, 0, z, 18, 18), (-148, 0, z, 5, 5)], 22)
    for x in (-88, -112, -136):
        kit.ring(m, "Brass", (x, 0, z), 25, 1.6, 22, "x")
    m.tube("Copper", (-108, 0, z + 20), (-112, 0, 248), 5.6, 5.0, 12)
    m.tube("BlackMetal", (-112, 0, 246), (-112.4, 0, 256), 6.8, 7.4, 12)
    m.tube("Steel", (-148, 0, z), (FLYER_PROP[0], 0, z), 3, 3, 10)
    for s in (-1, 1):
        m.tube("BlackMetal", (-90, s * 26, 47), (-96, s * 18, z - 16), 2.4, 2.4, 7)
        m.tube("BlackMetal", (-140, s * 22, 64), (-134, s * 16, z - 18), 2.4, 2.4, 7)
        m.tube("Brass", (-128, s * 26, z - 6), (-160, s * 12, z - 6), 5, 5, 10)
    return m


def flyer_prop():
    return propeller(82, 8, 24, "CabWood", 2)


KIT = {
    "SM_Kit_Liner": (liner, "complex"),
    "SM_Kit_LinerProp": (lambda: propeller(315, 34, 92), "none"),
    "SM_Kit_LinerGate": (liner_gate, "complex"),
    "SM_Kit_LinerPlank": (liner_plank, "complex"),
    **{"SM_Kit_AirMast" + k: ((lambda k=k: air_mast(k)), "complex") for k in LOOKS},
    "SM_Kit_AirLift": (air_lift, "complex"),
    "SM_Kit_AirGate": (air_gate, "complex"),
    "SM_Kit_AirBooth": (air_booth, "complex"),
    "SM_Kit_FlyerDesk": (flyer_desk, "complex"),
    "SM_Kit_FlyerBody": (flyer_body, "none"),
    "SM_Kit_FlyerProp": (flyer_prop, "none"),
    "SM_Kit_FlyerShow": (lambda: tm.shown([(flyer_body, (0, 0, 0)), (flyer_prop, FLYER_PROP)]), "none"),
}
