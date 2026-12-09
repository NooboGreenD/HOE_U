"""Модели Мглистого Поморья и пролива: кирпичный порт, свайная деревня, паром (docs/41 §6.11; ref-94, 96, 97, 101).

Лицо на +X, начало на земле. У парома начало на воде, у свайного дома на настиле, у моста через канал на набережной.
"""
import math

import build_kit_meshes as kit
import building_meshes as bm
import dress_borpassazh_level as base
import ember_meshes as em
import shard_meshes as sm
import west_meshes as wm

Mesh = base.Mesh
DEEP = -260.0


def recolour(fn, swap):
    """Та же модель в другом материале."""
    m = fn()
    for a, b in swap.items():
        if a in m.parts:
            m.parts[b] = m.parts.pop(a)
    return m


def lattice(m, mat, a, b, w0, w1, bays, thick=9.0):
    """Решётчатая ферма от a до b в плоскости XZ: четыре пояса и раскосы."""
    dx, dz = b[0] - a[0], b[2] - a[2]
    n = math.hypot(dx, dz)
    up = (-dz / n, dx / n)

    def at(t, i, j):
        w = (w0 + (w1 - w0) * t) / 2
        return a[0] + dx * t + up[0] * i * w, a[1] + j * w, a[2] + dz * t + up[1] * i * w
    corners = ((-1, -1), (-1, 1), (1, 1), (1, -1))
    for c in corners:
        m.tube(mat, at(0, *c), at(1, *c), thick, thick * 0.8, 5)
    for k in range(bays):
        t0, t1 = k / bays, (k + 1) / bays
        for c, d in zip(corners, corners[1:] + corners[:1]):
            m.tube(mat, at(t0, *c), at(t1, *d), thick * 0.5, thick * 0.5, 4)
            m.tube(mat, at(t1, *c), at(t1, *d), thick * 0.5, thick * 0.5, 4)


