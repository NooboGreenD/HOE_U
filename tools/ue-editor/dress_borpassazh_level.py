#!/usr/bin/env python3
"""Окружение уровня «Бор-Пассаж» (BorPassazh.umap): рельеф, закатный свет, лес, постройки, навмеш.

Запуск в редакторе UE 5.8:  py "E:/HOE_5/HOE_U/tools/ue-editor/dress_borpassazh_level.py"

Повторный запуск безопасен: удаляются и строятся заново только акторы с тегом HoeDressing,
а меши и материалы в /Game/HOE/Art/Environment/Ashwood обновляются на месте.
Игровые HOE-акторы (docs/borpassazh_layout.json) скрипт не двигает. Карту НЕ сохраняет:
проверьте результат и сохраните сами (Ctrl+S) либо вызовите build(save=True).

Условия, которые нельзя нарушать:
  * в игровой зоне (FLAT) земля ровно на Z=0: поезд, враги, караван и ландмарки
    AHoeAshwoodAtmosphere ставятся на эту высоту;
  * KEEPOUT, рельсы (RAIL) и коридор каравана остаются свободными от препятствий.
"""
import math
import random

import unreal  # type: ignore

LOG = "[DRESS-BORPASSAZH]"
MAP_PATH = "/Game/HOE/Maps/BorPassazh"
ROOT = "/Game/HOE/Art/Environment/Ashwood"
MESH_DIR = ROOT + "/Meshes"
MAT_DIR = ROOT + "/Materials"
TAG = "HoeDressing"
SEED = 1907

# ---------------------------------------------------------------------------
# Планировка (мировые сантиметры)
# ---------------------------------------------------------------------------
FLAT = (-2600.0, 8600.0, -5900.0, 8400.0)  # x0, x1, y0, y1: ровная игровая зона у станции
# Ровные поляны подзон у своих участков кольца (x, y, радиус). Сдвиг подзон: AHoeStationHub::GetSubzoneOffset.
GLADES = [(7565.0, -10800.0, 2300.0), (16100.0, -4100.0, 2300.0), (12150.0, 14450.0, 2500.0)]
RING_BOX = (-3000.0, 22500.0, -19000.0, 21500.0)
HALF = 50000.0                             # рельеф 1x1 км, как Floor_1km

# Точки RailSpline из AHoeStationHub (станция 800,-700, yaw -90): тестовое кольцо 900 м.
RAIL = [(1345, 6925), (1345, 4113), (1345, 1300), (1345, -1513), (1345, -4325), (1345, -7138),
        (1696, -9917), (2923, -12434), (4902, -14415), (7417, -15646), (10195, -16000), (12984, -15726),
        (15541, -14585), (17588, -12675), (18904, -10203), (19345, -7438), (19345, -4625), (19345, -1813),
        (19345, 1000), (19345, 3813), (19345, 6625), (19345, 9438), (18994, 12217), (17767, 14734),
        (15788, 16715), (13273, 17946), (10495, 18300), (7706, 18026), (5149, 16885), (3102, 14975),
        (1786, 12503), (1345, 9738)]

# Закат виден через вырубку смолокуров: в этом секторе низкие холмы и почти нет деревьев.
SUN_AZIMUTH = -50.0   # где стоит солнце (градусы от +X)
SUN_ELEVATION = 17.0
GAP_ORIGIN = (1000.0, 200.0)
GAP_HALF_ANGLE = 15.0

PATHS = [
    [(-2300, 0), (-600, 0), (300, 0), (440, 0)],
    [(-1300, 0), (-1500, -900), (-1000, -1900), (200, -2500), (900, -3300), (1900, -3200), (2700, -2200)],
    [(-1300, 0), (-1500, 900), (-900, 1800), (-900, 3900)],
    [(2700, -2200), (3600, -2700), (6500, -2900), (10500, -3700), (14600, -3600)],
    [(2700, -2200), (3950, -1100), (5500, 1800), (7600, 6800), (9600, 11500), (10700, 13900)],
    [(2700, -2200), (3500, -5200), (5600, -8600), (7300, -10600)],
    [(1800, 1300), (2300, 2700), (4300, 2500), (5500, 1800)],
]

# Точки появления врагов: (метка, x, y, класс, сколько живых, секунд до возврата, Покой, Тревога, Явь).
ENEMY_POINTS = [
    ("Spawn_Sawmill", 5000, -1700, "HoeWalkerEnemy", 2, 90, True, True, True),
    ("Spawn_NearForest", 5600, -4300, "HoePressurerEnemy", 2, 75, False, True, True),
    ("Spawn_FarForest", 6300, 4200, "HoeWalkerEnemy", 2, 90, True, True, True),
    ("Spawn_WatchPost", -1500, 4600, "HoePressurerEnemy", 2, 75, False, True, True),
    ("Spawn_ShardWoods", 6000, -9900, "HoeWalkerEnemy", 3, 90, True, True, True),
    ("Spawn_TarYard", 14700, -5300, "HoeWalkerEnemy", 3, 90, True, True, True),
    ("Spawn_TarYardGuard", 16300, -2500, "HoeShieldbearerEnemy", 1, 120, True, True, True),
    ("Spawn_LakeShore", 10300, 12700, "HoeWalkerEnemy", 2, 90, True, True, True),
    ("Spawn_LakeGuard", 10200, 15700, "HoeShieldbearerEnemy", 1, 120, True, True, True),
]
# Места очагов «Яви»: (метка, x, y, как назвать место игрокам).
SITE_POINTS = [
    ("Site_Sawmill", 4700, -200, "у лесопилки"), ("Site_Village", -2000, -3600, "за посёлком"),
    ("Site_Forest", 5200, 5600, "в бору за путями"), ("Site_ShardWoods", 8800, -9700, "в Лесу Осколков"),
    ("Site_TarYard", 14300, -2300, "у смолокурни"), ("Site_Lake", 12000, 12000, "у Капища-озера"),
]

# Круги, где уже стоят игровые акторы или рантайм-ландмарки: (x, y, радиус).
KEEPOUT = [
    (-600, 0, 800), (100, -450, 750), (250, 720, 950), (665, -591, 700), (2800, 900, 1250),
    # Лес Осколков (веха, баррикада, олень, 8 лиственниц AHoeAshwoodAtmosphere)
    (7320, -12920, 420), (7400, -12040, 350), (7240, -11680, 350), (7580, -11560, 500), (6750, -12650, 300),
    (7080, -13050, 300), (7480, -12720, 300), (7560, -13280, 300), (7960, -12880, 300), (8120, -13450, 300),
    (8380, -12550, 300),
    # Смолокурня
    (15520, -4020, 800), (15400, -3240, 350), (15560, -2780, 500),
    # Капище-озеро
    (10940, 14400, 400), (10620, 14780, 500), (10820, 14120, 450), (12150, 14450, 1750), (12850, 14450, 900),
    # Баррикада на путях
    (1345, -5300, 400),
]
KEEPOUT += [(720, y, 430) for y in range(-1300, 8001, 500)]  # перрон и касса
KEEPOUT += [(p[1], p[2], 420) for p in ENEMY_POINTS] + [(p[1], p[2], 620) for p in SITE_POINTS]
CARAVAN = (60.0, 460.0, 1300.0, 3900.0)

CABINS = [(-2000, -1200, 20), (-2000, 1200, -25), (-800, -2400, 80), (-400, 2800, -95), (-2800, 0, 0)]
SAWMILL = (2800, -1600)
TAR_YARD = (16400, -4300)


# ---------------------------------------------------------------------------
# Математика
# ---------------------------------------------------------------------------
def _hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, seed=0):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(x, y, octaves=4, seed=0):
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


def flat_distance(x, y):
    dx = max(FLAT[0] - x, 0.0, x - FLAT[1])
    dy = max(FLAT[2] - y, 0.0, y - FLAT[3])
    d = math.hypot(dx, dy)
    for cx, cy, r in GLADES:
        d = min(d, max(0.0, math.hypot(x - cx, y - cy) - r))
    return d


def gap(x, y):
    """1 в створе заката, 0 вне его."""
    ang = math.degrees(math.atan2(y - GAP_ORIGIN[1], x - GAP_ORIGIN[0])) - SUN_AZIMUTH
    return 1.0 - smooth(GAP_HALF_ANGLE * 0.6, GAP_HALF_ANGLE * 1.5, abs((ang + 180) % 360 - 180))


def height(x, y):
    d = flat_distance(x, y)
    if d <= 0.0:
        return 0.0
    h = smooth(0, 11000, d) * (500 + 2500 * fbm(x / 9000, y / 9000, 4, 3))
    h += smooth(14000, 40000, d) * 2600 * fbm(x / 16000, y / 16000, 3, 40)
    h *= 1.0 - 0.80 * gap(x, y)
    if RING_BOX[0] < x < RING_BOX[1] + 4000 and RING_BOX[2] - 4000 < y < RING_BOX[3] + 4000:
        h *= smooth(800, 5000, rail_distance(x, y))  # путь лежит на Z=0, рельеф расступается
    return h


def rail_samples():
    """Замкнутый сплайн UE с авто-касательными (кубический Эрмит)."""
    pts, n = [], len(RAIL)
    for i in range(n):
        p0, p1, p2, p3 = RAIL[i - 1], RAIL[i], RAIL[(i + 1) % n], RAIL[(i + 2) % n]
        for k in range(16):
            t = k / 16.0
            h = (2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2)
            pts.append(tuple(h[0] * p1[a] + h[1] * (p2[a] - p0[a]) / 2 + h[2] * p2[a] + h[3] * (p3[a] - p1[a]) / 2
                             for a in (0, 1)))
    return pts


RAIL_PTS = rail_samples()


def rail_distance(x, y):
    return math.sqrt(min((x - a) ** 2 + (y - b) ** 2 for a, b in RAIL_PTS))


def path_distance(x, y):
    best = 1e18
    for line in PATHS:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            dx, dy = bx - ax, by - ay
            t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2)
    return math.sqrt(best)


def is_free(x, y, radius, extra=(), rail=560.0, path=170.0):
    """Можно ли поставить препятствие радиуса radius."""
    if rail_distance(x, y) < rail + radius:
        return False
    if flat_distance(x, y) > 2500:
        return path_distance(x, y) > path + radius
    for cx, cy, r in list(KEEPOUT) + list(extra):
        if (x - cx) ** 2 + (y - cy) ** 2 < (r + radius) ** 2:
            return False
    if CARAVAN[0] - radius < x < CARAVAN[1] + radius and CARAVAN[2] - radius < y < CARAVAN[3] + radius:
        return False
    return path_distance(x, y) > path + radius