# ---------------------------------------------------------------------------
# Порт
# ---------------------------------------------------------------------------
def canal_house(seed, lx, ly, brick, frame, cover):
    """Узкий дом над каналом: кирпичные этажи, сверху фахверк со свесом, щипец на улицу, блок для грузов."""
    m = Mesh(seed)
    z = 50.0
    m.box("Stone", (0, 0, (DEEP + z) / 2), (lx + 24, ly + 24, z - DEEP))
    top = z + 300.0 * brick
    m.box("Brick", (0, 0, (z + top) / 2), (lx, ly, top - z))
    n = 2 if ly < 800 else 3
    for f in range(brick):
        mid = z + 300 * f + 165
        m.box("Stone", (0, 0, z + 300 * (f + 1) - 8), (lx + 16, ly + 16, 16))
        for k in range(n):
            y = -ly / 2 + (k + 0.5) * ly / n
            if f or k:
                em.pane(m, lx / 2 + 2, y, mid, "x", 1, 78, 130, True)
            em.pane(m, -lx / 2 - 2, y, mid, "x", -1, 70, 110)
        for s in (-1, 1):
            for x in (-lx / 4, lx / 4):
                em.pane(m, x, s * (ly / 2 + 2), mid, "y", s, 70, 110)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(int((top - z) // 62)):
                m.box("Stone", (sx * (lx / 2 - 12), sy * (ly / 2 - 12), z + 31 + k * 62), (52 if k % 2 else 34, 34 if k % 2 else 52, 54))
    door = -ly / 2 + 0.5 * ly / n
    m.box("PaintTeal" if seed % 2 else "PaintRust", (lx / 2 + 6, door, z + 108), (14, 112, 216))
    m.box("Stone", (lx / 2 + 8, door, z + 232), (24, 160, 26))
    for k in range(3):
        m.box("Stone", (lx / 2 + 26 + 34 * k, door, z - 34 - 20 * k), (50, 170, 60))
    kit.lantern(m, lx / 2 + 46, door + 100, z + 240, 20)
    ex, ey = lx, ly
    for f in range(frame):
        ex, ey = ex + 56, ey + 20
        em.frame_floor(m, ex, ey, top, top + 270, 3, n)
        top += 270
    rise = ey * 0.72
    em.roof(m, ex, ey, top, rise, 34, cover)
    em.pane(m, ex / 2 + 2, 0, top + rise * 0.30, "x", 1, 80, 100)
    m.box("Timber", (ex / 2 + 70, 0, top + rise * 0.80), (190, 18, 22))            # балка с блоком
    m.tube("Coal", (ex / 2 + 140, 0, top + rise * 0.78), (ex / 2 + 140, 0, top + rise * 0.30), 2.5, 2.5, 4)
    m.tube("Brass", (ex / 2 + 140, -8, top + rise * 0.76), (ex / 2 + 140, 8, top + rise * 0.76), 15, 15, 12)
    for x in (-ex * 0.28, ex * 0.12):
        m.box("Brick", (x, ey * 0.17, top + rise * 0.86), (84, 96, rise * 0.75))
        for k in (-1, 1):
            m.tube("Cap", (x + k * 20, ey * 0.17, top + rise * 1.23), (x + k * 20, ey * 0.17, top + rise * 1.23 + 50), 13, 11, 8)
    return m


def tall_crane():
    """Кран Галереи: тележка, паровой барабан, стрела 24 м над водой (ref-94)."""
    m = Mesh(702)
    m.box("BlackMetal", (0, 0, 70), (600, 440, 60))
    for x in (-220, 220):
        for s in (-1, 1):
            m.tube("Steel", (x, s * 200, 42), (x, s * 244, 42), 46, 46, 14)
    m.tube("BlackMetal", (0, 0, 100), (0, 0, 190), 190, 170, 16)
    m.box("PaintRust", (-110, 0, 330), (330, 330, 280))
    m.box("Tar", (-110, 0, 480), (370, 370, 20))
    for s in (-1, 1):
        em.pane(m, -110, s * 168, 360, "y", s, 120, 90)
        m.face("BlackMetal", [(30, s * 120, 190), (270, s * 120, 190), (150, s * 120, 470)], (150, 0, 300), 0.9)
        m.face("BlackMetal", [(30, s * 116, 190), (270, s * 116, 190), (150, s * 116, 470)], (150, s * 900, 300), 0.7)
    m.tube("BlackMetal", (-200, 70, 480), (-200, 70, 760), 34, 30, 10)
    kit.ring(m, "Brass", (-200, 70, 750), 34, 5, 12)
    m.tube("Brass", (150, -130, 400), (150, 130, 400), 70, 70, 18)
    tip = (1080, 0, 2260)
    lattice(m, "BlackMetal", (150, 0, 330), tip, 190, 70, 12)
    m.tube("Brass", (1090, -26, 2270), (1090, 26, 2270), 62, 62, 18)
    for s in (-1, 1):
        m.tube("Coal", (-250, s * 60, 480), (tip[0], s * 20, tip[2]), 4, 4, 4)
    m.tube("Coal", (1140, 0, 2260), (1140, 0, 560), 4, 4, 5)
    m.blob("BlackMetal", (1140, 0, 520), (34, 34, 44), 8, 5, 0.05)
    kit.lantern(m, 560, 0, 1010, 60)
    return m


def canal_bridge():
    """Горбатый кирпичный мост 30 м вдоль X, проезд 6 м, в пролёте арка для лодок."""
    m, half, n, w = Mesh(703), 1500.0, 20, 330.0

    def top(x):
        return 190.0 * math.cos(math.pi * x / (2 * half)) ** 2 + 6

    def low(x):
        return -330 + 440 * math.sqrt(max(0.0, 1 - (x / 900.0) ** 2)) if abs(x) < 900 else -760.0
    xs = [-half + 2 * half * k / n for k in range(n + 1)]
    for a, b in zip(xs, xs[1:]):
        c = (a + b) / 2
        m.face("Stone", [(a, -w, top(a)), (b, -w, top(b)), (b, w, top(b)), (a, w, top(a))], (c, 0, -900), 0.9)
        m.face("Brick", [(a, -w, low(a)), (b, -w, low(b)), (b, w, low(b)), (a, w, low(a))], (c, 0, 900), 0.6)
        for s in (-1, 1):
            m.face("Brick", [(a, s * w, low(a)), (b, s * w, low(b)), (b, s * w, top(b)), (a, s * w, top(a))], (c, 0, 0), 0.9)
            deg = math.degrees(math.atan2(top(b) - top(a), b - a))
            m.box("Brick", (c, s * (w - 22), (top(a) + top(b)) / 2 + 42), (math.hypot(b - a, top(b) - top(a)) + 4, 44, 92), 0, deg)
            m.box("Stone", (c, s * (w - 22), (top(a) + top(b)) / 2 + 94), (math.hypot(b - a, top(b) - top(a)) + 4, 60, 16), 0, deg)
    for x in (-900, 900):
        m.face("Brick", [(x, -w, -760), (x, w, -760), (x, w, -330), (x, -w, -330)], (x * 3, 0, -500), 0.7)
    for k in range(13):
        a = math.pi * k / 12
        for s in (-1, 1):
            m.box("Stone", (900 * math.cos(a), s * (w + 5), -330 + 440 * math.sin(a)), (70, 16, 90), 0, math.degrees(a) - 90)
    for x in (-half + 60, half - 60):
        for s in (-1, 1):
            m.box("Stone", (x, s * (w - 22), 60), (90, 80, 200))
            kit.lantern(m, x, s * (w - 22), 250, 10)
    return m


def star_fort():
    """Звёздный форт 72 м: пять лучей, кирпичный эскарп, батарея в середине, казарма у стены, ворота на +X."""
    m, far, near, h, t = Mesh(704), 3550.0, 2250.0, 520.0, 300.0
    pts = []
    for k in range(5):
        for a, r in ((72 * k, near), (72 * k + 36, far)):
            pts.append((r * math.cos(math.radians(a)), r * math.sin(math.radians(a))))
    for k, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
        n = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        cut0, cut1 = (330 if k == 0 else 0), (330 if k == 9 else 0)
        a, b = (a[0] + ux * cut0, a[1] + uy * cut0), (b[0] - ux * cut1, b[1] - uy * cut1)
        n, yaw = math.dist(a, b), math.degrees(math.atan2(uy, ux))
        c = ((a[0] + b[0]) / 2 - uy * t / 2, (a[1] + b[1]) / 2 + ux * t / 2)
        m.box("Brick", (*c, (h - 500) / 2), (n + 60, t, h + 500), yaw)
        m.box("Stone", (*c, h + 10), (n + 70, t + 30, 22), yaw)
        out = (c[0] + uy * (t / 2 - 34), c[1] - ux * (t / 2 - 34))
        for q in range(int(n // 260)):
            s = -n / 2 + (q + 0.5) * n / int(n // 260)
            m.box("Brick", (out[0] + ux * s, out[1] + uy * s, h + 70), (170, 70, 110), yaw)
        for q in range(int(n // 520)):
            s = -n / 2 + (q + 0.5) * n / int(n // 520)
            x, y = c[0] + uy * (t / 2 + 4) + ux * s, c[1] - ux * (t / 2 + 4) + uy * s
            m.box("Coal", (x, y, 300), (70, 12, 46), yaw)
            m.box("Stone", (x, y, 336), (110, 18, 22), yaw)
    for s in (-1, 1):                               # воротный проезд
        m.box("Brick", (near - 120, s * 420, 160), (560, 260, 1320))
        kit.lantern(m, near + 190, s * 420, 400, 40)
        m.box("RedCloth", (near + 166, s * 420, 560), (5, 110, 280))
    m.box("Brick", (near - 120, 0, 660), (560, 620, 320))
    m.box("Stone", (near - 120, 0, 830), (620, 1160, 24))
    wm.round_tower(m, 560, 500, -300, 900, 18, 10)      # батарея
    m.tube("Stone", (0, 0, 900), (0, 0, 940), 590, 590, 18)
    for k in range(12):
        a = math.pi * k / 6
        m.box("Stone", (545 * math.cos(a), 545 * math.sin(a), 985), (70, 150, 100), math.degrees(a))
    m.tube("FreshWood", (0, 0, 930), (0, 0, 2100), 16, 9, 8)
    m.box("RedCloth", (150, 0, 1980), (290, 4, 170))
    m.box("Timber", (560, 0, 110), (30, 130, 230))
    for yaw in (120, 240):                          # казармы вдоль задних стен
        part = Mesh(7)
        part.box("Brick", (0, 0, 60), (560, 1180, 640))
        for k in range(4):
            em.pane(part, 282, -440 + 293 * k, 220, "x", 1, 70, 110, True)
        em.roof(part, 1180, 560, 380, 260, 40, "Tar", yaw=90)
        part.box("Brick", (-60, 300, 700), (90, 90, 330))
        a = math.radians(yaw)
        kit.merge(m, part, (1560 * math.cos(a), 1560 * math.sin(a), 0), yaw + 180)
    return m


def air_mast():
    """Причальная мачта 46 м: решётка, площадка, растяжки (ref-101)."""
    m = Mesh(705)
    m.box("Stone", (0, 0, -60), (640, 640, 200))
    part = Mesh(8)
    lattice(part, "BlackMetal", (0, 0, 0), (0.01, 0, 4000), 430, 130, 20, 12)
    kit.merge(m, part, (0, 0, 30))
    for z, r in ((3980, 230), (4180, 120)):
        m.tube("BlackMetal", (0, 0, z), (0, 0, z + 20), r, r, 14)
        kit.ring(m, "Brass", (0, 0, z + 110), r, 5, 18)
        for k in range(10):
            a = math.pi * k / 5
            m.box("BlackMetal", (r * math.cos(a), r * math.sin(a), z + 60), (6, 6, 100))
    m.tube("BlackMetal", (0, 0, 4000), (0, 0, 4560), 26, 8, 8)
    m.blob("Glow", (0, 0, 4580), (34, 34, 40), 8, 5, 0.05)
    for k in range(4):
        a = math.pi * (2 * k + 1) / 4
        m.tube("Coal", (40 * math.cos(a), 40 * math.sin(a), 3400), (1500 * math.cos(a), 1500 * math.sin(a), 0), 4, 4, 4)
        m.box("Stone", (1500 * math.cos(a), 1500 * math.sin(a), 0), (110, 110, 80))
    return m


def pump_house():
    """Насосная осушенной полосы: кирпичный корпус, труба, маховик, чугунные водоводы (ref-97)."""
    m, lx, ly, h = Mesh(706), 1160.0, 980.0, 640.0
    m.box("Stone", (0, 0, (DEEP + 60) / 2), (lx + 30, ly + 30, 60 - DEEP))
    m.box("Brick", (0, 0, 60 + (h - 60) / 2), (lx, ly, h - 60))
    for s in (-1, 1):
        for k in range(3):
            em.pane(m, -360 + 360 * k, s * (ly / 2 + 2), 330, "y", s, 110, 280, True)
        m.box("Stone", (0, s * (ly / 2 + 8), h - 14), (lx + 40, 20, 28))
    for s in (-1, 1):
        em.pane(m, lx / 2 + 2, s * 310, 330, "x", 1, 110, 280, True)
    m.box("PaintTeal", (lx / 2 + 8, 0, 190), (16, 210, 270))
    em.roof(m, lx, ly, h, 430, 46, "Tar")
    for k in range(16):
        z = DEEP + (1900 - DEEP) * k / 16
        m.tube("Brick", (-lx / 2 - 130, 260, z), (-lx / 2 - 130, 260, z + (1900 - DEEP) / 16 + 1), 130 - 3.4 * k, 127 - 3.4 * k, 12)
    m.tube("Stone", (-lx / 2 - 130, 260, 1880), (-lx / 2 - 130, 260, 1930), 96, 96, 12)
    y = ly / 2 + 90
    m.tube("BlackMetal", (80, y - 14, 250), (80, y + 14, 250), 250, 250, 26)
    m.tube("Brick", (80, y - 18, 250), (80, y + 18, 250), 206, 206, 26)
    for k in range(4):
        a = math.pi * k / 4
        m.box("Brass", (80, y, 250), (440, 44, 20), 0, math.degrees(a))
    for k in range(3):
        x = -420 + 130 * k
        m.tube("Patina", (x, -ly / 2, 150), (x, -ly / 2 - 150, 150), 44, 44, 12)
        m.tube("Patina", (x, -ly / 2 - 150, 190), (x, -ly / 2 - 150, -200), 44, 44, 12)
        kit.ring(m, "Brass", (x, -ly / 2 - 150, 60), 48, 7, 14)
    return m


# ---------------------------------------------------------------------------
# Топь
# ---------------------------------------------------------------------------
def thatch(m, lx, ly, z, rise):
    """Толстая тростниковая крыша ступенями."""
    em.roof(m, lx, ly, z, rise, 60, "Reed")
    slope, deg = math.hypot(ly / 2 + 60, rise), math.degrees(math.atan2(rise, ly / 2))
    for s in (-1, 1):
        for k in range(5):
            t = (k + 0.5) / 5
            y, up = s * (ly / 2 + 50) * (1 - t), z - 34 + (rise + 34) * t
            for j in range(6):
                x = -lx / 2 - 50 + (j + 0.5) * (lx + 100) / 6
                m.box("Reed", (x, y, up + 20 + m.rng.uniform(-5, 5)), (slope / 5 + 34, (lx + 100) / 6 + 4, 26), -90 * s, deg - 5)
    m.box("Reed", (0, 0, z + rise + 22), (lx + 130, 70, 40))
    for k in range(7):
        x = -lx / 2 + k * lx / 6
        for s in (-1, 1):
            m.tube("Timber", (x, s * 44, z + rise - 30), (x, -s * 14, z + rise + 76), 5, 4, 5)


def hut(m, lx, ly, z, h):
    m.box("GreyWood", (0, 0, z + h / 2), (lx - 10, ly - 10, h))
    for k in range(int(ly // 30)):
        for s in (-1, 1):
            m.box("GreyWood" if k % 4 else "Timber", (s * lx / 2, -ly / 2 + 15 + 30 * k, z + h / 2), (8, 27, h))
    for k in range(int(lx // 30)):
        for s in (-1, 1):
            m.box("GreyWood" if k % 4 else "Timber", (-lx / 2 + 15 + 30 * k, s * ly / 2, z + h / 2), (27, 8, h))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box("Timber", (sx * lx / 2, sy * ly / 2, z + h / 2), (24, 24, h))
    rise = ly * 0.62
    for s in (-1, 1):
        m.face("GreyWood", [(s * lx / 2, -ly / 2, z + h - 4), (s * lx / 2, ly / 2, z + h - 4), (s * lx / 2, 0, z + h + rise - 10)], (0, 0, z + h))
    m.box("Timber", (lx / 2 + 8, 0, z + 105), (14, 110, 210))
    for s in (-1, 1):
        em.pane(m, lx / 2 + 4, s * ly * 0.33, z + 140, "x", 1, 60, 70)
        for x in (-lx / 4, lx / 5):
            em.pane(m, x, s * (ly / 2 + 4), z + 140, "y", s, 60, 70)
    thatch(m, lx, ly, z + h, rise)


def stilt_house():
    """Дом охотника на сваях: начало на настиле, под полом вода (ref-96)."""
    m, lx, ly = Mesh(711), 660.0, 560.0
    m.box("Timber", (60, 0, -8), (880, 680, 16))
    for k in range(24):
        m.box("FreshWood" if k % 8 == 3 else "GreyWood", (-361 + 36.6 * k, 0, 2), (34, 684, 6))
    for x in (-340, -60, 220, 470):
        for s in (-1, 1):
            m.tube("Timber", (x, s * 310, -700), (x, s * 310, 4 if x < 400 else 110), 16, 14, 7)
            m.tube("Timber", (x, s * 310, -330), (x, -s * 310, -30), 8, 8, 5)
    hut(m, lx, ly, 6, 260)
    kit.lantern(m, lx / 2 + 60, 110, 240, 20)
    m.tube("BlackMetal", (-180, 110, 380), (-180, 110, 740), 13, 13, 8)
    for k in range(4):
        m.tube("Reed", (410, -290 + 34 * k, 8), (430, -290 + 34 * k, 190), 13, 17, 6)
    return m


def reed_cot():
    """Изба под тростником на земле."""
    m = Mesh(712)
    m.box("Stone", (0, 0, (DEEP + 40) / 2), (730, 590, 40 - DEEP))
    hut(m, 700, 560, 40, 250)
    m.box("Stone", (420, 0, 0), (110, 170, 60))
    m.box("Brick", (-190, 90, 560), (80, 80, 560))
    return m


def peat_stack():
    """Штабель торфяного кирпича под сушку."""
    m = Mesh(713)
    for row in range(6):
        n = 10 - row
        for k in range(n):
            for j in range(3 if row < 4 else 2):
                m.box("Peat", (-(n - 1) * 19 + k * 38, (j - (1 if row < 4 else 0.5)) * 62, 8 + row * 22), (34, 56, 20), m.rng.uniform(-9, 9))
    for s in (-1, 1):
        m.tube("Timber", (s * 205, -100, -10), (s * 180, 0, 170), 5, 4, 5)
        m.tube("Timber", (s * 205, 100, -10), (s * 180, 0, 170), 5, 4, 5)
    m.tube("Timber", (-200, 0, 166), (200, 0, 166), 5, 5, 5)
    for s in (-1, 1):
        m.face("Reed", [(-205, 0, 176), (205, 0, 176), (205, s * 92, 118), (-205, s * 92, 118)], (0, 0, 0), 0.9)
    return m


# ---------------------------------------------------------------------------
# Паром
# ---------------------------------------------------------------------------
# Размеры знает AHoeFerry: палубы, калитки, скамьи и колёса. Менять вместе.
DECK, UPPER, TOP = 330.0, 607.0, 863.0
GATE_X, GATE_Y = 900.0, 404.0
FERRY_BENCHES = [(60, -296, DECK, 90), (300, -296, DECK, 90), (60, 296, DECK, -90), (300, 296, DECK, -90), (-195, 0, DECK, 0), (-1020, -296, DECK, 90), (-1020, 296, DECK, -90),
                 (-895, 0, DECK, 180), (-40, -216, UPPER, 90), (-40, 216, UPPER, -90), (187, -175, UPPER, 0), (187, 175, UPPER, 0), (-545, -45, TOP, -90), (-545, 45, TOP, 90), (-915, 0, TOP, 180)]


def rail(m, pts, z=0.0):
    """Леер по точкам (x, y) на высоте z или (x, y, z)."""
    pts = [q if len(q) == 3 else (*q, z) for q in pts]
    for a, b in zip(pts, pts[1:]):
        for dz in (50, 104):
            m.tube("PaintCream", (a[0], a[1], a[2] + dz), (b[0], b[1], b[2] + dz), 3, 3, 4)
        n = max(1, round(math.dist(a[:2], b[:2]) / 170))
        for k in range(n + 1):
            x, y, h = (a[i] + (b[i] - a[i]) * k / n for i in range(3))
            m.box("PaintCream", (x, y, h + 52), (6, 6, 104))


def bench(m, x, y, z, yaw, soft):
    """Скамья на троих лицом на +X, 190 см."""
    b = Mesh(int(x) % 97)
    for s in (-1, 0, 1):
        b.box("CabWood", (0, s * 88, 20), (42, 6, 40))
    b.box("CabWood", (0, 0, 41), (46, 192, 6))
    b.box("CabWood", (-23, 0, 74), (6, 192, 62))
    if soft:
        for k in (-1, 0, 1):
            b.box("RedCloth", (2, k * 62, 47), (42, 58, 8))
            b.box("RedCloth", (-18, k * 62, 78), (6, 58, 44))
    for s in (-1, 1):
        b.box("Brass", (4, s * 94, 62), (40, 5, 5))
        b.box("Brass", (22, s * 94, 51), (5, 5, 24))
    kit.merge(m, b, (x, y, z), yaw)


def cabin(m, x0, x1, half, z, h, n, casing):
    """Салон с проходом насквозь: стены с окнами, двери в торцах, кожух машины посередине."""
    side, w = (x1 - x0) / n, 96.0
    for s in (-1, 1):
        wins = [x0 + (k + 0.5) * side for k in range(n)]
        kit.slab_wall(m, "PaintCream", x0, x1, s * half, z, z + h, [(x - w / 2, x + w / 2, z + 92, z + 192) for x in wins])
        for x in wins:
            for dx in (-w / 2, 0, w / 2):
                m.box("CabWood", (x + dx, s * half, z + 142), (6, 22, 106))
            for dz in (92, 166, 192):
                m.box("CabWood", (x, s * half, z + dz), (w + 10, 22, 6))
        a, b = x0 + 8, x1 - 8                                # панель изнутри
        m.box("CabWood", ((a + b) / 2, s * (half - 10), z + 42), (b - a, 4, 84))
        m.box("Brass", ((a + b) / 2, s * (half - 11), z + 86), (b - a, 6, 4))
    for x, o in ((x0, -1), (x1, 1)):
        for s in (-1, 1):
            y0, y1 = 60.0, half + 8
            win = (y0 + y1) / 2 + 12
            for lo, hi, za, zb in ((y0, win - 40, 0, h), (win + 40, y1, 0, h), (win - 40, win + 40, 0, 92), (win - 40, win + 40, 192, h)):
                m.box("PaintCream", (x, s * (lo + hi) / 2, z + (za + zb) / 2), (16, hi - lo, zb - za))
            for dy in (-40, 40):
                m.box("CabWood", (x, s * (win + dy), z + 142), (22, 6, 106))
            for dz in (92, 192):
                m.box("CabWood", (x, s * win, z + dz), (22, 86, 6))
            m.box("CabWood", (x, s * 62, z + 105), (24, 8, 210))
        m.box("PaintCream", (x, 0, z + (h + 212) / 2), (16, 120, h - 212))
        m.box("Brass", (x + o * 12, 0, z + 218), (8, 130, 10))
        m.box("CabWood", (x + o * 52, 64, z + 102), (100, 6, 200))      # распахнутая дверь
        m.box("Glow", (x + o * 52, 64, z + 145), (56, 8, 70))
    c0, c1, ch = casing
    m.box("CabWood", ((c0 + c1) / 2, 0, z + h / 2), (c1 - c0, 2 * ch, h))
    for s in (-1, 1):
        for x in (c0 + 120, (c0 + c1) / 2, c1 - 120):
            m.box("PaintTeal", (x, s * (ch + 2), z + 130), (130, 4, 150))
            kit.ring(m, "Brass", (x, s * (ch + 6), z + 150), 30, 4, 12, "y")
            m.tube("Paper", (x, s * (ch + 1), z + 150), (x, s * (ch + 6), z + 150), 28, 28, 12)
            m.box("Coal", (x + 6, s * (ch + 8), z + 158), (4, 3, 22), 0, 30)
    m.box("RedCloth", ((c1 + x1) / 2, 0, z + 9), (x1 - c1 - 30, 96, 3))
    m.box("RedCloth", ((c0 + x0) / 2, 0, z + 9), (c0 - x0 - 30, 96, 3))


def table(m, x, y, z, r=24):
    m.tube("BlackMetal", (x, y, z), (x, y, z + 6), r * 0.8, r * 0.7, 10)
    m.tube("Brass", (x, y, z), (x, y, z + 70), 4, 4, 8)
    m.tube("CabWood", (x, y, z + 70), (x, y, z + 75), r, r, 14)
    m.tube("PaintCream", (x + 8, y, z + 75), (x + 8, y, z + 84), 4, 5, 8)
    m.box("Paper", (x - 8, y + 4, z + 76), (18, 24, 1), 20)


def ferry():
    """Колёсный паром 46 м (ref-101): нос на +X, начало на воде. Палуба с салоном, над ней прогулочная с малым салоном, наверху смотровая площадка и рубка."""
    m, deck = Mesh(721), DECK
    ribs = wm.hull(m, 4600, 940, -240, deck + 26, "Coal", 0.36, 18)
    for a, b in zip(ribs, ribs[1:]):                # латунный пояс по борту
        for s in (2, 4):
            m.tube("Brass", (a[s][0], a[s][1] * 1.01, a[s][2] - 30), (b[s][0], b[s][1] * 1.01, b[s][2] - 30), 7, 7, 5)
            m.tube("PaintRust", (a[s][0], a[s][1] * 0.80, 6), (b[s][0], b[s][1] * 0.80, 6), 10, 10, 5)
    for s in (2, 4):                                # леер с проёмом под калитку
        line = [(r[s][0], r[s][1] * 0.95, r[s][2] - 12) for r in ribs]

        def at(x):
            a, b = next((a, b) for a, b in zip(line, line[1:]) if a[0] <= x <= b[0])
            return tuple(a[i] + (b[i] - a[i]) * (x - a[0]) / (b[0] - a[0]) for i in range(3))
        rail(m, [q for q in line if q[0] < GATE_X - 90] + [at(GATE_X - 90)])
        rail(m, [at(GATE_X + 90)] + [q for q in line if q[0] > GATE_X + 90])
    rail(m, [(ribs[0][2][0] + 6, ribs[0][2][1] * 0.95, ribs[0][2][2] - 12), (ribs[0][4][0] + 6, ribs[0][4][1] * 0.95, ribs[0][4][2] - 12)])
    casing = (-860.0, -230.0, 110.0)
    cabin(m, -1500, 480, 330, deck, 262, 11, casing)
    m.box("FreshWood", (-430, 0, UPPER - 8), (2140, 880, 16))
    m.box("PaintCream", (-510, 0, UPPER - 17), (1964, 644, 4))
    rail(m, [(-1495, 190), (-1495, -435), (635, -435), (635, 435), (-1495, 435), (-1495, 310)], UPPER)
    for x in range(-1470, 620, 298):
        for s in (-1, 1):
            m.tube("PaintCream", (x, s * 428, deck), (x, s * 428, UPPER - 16), 6, 6, 6)
            m.box("Brass", (x, s * 428, UPPER - 30), (40, 12, 12))
    bm.stairs(m, ((-1864, 250), (1, 0), 112, 14, 26), UPPER - 280)
    cabin(m, -1000, 150, 250, UPPER, 240, 7, casing)
    m.box("FreshWood", (-270, 0, TOP - 8), (1560, 620, 16))
    m.box("PaintCream", (-425, 0, TOP - 17), (1134, 484, 3))
    rail(m, [(-1045, -240), (-1045, -305), (505, -305), (505, 305), (-1045, 305), (-1045, -120)], TOP)
    for x in (270, 490):
        for s in (-1, 1):
            m.tube("PaintCream", (x, s * 296, UPPER), (x, s * 296, TOP - 16), 6, 6, 6)
    for s in (-1, 1):
        m.tube("PaintCream", (-1036, s * 296, UPPER), (-1036, s * 296, TOP - 16), 6, 6, 6)
    bm.stairs(m, ((-1388, -180), (1, 0), 112, 13, 26), TOP - 260)
    # Салон: буфет, столики, лампы.
    m.box("CabWood", (-1330, 262, deck + 52), (230, 46, 104))
    m.box("Brass", (-1330, 262, deck + 106), (240, 56, 5))
    m.tube("Brass", (-1380, 262, deck + 108), (-1380, 262, deck + 158), 17, 13, 12)
    for k in range(5):
        m.tube("PaintCream", (-1330 + 22 * k, 258, deck + 108), (-1330 + 22 * k, 258, deck + 118), 4, 5, 8)
    m.box("CabWood", (-1330, 312, deck + 160), (220, 14, 8))
    for k in range(9):
        m.tube("PaintTeal" if k % 3 else "Glow", (-1425 + 23 * k, 312, deck + 164), (-1425 + 23 * k, 312, deck + 188), 5, 3, 7)
    for y in (-292, 292):
        table(m, 180, y, deck)
    table(m, -1390, -250, deck, 34)
    table(m, 100, 205, UPPER, 22)
    table(m, 100, -205, UPPER, 22)
    for x, y, z in ((130, 0, deck + 210), (330, -170, deck + 210), (330, 170, deck + 210), (-1180, 0, deck + 210), (-545, -220, deck + 210), (-545, 220, deck + 210), (-40, 0, UPPER + 190)):
        kit.lantern(m, x, y, z, 16)
    for n, (x, y, z, yaw) in enumerate(FERRY_BENCHES):
        bench(m, x, y, z, yaw, n < 10)
    # Рубка и трубы.
    m.box("CabWood", (180, 0, TOP + 50), (260, 340, 100))
    m.box("CabWood", (180, 0, TOP + 215), (260, 340, 30))
    for y in (-110, 0, 110):
        m.box("Glow", (306, y, TOP + 150), (6, 92, 100))
    for s in (-1, 1):
        m.box("Glow", (180, s * 166, TOP + 150), (200, 6, 100))
        for x in (60, 180, 300):
            m.box("CabWood", (x, s * 164, TOP + 150), (16, 14, 100))
    for y in (-163, -55, 55, 163):
        m.box("CabWood", (302, y, TOP + 150), (16, 14, 100))
    m.box("CabWood", (56, 0, TOP + 150), (12, 340, 100))
    m.box("PaintTeal", (48, 0, TOP + 104), (6, 100, 200))
    m.box("Tar", (180, 0, TOP + 238), (330, 410, 16))
    for x in (-760, -330):
        m.tube("Brass", (x, 0, TOP - 10), (x, 0, 1510), 88, 82, 18)
        m.tube("Coal", (x, 0, 1510), (x, 0, 1670), 86, 88, 18)
        kit.ring(m, "BlackMetal", (x, 0, 1500), 90, 8, 18)
    for s in (-1, 1):                                             # подзорные трубы на смотровой площадке
        for x in (-960, 460):
            m.tube("BlackMetal", (x, s * 262, TOP), (x, s * 262, TOP + 118), 12, 5, 8)
            m.tube("Brass", (x - 14, s * 250, TOP + 124), (x + 10, s * 300, TOP + 134), 5, 9, 10)
        y0, y1, cx, r = s * 462, s * 690, -540, 400                # кожухи колёс, сами колёса крутит AHoeFerry
        n = 16
        arc = [(cx - r * math.cos(math.pi * k / n), 200 + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
        for (xa, za), (xb, zb) in zip(arc, arc[1:]):
            m.face("PaintCream", [(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], (cx, (y0 + y1) / 2, 200), 0.9)
        m.face("Coal", [(x, y1, z) for x, z in arc], (cx, 0, 200))
        m.face("PaintCream", [(x, y0, z) for x, z in arc], (cx, s * 900, 200), 0.8)
        for d in (-1, 1):
            m.box("Coal", (cx + d * (r + 65), (y0 + y1) / 2, 290), (130, abs(y1 - y0), 24))
        for k in range(1, 12):
            a = math.pi * k / 12
            m.tube("Brass", (cx - 90 * math.cos(a), y1 + s * 5, 200 + 90 * math.sin(a)), (cx - 350 * math.cos(a), y1 + s * 5, 200 + 350 * math.sin(a)), 7, 5, 5)
        for a0, b0 in zip(arc, arc[1:]):
            m.tube("Brass", (a0[0], y1 + s * 4, a0[1]), (b0[0], y1 + s * 4, b0[1]), 10, 10, 5)
    m.tube("FreshWood", (1500, 0, deck), (1500, 0, 1750), 17, 9, 8)      # мачта с флагом
    m.box("RedCloth", (1390, 0, 1660), (200, 4, 130))
    m.tube("Coal", (1500, 0, 1700), (2240, 0, 500), 2.5, 2.5, 4)
    m.tube("Coal", (1500, 0, 1700), (-330, 0, 1500), 2.5, 2.5, 4)
    for x, y in ((700, -250), (700, 250), (1300, -220), (1300, 220), (-2000, -230), (-2000, 120)):
        m.tube("BlackMetal", (x, y, deck), (x, y, deck + 200), 5, 4, 6)
        kit.lantern(m, x, y, deck + 250, 4)
    for x, y, k in ((1230, 140, 0), (1330, -160, 1), (1660, 90, 2), (-2080, -60, 3)):     # груз на баке
        for j in range(3):
            m.box("FreshWood" if (j + k) % 2 else "Canvas", (x + 70 * (j % 2), y + (30 if j == 2 else 0), deck + 46 + 66 * (j // 2)), (66, 66, 64), 9 * j + 20 * k)
    return m


def ferry_wheel():
    """Гребное колесо: ось вдоль Y, начало в середине."""
    m = Mesh(723)
    m.tube("BlackMetal", (0, -110, 0), (0, 110, 0), 20, 20, 10)
    for k in range(14):
        a = 2 * math.pi * k / 14
        x, z = 330 * math.cos(a), 330 * math.sin(a)
        m.box("PaintRust", (x, 0, z), (90, 190, 10), 0, math.degrees(a))
        for y in (-74, 74):
            m.tube("BlackMetal", (0, y, 0), (x, y, z), 7, 6, 5)
    for y in (-74, 74):
        kit.ring(m, "BlackMetal", (0, y, 0), 300, 7, 14, "y")
    return m


def ferry_gate():
    """Калитка леера, 180 см вдоль X."""
    m = Mesh(724)
    for z in (16, 60, 104):
        m.box("Brass", (0, 0, z), (172, 5, 6))
    for x in (-84, -28, 28, 84):
        m.box("PaintTeal", (x, 0, 60), (6, 7, 92))
    m.box("PaintTeal", (0, 0, 60), (60, 4, 60))
    return m


def ferry_gangway():
    """Трап от борта на причал: начало у борта, длина 475 вдоль +X, спускается на 38 см."""
    m, n = Mesh(725), 475.0
    deg = -math.degrees(math.atan2(38, n))
    m.box("FreshWood", (n / 2, 0, -13), (n + 6, 150, 8), 0, deg)
    for k in range(1, 16):
        m.box("Timber", (n * k / 16, 0, 10 - 38 * k / 16 - 1), (5, 140, 5), 0, deg)
    for s in (-1, 1):
        m.box("Timber", (n / 2, s * 72, -14), (n, 8, 16), 0, deg)
        for k in range(4):
            x = 20 + k * 130
            m.tube("Brass", (x, s * 72, 6 - 38 * x / n), (x, s * 72, 106 - 38 * x / n), 3, 3, 6)
        m.tube("Canvas", (20, s * 72, 102), (410, s * 72, 72), 2.5, 2.5, 5)
    return m


def ferry_stop():
    """Касса парома: будка, колокол, столб с расписанием."""
    m = Mesh(722)
    m.box("CabWood", (-60, 0, 118), (150, 190, 236))
    m.box("Brass", (18, 0, 96), (12, 150, 8))
    m.box("Glow", (17, 0, 158), (4, 110, 80))
    for y in (-58, 0, 58):
        m.box("Brass", (21, y, 158), (3, 4, 84))
    em.roof(m, 210, 180, 236, 70, 22, "Tar", (-60, 0, 0), 90)
    kit.lantern(m, 40, 110, 236, 16)
    m.tube("Timber", (30, -150, 0), (30, -150, 270), 9, 8, 7)
    m.box("Timber", (60, -150, 262), (90, 10, 10))
    m.tube("Brass", (90, -150, 256), (90, -150, 214), 8, 24, 12)
    m.tube("Coal", (90, -150, 214), (90, -150, 150), 2, 2, 4)
    m.box("PaintTeal", (30, 150, 170), (8, 110, 130))
    m.box("Paper", (36, 150, 172), (3, 92, 110))
    m.tube("Timber", (26, 150, 0), (26, 150, 236), 7, 7, 6)
    return m


def ferry_map():
    """Карта пролива у кассы: щит на двух столбах под козырьком, лицом к +Y. Лист внутри рамы кладёт AHoeFerryMap (260 x 146, центр Z 160)."""
    m = Mesh(731)
    for s in (-1, 1):
        m.tube("Timber", (s * 140, 0, 0), (s * 140, 0, 262), 8, 7, 8)
        m.box("Stone", (s * 140, 0, 6), (34, 34, 12))
        m.box("Timber", (s * 133, 6, 160), (8, 12, 162))
        m.box("Timber", (0, 6, 160 + s * 77), (274, 12, 8))
        m.box("Brass", (0, 9, 160 + s * 72.5), (262, 4, 2))
        m.box("Brass", (s * 129, 9, 160), (2, 4, 147))
        m.tube("Brass", (s * 70, 6, 250), (s * 70, 34, 252), 1.6, 1.6, 6)
        m.tube("BlackMetal", (s * 70, 34, 254), (s * 70, 34, 244), 4, 11, 10)
        m.blob("Glow", (s * 70, 34, 243), (6, 6, 4), 8, 5, 0)
    m.box("PaintTeal", (0, 2, 160), (272, 6, 158))
    m.box("PaintTeal", (0, 4, 66), (272, 5, 18))
    m.box("Tar", (0, 8, 268), (320, 90, 6))
    return m


POMOR = {
    "SM_West_CanalHouseA": (lambda: canal_house(701, 900, 660, 2, 1, "Tar"), "complex"), "SM_West_CanalHouseB": (lambda: canal_house(730, 980, 860, 1, 2, "PaintRust"), "complex"),
    "SM_West_TallCrane": (tall_crane, "complex"), "SM_West_CanalBridge": (canal_bridge, "complex"), "SM_West_StarFort": (star_fort, "complex"), "SM_West_AirMast": (air_mast, "complex"),
    "SM_West_PumpHouse": (pump_house, "complex"), "SM_West_StiltHouse": (stilt_house, "complex"), "SM_West_ReedCot": (reed_cot, "complex"), "SM_West_PeatStack": (peat_stack, "box"),
    "SM_West_BrickWall": (lambda: recolour(sm.stone_wall, {"Stone": "Brick"}), "complex"), "SM_West_BrickTower": (lambda: recolour(sm.stone_tower, {"Stone": "Brick"}), "complex"),
    "SM_West_BrickGate": (lambda: recolour(sm.stone_gate, {"Stone": "Brick"}), "complex"),
}
KIT = {"SM_Kit_Ferry": (ferry, "complex"), "SM_Kit_FerryStop": (ferry_stop, "none"), "SM_Kit_FerryMap": (ferry_map, "none"), "SM_Kit_FerryWheel": (ferry_wheel, "none"), "SM_Kit_FerryGate": (ferry_gate, "complex"),
       "SM_Kit_FerryGangway": (ferry_gangway, "complex")}