# ---------------------------------------------------------------------------
# Построитель мешей (плоские грани, слоты материалов)
# ---------------------------------------------------------------------------
class Mesh:
    def __init__(self, seed=0):
        self.rng = random.Random(seed)
        self.parts = {}

    def face(self, mat, pts, out=None, shade=None):
        """Выпуклый многоугольник; out: точка внутри тела, от которой грань смотрит наружу."""
        a, b, c = pts[0], pts[1], pts[2]
        u = [c[i] - a[i] for i in range(3)]
        v = [b[i] - a[i] for i in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        ln = math.sqrt(sum(k * k for k in n))
        if ln < 1e-6:
            return
        n = [k / ln for k in n]
        if out is not None:
            mid = [sum(p[i] for p in pts) / len(pts) - out[i] for i in range(3)]
            if sum(mid[i] * n[i] for i in range(3)) < 0:
                pts = list(reversed(pts))
                n = [-k for k in n]
        part = self.parts.setdefault(mat, ([], [], [], []))
        base = len(part[0])
        s = shade if shade is not None else self.rng.uniform(0.62, 0.95)
        for p in pts:
            part[0].append(p)
            part[1].append(n)
            part[2].append(s)
        for i in range(1, len(pts) - 1):
            part[3].append((base, base + i, base + i + 1))

    def box(self, mat, center, size, yaw=0.0, pitch=0.0):
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

        def tr(x, y, z):
            x, z = x * cp - z * sp, x * sp + z * cp
            return (center[0] + x * cy - y * sy, center[1] + x * sy + y * cy, center[2] + z)
        hx, hy, hz = (s / 2.0 for s in size)
        v = [tr(x, y, z) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
        shade = self.rng.uniform(0.62, 0.95)
        for q in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
            self.face(mat, [v[i] for i in q], center, shade)

    def tube(self, mat, p0, p1, r0, r1, sides=8, cap=None):
        d = [p1[i] - p0[i] for i in range(3)]
        ln = math.sqrt(sum(k * k for k in d))
        d = [k / ln for k in d]
        ref = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
        u = [d[1] * ref[2] - d[2] * ref[1], d[2] * ref[0] - d[0] * ref[2], d[0] * ref[1] - d[1] * ref[0]]
        lu = math.sqrt(sum(k * k for k in u))
        u = [k / lu for k in u]
        w = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]

        def ring(p, r):
            return [tuple(p[i] + r * (math.cos(a) * u[i] + math.sin(a) * w[i]) for i in range(3))
                    for a in (2 * math.pi * k / sides for k in range(sides))]
        a, b = ring(p0, r0), ring(p1, r1)
        mid = [(p0[i] + p1[i]) / 2 for i in range(3)]
        for k in range(sides):
            m = (k + 1) % sides
            self.face(mat, [a[k], a[m], b[m], b[k]], mid)
        self.face(cap or mat, a, mid)
        self.face(cap or mat, b, mid)

    def skirt(self, mat, z_low, z_top, radius, sides, droop):
        """Ярус хвои: рваный конус с тёмной нижней стороной."""
        rng, off = self.rng, self.rng.uniform(0, 6.28)
        ring = []
        for k in range(sides):
            a = off + 2 * math.pi * k / sides
            r = radius * (rng.uniform(0.90, 1.12) if k % 2 == 0 else rng.uniform(0.60, 0.76))
            ring.append((r * math.cos(a), r * math.sin(a), z_low - (droop if k % 2 == 0 else 0)))
        top, under = (0, 0, z_top), (0, 0, z_low + (z_top - z_low) * 0.3)
        for k in range(sides):
            m = (k + 1) % sides
            self.face(mat, [ring[k], ring[m], top], (0, 0, z_low))
            self.face(mat, [ring[k], ring[m], under], (0, 0, z_top), 0.45)

    def blob(self, mat, center, size, seg=7, rings=4, rough=0.22):
        rng = self.rng
        rows = [[(center[0], center[1], center[2] - size[2])]]
        for r in range(1, rings):
            phi = math.pi * r / rings - math.pi / 2
            row = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                j = rng.uniform(1 - rough, 1 + rough)
                row.append((center[0] + size[0] * j * math.cos(phi) * math.cos(a),
                            center[1] + size[1] * j * math.cos(phi) * math.sin(a),
                            center[2] + size[2] * j * math.sin(phi)))
            rows.append(row)
        rows.append([(center[0], center[1], center[2] + size[2])])
        for r in range(rings):
            a, b = rows[r], rows[r + 1]
            for k in range(seg):
                m = (k + 1) % seg
                if len(a) == 1:
                    self.face(mat, [a[0], b[k], b[m]], center)
                elif len(b) == 1:
                    self.face(mat, [a[k], a[m], b[0]], center)
                else:
                    self.face(mat, [a[k], a[m], b[k]], center)
                    self.face(mat, [a[m], b[m], b[k]], center)


# ---------------------------------------------------------------------------
# Формы
# ---------------------------------------------------------------------------
def larch(seed, h, base_r, layers, crown_from, brass=()):
    """brass: высоты латунных наростов на стволе (ref-11, ref-18)."""
    m = Mesh(seed)
    m.tube("Bark", (0, 0, -60), (0, 0, h * 0.5), base_r, base_r * 0.62, 8)
    m.tube("Bark", (0, 0, h * 0.5), (0, 0, h * 0.97), base_r * 0.62, 5, 6)
    for i in range(layers):
        t = i / (layers - 1.0)
        z = h * (crown_from + (0.93 - crown_from) * t)
        m.skirt("Needles", z, z + h * (0.15 - 0.06 * t), h * (0.135 - 0.105 * t) * m.rng.uniform(0.9, 1.1), 12,
                h * 0.02)
    for z in brass:
        r, a = base_r * (1 - 0.38 * z / (h * 0.5)), m.rng.uniform(0, 6.28)
        lip = (6 * math.cos(a), 6 * math.sin(a), z)
        m.tube("Brass", (0, 0, z - 16), lip, r * 1.05, r * 1.55, 10)
        m.tube("Brass", lip, (0, 0, z + 20), r * 1.55, r * 1.02, 10)
        m.blob("Brass", (r * 1.2 * math.cos(a), r * 1.2 * math.sin(a), z - 10), (r * 0.6, r * 0.6, r * 0.42), 7, 4, 0.12)
    return m


def dead_larch():
    m = Mesh(21)
    m.tube("Bark", (0, 0, -50), (30, 10, 900), 34, 22, 7)
    m.tube("Bark", (30, 10, 900), (10, -20, 1650), 22, 5, 6)
    for i in range(9):
        z, a = 480 + i * 115, i * 2.4
        ln = 190 - i * 14
        m.tube("Bark", (22, 5, z), (22 + ln * math.cos(a), 5 + ln * math.sin(a), z + 40), 7, 2, 4)
    return m


def stump():
    m = Mesh(22)
    m.tube("Bark", (0, 0, -30), (0, 0, 48), 52, 38, 9, "FreshWood")
    for k in range(5):
        a = k * 1.26
        m.tube("Bark", (25 * math.cos(a), 25 * math.sin(a), 18),
               (85 * math.cos(a), 85 * math.sin(a), -12), 15, 6, 5)
    return m


def fallen_log():
    m = Mesh(23)
    m.tube("Bark", (-420, 0, 30), (420, 12, 26), 38, 26, 8, "FreshWood")
    m.tube("Bark", (60, 0, 40), (110, 70, 120), 8, 3, 5)
    m.tube("Bark", (-160, 0, 40), (-190, -60, 100), 8, 3, 5)
    return m


def log_pile():
    m = Mesh(24)
    for row, cnt in enumerate((6, 5, 4, 3)):
        for k in range(cnt):
            y = (k - (cnt - 1) / 2.0) * 58
            s = m.rng.uniform(-25, 25)
            m.tube("Bark", (-300 + s, y, 28 + row * 49), (300 + s, y, 28 + row * 49), 28, 25, 8, "FreshWood")
    for x in (-200, 200):
        for y in (-190, 190):
            m.box("Timber", (x, y, 75), (16, 16, 170))
    return m


def plank_stack():
    m = Mesh(25)
    for layer in range(7):
        for k in range(5):
            m.box("FreshWood", (m.rng.uniform(-12, 12), (k - 2) * 34, 20 + layer * 17), (400, 30, 9))
        for x in (-150, 0, 150):
            m.box("Timber", (x, 0, 11 + layer * 17), (10, 168, 8))
    return m


def rock(seed, size, seg=8, rings=5):
    m = Mesh(seed)
    m.blob("Stone", (0, 0, size[2] * 0.45), size, seg, rings, 0.20)
    return m


def gable_roof(m, lx, ly, z, rise, over):
    """Двускатная крыша, конёк вдоль X: доски и рыжая хвоя на скатах."""
    ang = math.atan2(rise, ly / 2.0)
    slope = math.hypot(rise, ly / 2.0) + over
    deg = math.degrees(ang)
    for s in (-1, 1):
        # Середина ската: от конька вниз на slope/2.
        cy = s * slope / 2.0 * math.cos(ang)
        cz = z + rise - slope / 2.0 * math.sin(ang)
        for k in range(int((lx + 2 * over) // 60)):
            x = -(lx / 2.0 + over) + 30 + k * 60
            m.box("Timber", (x, cy, cz), (slope, 56, 9), 90 * s, -deg)
            if m.rng.random() < 0.4:
                f = m.rng.uniform(0.25, 0.6)
                q = m.rng.uniform(-0.15, 0.15) * slope
                m.box("Needles", (x, cy + s * q * math.cos(ang), cz + 7 - q * math.sin(ang)),
                      (slope * f, 52, 5), 90 * s, -deg)
    m.box("Timber", (0, 0, z + rise + 8), (lx + 2 * over, 24, 16))


def cabin():
    m = Mesh(26)
    lx, ly, wall = 640.0, 480.0, 250.0
    m.box("Stone", (0, 0, 10), (lx + 50, ly + 50, 90))
    n = 9
    for i in range(n):
        z = 68 + i * wall / n
        for s in (-1, 1):
            m.tube("Timber", (-lx / 2 - 28, s * ly / 2, z), (lx / 2 + 28, s * ly / 2, z), 16, 16, 8, "FreshWood")
            m.tube("Timber", (s * lx / 2, -ly / 2 - 28, z + 13), (s * lx / 2, ly / 2 + 28, z + 13), 16, 16, 8,
                   "FreshWood")
    m.box("Timber", (0, 0, 185), (lx - 16, ly - 16, 260))
    top = 60 + wall + 16
    for s in (-1, 1):  # фронтоны
        x = s * lx / 2
        tri = [(x, -ly / 2 - 10, top - 6), (x, ly / 2 + 10, top - 6), (x, 0, top + 196)]
        m.face("Timber", tri, (0, 0, top))
    gable_roof(m, lx, ly, top, 200, 70)
    for y in (-150, 150):  # окна фасада (+X) и ставни
        m.box("Glow", (lx / 2 + 16, y, 205), (8, 70, 80))
        m.box("FreshWood", (lx / 2 + 19, y, 205), (8, 6, 84))
        m.box("FreshWood", (lx / 2 + 19, y, 205), (8, 74, 6))
        for s in (-1, 1):
            m.box("Timber", (lx / 2 + 20, y + s * 56, 205), (8, 38, 92))
    m.box("FreshWood", (lx / 2 + 18, 0, 150), (12, 96, 190))
    m.box("Stone", (lx / 2 + 75, 0, 22), (110, 150, 44))
    m.box("Glow", (0, ly / 2 + 17, 205), (70, 8, 70))
    m.box("Brick", (-170, 70, top + 170), (74, 74, 260))
    m.box("Stone", (-170, 70, top + 305), (88, 88, 16))
    return m


def open_shed():
    m = Mesh(27)
    lx, ly = 1000.0, 560.0
    for x in (-460, -155, 155, 460):
        for y in (-250, 250):
            m.box("Stone", (x, y, 8), (46, 46, 36))
            m.box("Timber", (x, y, 170), (24, 24, 320))
    for y in (-250, 250):
        m.box("Timber", (0, y, 338), (lx, 22, 22))
    for x in (-460, -155, 155, 460):
        m.box("Timber", (x, 0, 338), (20, ly, 20))
    gable_roof(m, lx, ly, 350, 190, 60)
    return m


def saw_bench():
    m = Mesh(28)
    for x in (-260, 0, 260):
        for y in (-45, 45):
            m.box("Timber", (x, y, 40), (18, 18, 80))
    m.box("FreshWood", (0, -32, 86), (640, 50, 12))
    m.box("FreshWood", (0, 32, 86), (640, 50, 12))
    m.tube("Steel", (0, -3, 96), (0, 3, 96), 62, 62, 20)
    m.tube("Brass", (0, -24, 96), (0, 24, 96), 13, 13, 10)
    m.tube("Bark", (-330, 0, 122), (-70, 0, 122), 30, 28, 8, "FreshWood")
    return m


def barrel():
    m = Mesh(29)
    m.tube("Timber", (0, 0, 0), (0, 0, 46), 30, 37, 12)
    m.tube("Timber", (0, 0, 46), (0, 0, 92), 37, 30, 12)
    for z, r in ((10, 33), (46, 38.5), (82, 33)):
        m.tube("Steel", (0, 0, z - 3), (0, 0, z + 3), r, r, 12)
    return m


def tar_mound():
    """Дегтярная яма: дерновый курган с трубой, жёлобом и жаром в устье."""
    m = Mesh(30)
    m.blob("Soil", (0, 0, 20), (330, 330, 210), 12, 6, 0.08)
    m.tube("Brick", (0, 0, 190), (0, 0, 330), 40, 32, 10)
    m.box("Brick", (300, 0, 60), (110, 150, 130))
    m.box("Glow", (357, 0, 48), (6, 74, 66))
    m.box("Timber", (470, 0, 26), (230, 34, 14), 0, -4)
    return m


def wattle_fence():
    m = Mesh(31)
    for k in range(6):
        m.tube("Bark", (-200 + k * 80, 0, -25), (-200 + k * 80 + m.rng.uniform(-5, 5), 0, m.rng.uniform(118, 138)),
               5.5, 4, 5)
    for row in range(9):
        z = 14 + row * 11.5
        for k in range(5):
            s = 8 if (k + row) % 2 else -8
            x = -200 + k * 80
            m.tube("Wattle", (x - 4, -s, z), (x + 84, s, z + m.rng.uniform(-2, 2)), 4.6, 4.6, 4)
    return m


def lamp_post():
    m = Mesh(32)
    m.box("Stone", (0, 0, 8), (44, 44, 36))
    m.box("Timber", (0, 0, 175), (15, 15, 330))
    m.box("Timber", (36, 0, 325), (90, 11, 11))
    m.box("Timber", (24, 0, 297), (62, 8, 8), 0, 45)
    m.tube("Brass", (70, 0, 314), (70, 0, 322), 17, 5, 8)
    m.tube("Glow", (70, 0, 278), (70, 0, 314), 11, 13, 8)
    m.tube("Brass", (70, 0, 270), (70, 0, 278), 15, 15, 8)
    return m


def cart():
    m = Mesh(33)
    m.box("FreshWood", (0, 0, 78), (270, 130, 10))
    for s in (-1, 1):
        m.box("Timber", (0, s * 66, 104), (270, 8, 44))
        m.box("Timber", (205, s * 38, 70), (190, 9, 9), 0, -8)
        for k in range(8):
            a, b = k * math.pi / 4, (k + 1) * math.pi / 4
            p = [(-20 + 62 * math.cos(t), s * 84, 62 + 62 * math.sin(t)) for t in (a, b)]
            m.tube("Timber", p[0], p[1], 6, 6, 5)
            m.tube("Timber", (-20, s * 84, 62), p[0], 4, 4, 4)
    m.tube("Steel", (-20, -90, 62), (-20, 90, 62), 6, 6, 6)
    for k in range(4):
        m.tube("Bark", (-120, -42 + k * 28, 98), (125, -42 + k * 28, 98), 14, 13, 7, "FreshWood")
    return m


def narrow_gauge():
    m = Mesh(34)
    for k in range(6):
        m.box("Timber", (-166 + k * 66, 0, 3), (22, 120, 8))
    for s in (-1, 1):
        m.box("Steel", (0, s * 36, 11), (400, 6, 9))
    return m


def grass():
    m = Mesh(35)
    for _ in range(11):
        a, r = m.rng.uniform(0, 6.28), m.rng.uniform(0, 24)
        x, y, h = r * math.cos(a), r * math.sin(a), m.rng.uniform(20, 46)
        dx, dy = math.cos(a) * h * 0.4, math.sin(a) * h * 0.4
        px, py = -math.sin(a) * 2.6, math.cos(a) * 2.6
        tri = [(x - px, y - py, -2), (x + px, y + py, -2), (x + dx, y + dy, h)]
        s = m.rng.uniform(0.6, 0.95)
        m.face("Grass", tri, (x + dx * 9, y + dy * 9, -h), s)
        m.face("Grass", tri, (x - dx * 9, y - dy * 9, h * 2), s)
    # Нормали вверх: трава освещается как земля под ней, без чёрных травинок против солнца.
    m.parts["Grass"][1][:] = [(0.0, 0.0, 1.0)] * len(m.parts["Grass"][1])
    return m


def reeds():
    m = Mesh(36)
    for _ in range(14):
        a, r = m.rng.uniform(0, 6.28), m.rng.uniform(0, 60)
        x, y, h = r * math.cos(a), r * math.sin(a), m.rng.uniform(110, 190)
        t = (x + m.rng.uniform(-14, 14), y + m.rng.uniform(-14, 14), h)
        m.tube("Grass", (x, y, -5), t, 2.2, 1.0, 3)
        if m.rng.random() < 0.6:
            m.tube("Bark", t, (t[0], t[1], h + 18), 3.6, 3.2, 5)
    return m


def shrub():
    m = Mesh(37)
    for k in range(5):
        a = k * 1.26
        m.blob("Needles", (38 * math.cos(a), 38 * math.sin(a), 30 + 8 * (k % 2)), (40, 40, 34), 6, 4, 0.28)
    m.blob("Needles", (0, 0, 62), (42, 42, 36), 6, 4, 0.28)
    return m


LAKE = (12150.0, 14450.0)


def lake_radius(a):
    return 1.0 + 0.16 * math.sin(3 * a + 0.6) + 0.07 * math.sin(7 * a)


def lake_sheet():
    """Неровная вода вокруг рантайм-зеркала озера (верх 8 см), на 2 см ниже него."""
    m = Mesh(38)
    ring = []
    for k in range(48):
        a = 2 * math.pi * k / 48
        ring.append((1120 * lake_radius(a) * math.cos(a), 1450 * lake_radius(a) * math.sin(a), 6.0))
    for k in range(48):
        m.face("Water", [(0, 0, 6.0), ring[k], ring[(k + 1) % 48]], (0, 0, -500), 0.8)
    return m


MESHES = {
    # имя: (функция, коллизия): none | box | trunk | complex
    "SM_Ashwood_Larch_A": (lambda: larch(11, 2900, 44, 9, 0.30, (520,)), "trunk"),
    "SM_Ashwood_Larch_B": (lambda: larch(12, 3500, 54, 10, 0.36, (310, 760, 845)), "trunk"),
    "SM_Ashwood_Larch_C": (lambda: larch(13, 1500, 24, 11, 0.14), "trunk"),
    "SM_Ashwood_LarchDead": (dead_larch, "trunk"),
    "SM_Ashwood_Stump": (stump, "box"),
    "SM_Ashwood_FallenLog": (fallen_log, "box"),
    "SM_Ashwood_LogPile": (log_pile, "box"),
    "SM_Ashwood_PlankStack": (plank_stack, "box"),
    "SM_Ashwood_Rock_A": (lambda: rock(14, (130, 100, 85)), "box"),
    "SM_Ashwood_Rock_B": (lambda: rock(15, (70, 85, 48), 7, 4), "box"),
    "SM_Ashwood_Cabin": (cabin, "complex"),
    "SM_Ashwood_OpenShed": (open_shed, "complex"),
    "SM_Ashwood_SawBench": (saw_bench, "box"),
    "SM_Ashwood_TarBarrel": (barrel, "box"),
    "SM_Ashwood_TarMound": (tar_mound, "complex"),
    "SM_Ashwood_WattleFence": (wattle_fence, "box"),
    "SM_Ashwood_LampPost": (lamp_post, "trunk"),
    "SM_Ashwood_Cart": (cart, "box"),
    "SM_Ashwood_NarrowGauge": (narrow_gauge, "none"),
    "SM_Ashwood_Grass": (grass, "none"),
    "SM_Ashwood_Reeds": (reeds, "none"),
    "SM_Ashwood_Shrub": (shrub, "none"),
    "SM_Ashwood_LakeSheet": (lake_sheet, "none"),
}

NO_NANITE = ("SM_Ashwood_Grass", "SM_Ashwood_LakeSheet")

# Слот меша: (материал, цвет, шероховатость, металл, свечение). Цвета из FHoePaletteHelper.
SURFACES = {
    "Bark": ("MI_Dress_Bark", (0.085, 0.052, 0.036), 0.92, 0, 0),
    "Needles": ("MI_Dress_LarchNeedles", (0.460, 0.115, 0.024), 0.85, 0, 0),
    "Timber": ("MI_Dress_TarredTimber", (0.074, 0.046, 0.030), 0.80, 0, 0),
    "FreshWood": ("MI_Dress_FreshWood", (0.270, 0.150, 0.070), 0.85, 0, 0),
    "Wattle": ("MI_Dress_Wattle", (0.145, 0.098, 0.058), 0.90, 0, 0),
    "Stone": ("MI_Dress_Fieldstone", (0.145, 0.134, 0.116), 0.92, 0, 0),
    "Brick": ("MI_Dress_KilnBrick", (0.165, 0.058, 0.042), 0.86, 0, 0),
    "Brass": ("MI_Dress_WornBrass", (0.480, 0.285, 0.075), 0.35, 1, 0),
    "Steel": ("MI_Dress_RailSteel", (0.110, 0.115, 0.125), 0.40, 1, 0),
    "Soil": ("MI_Dress_Soil", (0.060, 0.044, 0.030), 0.95, 0, 0),
    "Grass": ("MI_Dress_DryGrass", (0.130, 0.075, 0.026), 0.90, 0, 0),
    "Water": ("MI_Dress_LakeWater", (0.014, 0.032, 0.045), 0.08, 0, 0),
    "Glow": ("MI_Dress_WarmGlow", (1.0, 0.46, 0.11), 0.60, 0, 5.0),
}

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def log(msg):
    unreal.log("%s %s" % (LOG, msg))


# ---------------------------------------------------------------------------
# Материалы
# ---------------------------------------------------------------------------
def _new_material(name):
    path = "%s/%s" % (MAT_DIR, name)
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else None
    if mat is None:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    return mat


def _expr(mat, cls, x, y, **props):
    e = mel.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def _link(src, dst, pin):
    node, out = src if isinstance(src, tuple) else (src, "")
    if not mel.connect_material_expressions(node, out, dst, pin):
        raise RuntimeError("не соединён вход %s у %s" % (pin, dst.get_name()))


def _op(mat, cls, x, y, a, b, alpha=None, **props):
    e = _expr(mat, cls, x, y, **props)
    for src, pin in ((a, "A"), (b, "B"), (alpha, "Alpha")):
        if src is not None:
            _link(src, e, pin)
    return e


def _saturate(mat, x, y, src):
    e = _expr(mat, unreal.MaterialExpressionSaturate, x, y)
    _link(src, e, "")
    return e


def _sampler(tex):
    """Тип сэмплера должен совпадать со сжатием и sRGB текстуры."""
    t, c = unreal.MaterialSamplerType, unreal.TextureCompressionSettings
    cs, srgb = tex.get_editor_property("compression_settings"), tex.get_editor_property("srgb")
    if cs == c.TC_MASKS:
        return t.SAMPLERTYPE_MASKS
    if cs in (c.TC_GRAYSCALE, c.TC_ALPHA):
        return t.SAMPLERTYPE_GRAYSCALE if srgb else t.SAMPLERTYPE_LINEAR_GRAYSCALE
    return t.SAMPLERTYPE_COLOR if srgb else t.SAMPLERTYPE_LINEAR_COLOR


def build_materials():
    U = unreal
    P = U.MaterialProperty
    mat = _new_material("M_Ashwood_Surface")
    color = _expr(mat, U.MaterialExpressionVectorParameter, -900, 0, parameter_name="Color",
                  default_value=U.LinearColor(0.1, 0.1, 0.1, 1))
    vc = _expr(mat, U.MaterialExpressionVertexColor, -900, 200)
    rnd = _expr(mat, U.MaterialExpressionPerInstanceRandom, -900, 350)
    vary = _op(mat, U.MaterialExpressionLinearInterpolate, -700, 320, None, None, rnd, const_a=0.95, const_b=1.45)
    tint = _op(mat, U.MaterialExpressionMultiply, -500, 200, (vc, "R"), vary)
    base = _op(mat, U.MaterialExpressionMultiply, -300, 50, color, tint)
    mel.connect_material_property(base, "", P.MP_BASE_COLOR)
    rough = _expr(mat, U.MaterialExpressionScalarParameter, -500, 450, parameter_name="Roughness", default_value=0.85)
    metal = _expr(mat, U.MaterialExpressionScalarParameter, -500, 550, parameter_name="Metallic", default_value=0.0)
    glow = _expr(mat, U.MaterialExpressionScalarParameter, -500, 650, parameter_name="EmissiveStrength",
                 default_value=0.0)
    mel.connect_material_property(rough, "", P.MP_ROUGHNESS)
    mel.connect_material_property(metal, "", P.MP_METALLIC)
    mel.connect_material_property(_op(mat, U.MaterialExpressionMultiply, -300, 620, color, glow), "",
                                  P.MP_EMISSIVE_COLOR)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    mat.set_editor_property("used_with_nanite", True)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, False)

    # Земля: маски рельефа в цвете вершин (R тропа, G хвоя, B камень), шум из мировой позиции.
    g = _new_material("M_Ashwood_Ground")
    g.set_editor_property("used_with_nanite", True)
    tex = eal.load_asset("/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq")
    if tex is None:
        raise RuntimeError("нет текстуры шума движка")
    wp = _expr(g, U.MaterialExpressionWorldPosition, -2000, 600)
    xy = _expr(g, U.MaterialExpressionComponentMask, -1800, 600, r=True, g=True, b=False, a=False)
    _link(wp, xy, "")
    samples = []
    for i, scale in enumerate((1 / 9000.0, 1 / 1700.0, 1 / 420.0)):
        uv = _op(g, U.MaterialExpressionMultiply, -1600, 600 + i * 250, xy, None, const_b=scale)
        s = _expr(g, U.MaterialExpressionTextureSample, -1400, 600 + i * 250, texture=tex, sampler_type=_sampler(tex))
        _link(uv, s, "UVs")
        samples.append((s, "R"))
    n = _op(g, U.MaterialExpressionLinearInterpolate, -1150, 700, samples[0], samples[1], None, const_alpha=0.5)
    vcg = _expr(g, U.MaterialExpressionVertexColor, -1400, 350)

    def col(name, rgb, y):
        return _expr(g, U.MaterialExpressionVectorParameter, -1150, y, parameter_name=name,
                     default_value=U.LinearColor(rgb[0], rgb[1], rgb[2], 1))

    def mask(ch, y):
        """Край маски рвётся шумом; где маска равна 0, шум ничего не рисует."""
        a = _op(g, U.MaterialExpressionAdd, -950, y, (vcg, ch), n)
        a = _op(g, U.MaterialExpressionSubtract, -820, y, a, None, const_b=0.75)
        a = _op(g, U.MaterialExpressionMultiply, -700, y, a, None, const_b=2.5)
        z = _op(g, U.MaterialExpressionMultiply, -700, y + 70, (vcg, ch), None, const_b=4.0)
        return _op(g, U.MaterialExpressionMultiply, -460, y, _saturate(g, -580, y, a), _saturate(g, -580, y + 70, z))

    moss, needles = col("MossColor", (0.052, 0.050, 0.022), -500), col("NeedleColor", (0.235, 0.072, 0.020), -350)
    stone, path = col("StoneColor", (0.115, 0.106, 0.092), -200), col("PathColor", (0.105, 0.072, 0.046), -50)
    c = _op(g, U.MaterialExpressionLinearInterpolate, -300, -400, moss, needles, mask("G", 100))
    c = _op(g, U.MaterialExpressionLinearInterpolate, -180, -250, c, stone, mask("B", 250))
    c = _op(g, U.MaterialExpressionLinearInterpolate, -60, -100, c, path, mask("R", 400))
    fine = _op(g, U.MaterialExpressionLinearInterpolate, -500, 800, samples[1], samples[2], None, const_alpha=0.65)
    shade = _op(g, U.MaterialExpressionLinearInterpolate, -300, 700, None, None, fine, const_a=0.40, const_b=1.50)
    mel.connect_material_property(_op(g, U.MaterialExpressionMultiply, 80, 0, c, shade), "", P.MP_BASE_COLOR)
    mel.connect_material_property(_expr(g, U.MaterialExpressionConstant, 80, 200, r=0.95), "", P.MP_ROUGHNESS)
    mel.connect_material_property(_expr(g, U.MaterialExpressionConstant, 80, 300, r=0.2), "", P.MP_SPECULAR)
    mel.recompile_material(g)
    eal.save_loaded_asset(g, False)

    out = {"Ground": g}
    for slot, (name, rgb, r, met, em) in SURFACES.items():
        asset = "%s/%s" % (MAT_DIR, name)
        mi = eal.load_asset(asset) if eal.does_asset_exist(asset) else None
        if mi is None:
            mi = U.AssetToolsHelpers.get_asset_tools().create_asset(
                name, MAT_DIR, U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, mat)
        mel.set_material_instance_vector_parameter_value(mi, "Color", U.LinearColor(rgb[0], rgb[1], rgb[2], 1))
        for pn, pv in (("Roughness", r), ("Metallic", met), ("EmissiveStrength", em)):
            mel.set_material_instance_scalar_parameter_value(mi, pn, pv)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        out[slot] = mi
    log("материалы готовы")
    return out


# ---------------------------------------------------------------------------
# Статик-меши
# ---------------------------------------------------------------------------
def write_static_mesh(name, dyn, materials, slots, collision):
    path = "%s/%s" % (MESH_DIR, name)
    if not eal.does_asset_exist(path):
        opts = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.set_editor_property("enable_recompute_normals", False)
        opts.set_editor_property("enable_recompute_tangents", True)
        unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn, path, opts)
    sm = eal.load_asset(path)
    if sm is None:
        raise RuntimeError("не создан меш " + path)
    opts = unreal.GeometryScriptCopyMeshToAssetOptions()
    opts.set_editor_property("enable_recompute_normals", False)
    opts.set_editor_property("enable_recompute_tangents", True)
    opts.set_editor_property("replace_materials", True)
    opts.set_editor_property("new_materials", [materials[s] for s in slots])
    opts.set_editor_property("new_material_slot_names", list(slots))
    opts.set_editor_property("emit_transaction", False)
    unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn, sm, opts, unreal.GeometryScriptMeshWriteLOD())

    flag = unreal.CollisionTraceFlag
    sm.get_editor_property("body_setup").set_editor_property(
        "collision_trace_flag",
        flag.CTF_USE_COMPLEX_AS_SIMPLE if collision == "complex" else flag.CTF_USE_DEFAULT)
    # Виртуальные тени дёшевы только для Nanite-геометрии; простым плоскостям он не нужен.
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    nanite = sub.get_nanite_settings(sm)
    nanite.set_editor_property("enabled", name not in NO_NANITE)
    sub.set_nanite_settings(sm, nanite, True)
    return sm


def to_dynamic(mesh):
    dyn = unreal.new_object(unreal.DynamicMesh)
    slots = sorted(mesh.parts)
    for mid, slot in enumerate(slots):
        pos, nrm, shade, tris = mesh.parts[slot]
        buf = unreal.GeometryScriptSimpleMeshBuffers()
        buf.set_editor_property("vertices", [unreal.Vector(*p) for p in pos])
        buf.set_editor_property("normals", [unreal.Vector(*n) for n in nrm])
        buf.set_editor_property("uv0", [unreal.Vector2D((p[0] + p[2]) / 200.0, (p[1] + p[2]) / 200.0) for p in pos])
        buf.set_editor_property("vertex_colors", [unreal.LinearColor(s, s, s, 1) for s in shade])
        buf.set_editor_property("triangles", [unreal.IntVector(*t) for t in tris])
        dyn.append_buffers_to_mesh(buf, mid)
    return dyn, slots


def set_simple_collision(sm, kind, mesh):
    """box: коробка по габаритам; trunk: столб 6 м по стволу, чтобы крона не мешала."""
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sub.remove_collisions(sm)
    if kind in ("none", "complex"):
        return
    if kind == "box":
        sub.add_simple_collisions(sm, unreal.ScriptCollisionShapeType.BOX)
        return
    pts = [p for s in ("Bark", "Timber", "OakBark", "Gill") if s in mesh.parts for p in mesh.parts[s][0] if p[2] < 60]
    r = max(14.0, 0.85 * max(max(abs(p[0]), abs(p[1])) for p in pts))
    tall = min(600.0, max(p[2] for s in mesh.parts for p in mesh.parts[s][0]))
    proxy = unreal.new_object(unreal.DynamicMesh)
    proxy.append_box(unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), r * 1.8, r * 1.8, tall)
    opt = unreal.GeometryScriptCollisionFromMeshOptions()
    opt.set_editor_property("method", unreal.GeometryScriptCollisionGenerationMethod.ALIGNED_BOXES)
    opt.set_editor_property("emit_transaction", False)
    unreal.GeometryScript_Collision.set_static_mesh_collision_from_mesh(proxy, sm, opt)


def build_meshes(materials):
    out = {}
    with unreal.ScopedSlowTask(len(MESHES), "Меши Пепельного бора") as task:
        for name, (fn, collision) in MESHES.items():
            task.enter_progress_frame(1, name)
            mesh = fn()
            dyn, slots = to_dynamic(mesh)
            sm = write_static_mesh(name, dyn, materials, slots, collision)
            set_simple_collision(sm, collision, mesh)
            eal.save_loaded_asset(sm, False)
            out[name] = sm
    log("мешей: %d" % len(out))
    return out


def axis(lo, hi, ring_lo, ring_hi):
    """Шаг 80 см у станции, до 260 см внутри кольца, дальше растёт к краю карты."""
    inner = int((hi - lo) / 80.0)
    vals = [lo + (hi - lo) * i / inner for i in range(inner + 1)]
    for sign, v in ((-1, lo), (1, hi)):
        step = 80.0
        while sign * v < HALF:
            step = min(step * 1.11, 260.0 if ring_lo < v < ring_hi else 2500.0)
            v += sign * step
            if sign * v > HALF - step * 0.5:
                v = sign * HALF
            vals.append(v)
    return sorted(set(vals))


def build_terrain(materials):
    xs, ys = axis(FLAT[0], FLAT[1], *RING_BOX[:2]), axis(FLAT[2], FLAT[3], *RING_BOX[2:])
    hs = [[height(x, y) for y in ys] for x in xs]
    pos, nrm, col, uv, tris = [], [], [], [], []
    ny = len(ys)
    yards = ((SAWMILL[0], SAWMILL[1], 900), (TAR_YARD[0], TAR_YARD[1], 900), (15520, -4020, 800),
             (250, 720, 600), (100, -500, 500))
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            i0, i1, j0, j1 = max(i - 1, 0), min(i + 1, len(xs) - 1), max(j - 1, 0), min(j + 1, ny - 1)
            gx = (hs[i1][j] - hs[i0][j]) / (xs[i1] - xs[i0])
            gy = (hs[i][j1] - hs[i][j0]) / (ys[j1] - ys[j0])
            ln = math.sqrt(gx * gx + gy * gy + 1)
            track = 0.0
            if RING_BOX[0] < x < RING_BOX[1] and RING_BOX[2] < y < RING_BOX[3]:
                track = 1.0 - smooth(110, 330, path_distance(x, y) + 110 * (noise(x / 260, y / 260, 5) - 0.5))
                track = max(track, 0.55 * (1.0 - smooth(260, 520, rail_distance(x, y))))
                for cx, cy, r in yards:
                    track = max(track, 0.8 * (1.0 - smooth(r * 0.5, r, math.hypot(x - cx, y - cy))))
            litter = smooth(0.36, 0.62, fbm(x / 1500, y / 1500, 3, 70)) * (1.0 - 0.6 * gap(x, y))
            rocky = smooth(0.34, 0.62, math.hypot(gx, gy))
            pos.append(unreal.Vector(x, y, hs[i][j]))
            nrm.append(unreal.Vector(-gx / ln, -gy / ln, 1 / ln))
            col.append(unreal.LinearColor(track, litter, rocky, 1))
            uv.append(unreal.Vector2D(x / 400.0, y / 400.0))
            if i and j:
                a, b, c, d = (i - 1) * ny + j - 1, i * ny + j - 1, i * ny + j, (i - 1) * ny + j
                # Порядок обхода левой системы UE: лицевая сторона смотрит вверх.
                tris.append(unreal.IntVector(a, d, c))
                tris.append(unreal.IntVector(a, c, b))
    buf = unreal.GeometryScriptSimpleMeshBuffers()
    for k, v in (("vertices", pos), ("normals", nrm), ("vertex_colors", col), ("uv0", uv), ("triangles", tris)):
        buf.set_editor_property(k, v)
    dyn = unreal.new_object(unreal.DynamicMesh)
    dyn.append_buffers_to_mesh(buf, 0)
    sm = write_static_mesh("SM_Terrain_BorPassazh", dyn, materials, ["Ground"], "complex")
    set_simple_collision(sm, "complex", None)
    eal.save_loaded_asset(sm, False)
    log("рельеф: %d вершин, %d треугольников" % (len(pos), len(tris)))
    return sm


# ---------------------------------------------------------------------------
# Акторы
# ---------------------------------------------------------------------------
actors = None


def spawn(cls, label, folder, loc=(0, 0, 0), yaw=0.0):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(label)
    a.set_folder_path("Dressing/" + folder)
    a.set_editor_property("tags", [TAG])
    return a


def place_mesh(sm, label, folder, loc, yaw=0.0):
    a = spawn(unreal.StaticMeshActor, label, folder, loc, yaw)
    c = a.static_mesh_component
    c.set_static_mesh(sm)
    c.set_mobility(unreal.ComponentMobility.STATIC)
    return a


def place_instances(sm, label, folder, items, collide=True, cull=0, shadow=True, actor=None):
    """items: (x, y, yaw, scale[, pitch]). Один актор с HISM на тип меша; actor: добавить HISM к уже созданному."""
    if not items:
        return actor
    a = actor or spawn(unreal.Actor, label, folder)
    before = a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(a)[0]
    sds.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent, blueprint_context=None))
    added = [c for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent) if c not in before]
    if not added:
        raise RuntimeError("не создан HISM для " + label)
    c = added[0]
    c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    c.set_static_mesh(sm)
    c.set_collision_profile_name("BlockAll" if collide else "NoCollision")
    c.set_editor_property("can_ever_affect_navigation", collide)
    c.set_editor_property("cast_shadow", shadow)
    # Тысячи экземпляров не участвуют в Lumen: вклад в отражённый свет мал, а цена велика.
    for flag in ("affect_dynamic_indirect_lighting", "affect_distance_field_lighting", "visible_in_ray_tracing"):
        c.set_editor_property(flag, False)
    if cull:
        c.set_cull_distances(int(cull * 0.7), int(cull))
    xf = []
    for it in items:
        x, y, yaw, s = it[:4]
        pitch = it[4] if len(it) > 4 else 0.0
        xf.append(unreal.Transform(unreal.Vector(x, y, height(x, y)),
                                   unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), unreal.Vector(s, s, s)))
    c.add_instances(xf, False, True)
    if c.get_instance_count() != len(items):
        raise RuntimeError("%s: экземпляров %d из %d" % (label, c.get_instance_count(), len(items)))
    return a


def clear_previous():
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        actors.destroy_actors(old)
    log("удалено прежних акторов окружения: %d" % len(old))


def by_label(label):
    for a in actors.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    unreal.log_warning("%s нет актора %s" % (LOG, label))
    return None


def add_lantern(label, loc, radius, candelas=14.0):
    a = spawn(unreal.PointLight, label, "Lights", loc)
    c = a.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity_units(unreal.LightUnits.CANDELAS)
    c.set_intensity(candelas)
    c.set_light_color(unreal.LinearColor(1.0, 0.56, 0.20, 1))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(False)


def build_layout(meshes, terrain):
    """terrain=None: только посёлок, дворы, тропы и озеро (землю и лес ставит build_province_ashwood.py)."""
    rng = random.Random(SEED)

    def mesh(n):
        return meshes["SM_Ashwood_" + n]

    def local(cx, cy, yaw, dx, dy):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        return cx + dx * c - dy * s, cy + dx * s + dy * c

    if terrain:
        place_mesh(terrain, "Terrain_BorPassazh", "Terrain", (0, 0, 0))
    floor = by_label("Floor_1km") if terrain else None
    if floor:  # остаётся опорой под рельефом, но не рисуется
        floor.static_mesh_component.set_visibility(False)

    busy = []      # (x, y, r) построек
    lamps, fences, barrels, piles, planks, carts = [], [], [], [], [], []

    def put(x, y, r):
        if not is_free(x, y, r * 0.8, (), 200.0, 0.0):
            unreal.log_warning("%s постройка (%d, %d) задевает занятую зону" % (LOG, x, y))
        busy.append((x, y, r))

    # Посёлок: фасад (+X) смотрит на станцию.
    for i, (x, y, yaw) in enumerate(CABINS):
        place_mesh(mesh("Cabin"), "Cabin_%02d" % (i + 1), "Village", (x, y, height(x, y)), yaw)
        put(x, y, 480)
        for k in range(3):
            fx, fy = local(x, y, yaw, -520, -400 + k * 400)
            fences.append((fx, fy, yaw + 90, 1.0))
        for side in (-1, 1):
            for k in range(2):
                fx, fy = local(x, y, yaw, -320 + k * 400, side * 600)
                fences.append((fx, fy, yaw, 1.0))
        bx, by = local(x, y, yaw, 250, 320)
        barrels.append((bx, by, rng.uniform(0, 360), 1.0))
        px, py = local(x, y, yaw, -60, -420)
        piles.append((px, py, yaw, 0.55))

    # Лесопилка внутри кольца рельсов.
    sx, sy = SAWMILL
    place_mesh(mesh("OpenShed"), "Sawmill_Shed", "Sawmill", (sx, sy, 0), 0)
    place_mesh(mesh("SawBench"), "Sawmill_SawBench", "Sawmill", (sx, sy, 0), 0)
    put(sx, sy, 400)
    piles += [(sx - 1000, sy - 50, 90, 1.0), (sx + 1250, sy - 300, 80, 1.0), (sx + 250, sy + 800, 5, 0.9)]
    planks += [(sx - 250, sy + 560, 0, 1.0), (sx + 650, sy + 330, 88, 1.0), (sx - 600, sy + 520, 92, 0.9)]
    carts.append((sx - 650, sy + 150, 90, 1.0))
    gauge = [(sx - 600 + k * 400, sy - 340, 0, 1.0) for k in range(4)]

    # Смолокурня: рантайм уже ставит 3 печи у (15520, -4020), здесь ямы, навес и бочки.
    tx, ty = TAR_YARD
    for k, (dx, dy, yaw) in enumerate(((400, -800, 170), (400, 800, 200))):
        place_mesh(mesh("TarMound"), "TarYard_Mound_%02d" % (k + 1), "TarYard", (tx + dx, ty + dy, 0), yaw)
        put(tx + dx, ty + dy, 380)
        gx, gy = local(tx + dx, ty + dy, yaw, 430, 0)
        add_lantern("TarYard_Embers_%02d" % (k + 1), (gx, gy, 70), 600)
    place_mesh(mesh("OpenShed"), "TarYard_Shed", "TarYard", (tx + 1200, ty, 0), 90)
    put(tx + 1200, ty, 620)
    for k in range(14):
        barrels.append((tx + 1050 + (k % 4) * 82 + rng.uniform(-8, 8), ty - 200 + (k // 4) * 84 + rng.uniform(-8, 8),
                        rng.uniform(0, 360), 1.0))
    piles += [(tx - 500, ty - 750, 15, 1.0), (tx + 1250, ty - 1000, -10, 1.0)]
    carts.append((tx + 250, ty - 50, 120, 1.0))

    for group, r in ((piles, 330), (planks, 230), (carts, 220)):
        for it in group:
            put(it[0], it[1], r * it[3])
    for it in fences:
        busy.append((it[0], it[1], 210))

    # Фонари вдоль троп; свет даёт каждый второй, без теней.
    for line in PATHS:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            seg = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / seg, (by - ay) / seg
            d = 350.0
            while d < seg - 200:
                x, y = ax + ux * d - uy * 230, ay + uy * d + ux * 230
                d += 1100
                if not is_free(x, y, 20, busy, 300, 120) or any(math.hypot(x - q[0], y - q[1]) < 600 for q in lamps):
                    continue
                yaw = math.degrees(math.atan2(-ux, uy))
                lamps.append((x, y, yaw, 1.0))
                if len(lamps) % 2:
                    lx, ly = local(x, y, yaw, 70, 0)
                    add_lantern("Lantern_%02d" % len(lamps), (lx, ly, height(x, y) + 262), 900)
    for i, (x, y, yaw) in enumerate(CABINS):
        lx, ly = local(x, y, yaw, 620, 0)
        add_lantern("CabinGlow_%02d" % (i + 1), (lx, ly, height(x, y) + 230), 750, 4.0)
    add_lantern("SawmillLantern", (sx, sy, 290), 900)

    # Лес: сетка с дрожанием, плотнее за пределами игровой зоны.
    trees = {"Larch_A": [], "Larch_B": [], "Larch_C": [], "LarchDead": []}
    stumps, logs, rocks_a, rocks_b, shrubs = [], [], [], [], []
    step = 720.0
    for ix in range(-34, 46) if terrain else ():
        for iy in range(-44, 42):
            x, y = (ix + rng.uniform(0.1, 0.9)) * step, (iy + rng.uniform(0.1, 0.9)) * step
            d, g = flat_distance(x, y), gap(x, y)
            clump = fbm(x / 2600, y / 2600, 2, 90)
            chance = 0.30 * smooth(0.40, 0.62, clump) if d <= 0 else 0.45 + 0.5 * smooth(0.25, 0.6, clump)
            chance *= 1.0 - 0.75 * smooth(9000, 22000, d)
            roll, yaw = rng.random(), rng.uniform(0, 360)
            kind, s, lean = rng.random(), rng.uniform(0.82, 1.18), rng.uniform(-2, 2)
            if roll < chance * (1 - 0.93 * g):
                if is_free(x, y, 90, busy):
                    key = ("Larch_A" if kind < 0.45 else "Larch_B" if kind < 0.70 else
                           "Larch_C" if kind < 0.94 else "LarchDead")
                    trees[key].append((x, y, yaw, s, lean))
            elif g > 0.3 and d < 9000 and roll < 0.55:
                if is_free(x, y, 80, busy):
                    stumps.append((x, y, yaw, s))
            elif roll > 0.955 and d < 7000 and is_free(x, y, 430, busy):
                logs.append((x, y, yaw, s * 0.9))
            elif roll > 0.90 and d < 14000 and is_free(x, y, 140, busy):
                (rocks_a if kind < 0.5 else rocks_b).append((x, y, yaw, s * 1.1))
            elif roll > 0.70 and d < 7000 and is_free(x, y, 70, busy):
                shrubs.append((x, y, yaw, s))

    # Берег озера: валуны и камыш по кромке воды, подход от тропы (запад) открыт.
    place_mesh(mesh("LakeSheet"), "ShrineLake_Shore", "Lake", (LAKE[0], LAKE[1], 0), 0)
    reeds_ = []
    for k in range(90):
        a = 2 * math.pi * k / 90
        if abs(a - math.pi) < math.radians(24):
            continue
        r = lake_radius(a) * rng.uniform(0.95, 1.08)
        x, y = LAKE[0] + 1120 * r * math.cos(a), LAKE[1] + 1450 * r * math.sin(a)
        if math.hypot(x - LAKE[0] - 700, y - LAKE[1]) < 650 or rail_distance(x, y) < 350:
            continue
        t, yaw = rng.random(), rng.uniform(0, 360)
        if t < 0.62:
            reeds_.append((x, y, yaw, rng.uniform(0.8, 1.2)))
        elif t < 0.85:
            rocks_b.append((x, y, yaw, rng.uniform(0.7, 1.3)))
        else:
            rocks_a.append((x, y, yaw, rng.uniform(0.6, 0.9)))

    tufts = []
    while len(tufts) < 42000:
        x, y = rng.uniform(-5500, 21500), rng.uniform(-18000, 20500)
        if flat_distance(x, y) > 2500 and rail_distance(x, y) > 2200:
            continue
        if fbm(x / 900, y / 900, 2, 120) < rng.uniform(0.35, 0.65):
            continue
        if math.hypot((x - LAKE[0]) / 1400, (y - LAKE[1]) / 1800) < 1:
            continue
        if any((x - bx) ** 2 + (y - by) ** 2 < (r * 0.75) ** 2 for bx, by, r in busy):
            continue
        if path_distance(x, y) < 190 or rail_distance(x, y) < 330:
            continue
        tufts.append((x, y, rng.uniform(0, 360), rng.uniform(0.7, 1.5)))

    for key, items in trees.items():
        place_instances(mesh(key), "Forest_" + key, "Forest", items)
    for key, items, folder, kw in (
            ("Stump", stumps, "Forest", {}), ("FallenLog", logs, "Forest", {}),
            ("Rock_A", rocks_a, "Forest", {}), ("Rock_B", rocks_b, "Forest", {}),
            ("Shrub", shrubs, "Forest", dict(collide=False, cull=14000)),
            ("Grass", tufts, "Forest", dict(collide=False, cull=7000, shadow=False)),
            ("Reeds", reeds_, "Lake", dict(collide=False, cull=14000)),
            ("WattleFence", fences, "Village", {}), ("TarBarrel", barrels, "Props", {}),
            ("LogPile", piles, "Props", {}), ("PlankStack", planks, "Props", {}), ("Cart", carts, "Props", {}),
            ("NarrowGauge", gauge, "Sawmill", dict(collide=False)), ("LampPost", lamps, "Props", {})):
        place_instances(mesh(key), "%s_%s" % (folder, key), folder, items, **kw)
    if not terrain:
        return busy
    log("деревьев %d, пней %d, камней %d, кустов %d, травы %d, фонарей %d, заборов %d" % (
        sum(len(v) for v in trees.values()), len(stumps), len(rocks_a) + len(rocks_b), len(shrubs), len(tufts),
        len(lamps), len(fences)))


def build_lighting():
    """Закат docs/13 §6. Туман в игре ведёт AHoeAshwoodAtmosphere, поэтому HeightFog здесь не трогаем."""
    sun = by_label("Sun")
    if sun:
        sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=-SUN_ELEVATION, yaw=SUN_AZIMUTH + 180), False)
        c = sun.get_component_by_class(unreal.DirectionalLightComponent)
        log("солнце было: %.2f, %s" % (c.get_editor_property("intensity"), c.get_editor_property("light_color")))
        c.set_intensity(7.5)
        c.set_light_color(unreal.LinearColor(1.0, 0.60, 0.33, 1))
        c.set_editor_property("atmosphere_sun_light", True)
        c.set_editor_property("light_source_angle", 1.2)
    sky = by_label("SkyLight")
    if sky:
        c = sky.get_component_by_class(unreal.SkyLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property("real_time_capture", True)
        c.set_intensity(6.0)
        c.set_light_color(unreal.LinearColor(1.0, 0.86, 0.76, 1))
    ppv = spawn(unreal.PostProcessVolume, "PPV_AshwoodSunset", "Lights")
    ppv.set_editor_property("unbound", True)
    ppv.set_editor_property("priority", -1.0)  # фазы погоды AHoeAshwoodAtmosphere остаются главнее
    s = ppv.get_editor_property("settings")
    for k, v in (("bloom_intensity", 0.55), ("white_temp", 6900.0), ("film_toe", 0.5)):
        s.set_editor_property("override_" + k, True)
        s.set_editor_property(k, v)
    ppv.set_editor_property("settings", s)


def build_navmesh():
    """Сразу после сборки мешей движок может отложить расчёт (AsyncLoadLock), и навмеш сохранится пустым.
    Надёжный расчёт отдельной командой: docs/LEVEL_BORPASSAZH_PROTOTYPE.md §5."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    nav = unreal.NavigationSystemV1.get_navigation_system(world)
    boxes = [FLAT] + [(x - r, x + r, y - r, y + r) for x, y, r in GLADES]
    for k, (x0, x1, y0, y1) in enumerate(boxes):
        v = spawn(unreal.NavMeshBoundsVolume, "NavBounds_BorPassazh_%d" % k, "Nav", ((x0 + x1) / 2, (y0 + y1) / 2, 200))
        _, ext = v.get_actor_bounds(False)
        if ext.x < 1:
            raise RuntimeError("у NavMeshBoundsVolume нет объёма")
        v.set_actor_scale3d(unreal.Vector((x1 - x0) / 2 / ext.x, (y1 - y0) / 2 / ext.y, 600 / ext.z))
        if nav:
            nav.on_navigation_bounds_updated(v)
    unreal.SystemLibrary.execute_console_command(world, "RebuildNavigation")


def build_spawn_points():
    """Точки не помечены TAG: уже стоящие на карте (и сдвинутые руками) повторный запуск не трогает."""
    have = {a.get_actor_label() for a in actors.get_all_level_actors()}
    added = 0

    def point(label, x, y, folder, **props):
        nonlocal added
        if label in have:
            return
        a = actors.spawn_actor_from_class(unreal.HoeEnemySpawnPoint, unreal.Vector(x, y, height(x, y)))
        a.set_actor_label(label)
        a.set_folder_path("SpawnPoints/" + folder)
        for k, v in props.items():
            a.set_editor_property(k, v)
        added += 1
    for label, x, y, cls, alive, respawn, calm, alarm, manifest in ENEMY_POINTS:
        point(label, x, y, "Enemies", enemy_class=getattr(unreal, cls), max_alive=alive, respawn_seconds=float(respawn),
              active_in_calm=calm, active_in_alarm=alarm, active_in_manifest=manifest)
    for label, x, y, place in SITE_POINTS:
        point(label, x, y, "Manifestations", kind=unreal.HoeSpawnPointKind.MANIFESTATION, place_name=place)
    log("новых точек появления: %d" % added)


def build_station_house():
    """Касса у северного торца перрона, дверью к перрону. Меш строит build_kit_meshes.py."""
    path = "/Game/HOE/Art/Kit/Meshes/SM_Kit_StationHouse"
    if eal.does_asset_exist(path):
        place_mesh(eal.load_asset(path), "Station_TicketOffice", "Station", (825, 7745, 70), -90)
    else:
        unreal.log_warning("%s нет %s: запустите build_kit_meshes.py" % (LOG, path))


def build(save=False):
    global actors
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP_PATH:
        raise RuntimeError("откройте %s (сейчас %s)" % (MAP_PATH, world.get_path_name()))
    materials = build_materials()
    meshes = build_meshes(materials)
    terrain = build_terrain(materials)
    clear_previous()
    build_layout(meshes, terrain)
    build_station_house()
    build_lighting()
    build_spawn_points()
    build_navmesh()
    if save:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("готово")


if __name__ == "__main__":
    build()
