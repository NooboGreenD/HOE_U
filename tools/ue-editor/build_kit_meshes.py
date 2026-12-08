#!/usr/bin/env python3
"""Модели станции, поезда, интерактивов и врагов: /Game/HOE/Art/Kit/{Meshes,Materials}.

Запуск в редакторе UE 5.8:  py "E:/HOE_5/HOE_U/tools/ue-editor/build_kit_meshes.py"

C++ (FHoeArtKit) надевает эти меши поверх серых кубов. Коллизию по-прежнему дают кубы,
поэтому размеры пола, стен и перрона здесь обязаны совпадать с конструкторами акторов.
Если ассета нет, актор остаётся серым кубом.

Система координат: пол Z=0, лицевая сторона +X (у вещей в вагонах -Y). Враги: ноль в центре капсулы.
"""
import math
import os
import sys

import unreal  # type: ignore

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dress_borpassazh_level as base  # noqa: E402

KIT = "/Game/HOE/Art/Kit"
Mesh = base.Mesh

# Слоты поверх base.SURFACES: (материал, цвет, шероховатость, металл, свечение).
SURFACES = {
    "Canvas": ("MI_Kit_WaxedCanvas", (0.230, 0.185, 0.120), 0.82, 0, 0),
    "Paper": ("MI_Kit_Paper", (0.480, 0.410, 0.290), 0.90, 0, 0),
    "Patina": ("MI_Kit_BrassPatina", (0.095, 0.205, 0.165), 0.48, 1, 0),
    "BlackMetal": ("MI_Kit_BlackMetal", (0.050, 0.054, 0.066), 0.34, 1, 0),
    "PaintRust": ("MI_Kit_PaintRust", (0.205, 0.062, 0.040), 0.62, 0, 0),
    "PaintTeal": ("MI_Kit_PaintTeal", (0.070, 0.150, 0.130), 0.60, 0, 0),
    "PaintCream": ("MI_Kit_PaintCream", (0.330, 0.270, 0.175), 0.62, 0, 0),
    "PaintGreen": ("MI_Kit_PaintGreen", (0.045, 0.072, 0.048), 0.50, 0, 0),
    "RedCloth": ("MI_Kit_RedCloth", (0.320, 0.045, 0.038), 0.88, 0, 0),
    "Coal": ("MI_Kit_Coal", (0.022, 0.022, 0.025), 0.70, 0, 0),
    "Flesh": ("MI_Kit_VeinFlesh", (0.050, 0.066, 0.082), 0.55, 0, 0),
    "Fur": ("MI_Kit_Fur", (0.085, 0.056, 0.038), 0.95, 0, 0),
    "FurLight": ("MI_Kit_FurLight", (0.215, 0.140, 0.080), 0.95, 0, 0),
    "Vein": ("MI_Kit_VeinGlow", (0.06, 0.95, 0.88), 0.40, 0, 3.0),
    "CabWood": ("MI_Kit_CabWood", (0.150, 0.052, 0.026), 0.55, 0, 0),
    "Leather": ("MI_Kit_Leather", (0.085, 0.034, 0.018), 0.42, 0, 0),
    "Fire": ("MI_Kit_Fire", (1.0, 0.20, 0.03), 0.60, 0, 4.0),
    "RedGlow": ("MI_Kit_RedGlow", (1.0, 0.035, 0.02), 0.40, 0, 2.5),
}

# Кириллица вывески, сетка 5x7.
GLYPHS = {
    "В": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "Е": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "Т": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "Ч": ("10001", "10001", "10001", "01111", "00001", "00001", "00001"),
    "Ю": ("10010", "10101", "10101", "11101", "10101", "10101", "10010"),
    "Б": ("11111", "10000", "10000", "11110", "10001", "10001", "11110"),
    "О": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "Р": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "П": ("11111", "10001", "10001", "10001", "10001", "10001", "10001"),
    "А": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "С": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "Ж": ("10101", "10101", "01110", "00100", "01110", "10101", "10101"),
    "Д": ("00110", "01010", "01010", "01010", "01010", "11111", "10001"),
    "З": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "И": ("10001", "10001", "10011", "10101", "11001", "10001", "10001"),
    "Й": ("00100", "10001", "10011", "10101", "11001", "10001", "10001"),
    "К": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "Л": ("00111", "01001", "01001", "01001", "01001", "01001", "10001"),
    "М": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "Н": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "У": ("10001", "10001", "10001", "01111", "00001", "00001", "01110"),
    "Г": ("11111", "10000", "10000", "10000", "10000", "10000", "10000"),
    "Ь": ("10000", "10000", "10000", "11110", "10001", "10001", "11110"),
    "Я": ("01111", "10001", "10001", "01111", "00101", "01001", "10001"),
    "Щ": ("10101", "10101", "10101", "10101", "10101", "11111", "00001"),
    " ": ("00000",) * 7,
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
}


# ---------------------------------------------------------------------------
# Помощники
# ---------------------------------------------------------------------------
def merge(dst, src, at=(0, 0, 0), yaw=0.0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for mat, (pos, nrm, shade, tris) in src.parts.items():
        part = dst.parts.setdefault(mat, ([], [], [], []))
        off = len(part[0])
        part[0].extend((at[0] + p[0] * c - p[1] * s, at[1] + p[0] * s + p[1] * c, at[2] + p[2]) for p in pos)
        part[1].extend((n[0] * c - n[1] * s, n[0] * s + n[1] * c, n[2]) for n in nrm)
        part[2].extend(shade)
        part[3].extend((a + off, b + off, d + off) for a, b, d in tris)


def sign(m, text, at, size, facing=1, mat="Brass"):
    """Вывеска в плоскости XZ: буквы из брусков, читается со стороны facing по Y."""
    cell = size / 7.0
    width = len(text) * 6 * cell - cell
    for i, ch in enumerate(text):
        for r, row in enumerate(GLYPHS[ch]):
            k = 0
            while k < 5:
                if row[k] == "1":
                    e = k
                    while e < 5 and row[e] == "1":
                        e += 1
                    u = (i * 6 + (k + e) / 2.0) * cell - width / 2
                    m.box(mat, (at[0] + facing * u, at[1], at[2] + (3 - r) * cell), ((e - k) * cell, 5, cell))
                    k = e
                else:
                    k += 1


def lantern(m, x, y, z, drop=26):
    m.box("Steel", (x, y, z + 22 + drop / 2.0), (3, 3, drop))
    m.tube("Brass", (x, y, z + 14), (x, y, z + 24), 16, 4, 8)
    m.tube("Glow", (x, y, z - 14), (x, y, z + 14), 10, 12, 8)
    m.tube("Brass", (x, y, z - 20), (x, y, z - 14), 13, 13, 8)


def ring(m, mat, center, radius, thick, sides=14, axis="z"):
    pts = []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        u, v = radius * math.cos(a), radius * math.sin(a)
        d = {"z": (u, v, 0), "y": (u, 0, v), "x": (0, u, v)}[axis]
        pts.append(tuple(center[i] + d[i] for i in range(3)))
    for k in range(sides):
        m.tube(mat, pts[k], pts[(k + 1) % sides], thick, thick, 5)


def wheel(m, x, y_in, y_out, z, r, spokes=8):
    """Колесо вдоль Y: обод, ступица и спицы с наружной стороны."""
    out = 1 if y_out > y_in else -1
    m.tube("Steel", (x, y_in, z), (x, y_out - out * 5, z), r, r, 20)
    ring(m, "BlackMetal", (x, y_out - out * 4, z), r * 0.9, r * 0.09, 18, "y")
    m.tube("Brass", (x, y_out - out * 6, z), (x, y_out + out * 1, z), r * 0.2, r * 0.17, 10)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        m.tube("BlackMetal", (x, y_out - out * 4, z),
               (x + r * 0.86 * math.cos(a), y_out - out * 4, z + r * 0.86 * math.sin(a)), r * 0.06, r * 0.06, 4)


def arch_roof(m, mat, x0, x1, half, z_edge, rise, thick=7, steps=8, y0=0.0):
    """Гнутая крыша вдоль X."""
    pts = []
    for k in range(steps + 1):
        a = math.pi * k / steps
        pts.append((y0 - half * math.cos(a), z_edge + rise * math.sin(a)))
    for (ya, za), (yb, zb) in zip(pts, pts[1:]):
        c = ((x0 + x1) / 2, (ya + yb) / 2, (za + zb) / 2)
        quad = [(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)]
        m.face(mat, [(p[0], p[1], p[2] + thick) for p in quad], (c[0], y0, z_edge - 400))
        m.face("Timber", quad, (c[0], c[1], c[2] + 400), 0.6)
    for x in (x0, x1):
        m.face(mat, [(x, p[0], p[1] + thick) for p in pts] , ((x0 + x1) / 2, y0, z_edge), 0.7)
        m.face(mat, [(x, p[0], p[1]) for p in pts], (2 * x - (x0 + x1) / 2, y0, z_edge), 0.6)
    for s in (-1, 1):
        m.box("Timber", ((x0 + x1) / 2, y0 + s * half, z_edge + 2), (x1 - x0, 10, 14))


# ---------------------------------------------------------------------------
# Станция (координаты AHoeStationHub: перрон x -8200..600, y -220..270, верх 110, путь y 545)
# ---------------------------------------------------------------------------
PX0, PX1 = -8200, 600


def platform():
    m = Mesh(101)
    n = 44
    for k in range(n):
        x = PX0 + 100 + k * 200
        m.box("Stone", (x, 25, 48), (197, 486, 100))
        m.box("Stone", (x, 254, 102), (198, 34, 17))
        m.box("Stone", (x, -247, 34), (197, 55, 70))
        m.box("FreshWood", (x, -247, 71), (197, 56, 5))
        m.box("Stone", (x, -302, 15), (197, 55, 34))
        m.box("FreshWood", (x, -302, 34.5), (197, 56, 5))
    for k in range(146):
        m.box("Timber" if k % 5 else "FreshWood", (PX0 + 30 + k * 60.3, 8, 104.5), (57.5, 456, 11))
    m.box("PaintCream", ((PX0 + PX1) / 2, 228, 110.4), (PX1 - PX0 - 10, 8, 0.8))
    for x in (-7300, -6400, -5100, -4300, -3000, -2200):
        for s in (-1, 1):
            m.box("BlackMetal", (x + s * 85, -170, 132), (6, 46, 44))
            m.box("BlackMetal", (x + s * 85, -192, 172), (6, 6, 50))
        for k in range(3):
            m.box("FreshWood", (x, -186 + k * 15, 156), (210, 12, 5))
            m.box("FreshWood", (x, -194, 166 + k * 14), (210, 5, 11))
    for x, y, z, sx, sy, sz, mat in ((-7800, -140, 110, 90, 60, 50, "PaintRust"), (-7800, -140, 160, 66, 48, 32, "Timber"),
                                     (-7900, -150, 110, 60, 70, 70, "FreshWood"), (-3500, -150, 110, 80, 60, 60, "FreshWood"),
                                     (-3590, -160, 110, 60, 50, 40, "PaintTeal")):
        m.box(mat, (x, y, z + sz / 2), (sx, sy, sz))
        m.box("Brass", (x, y + sy / 2, z + sz * 0.6), (12, 3, 10))
    return m


def canopy(title="БОР-ПАССАЖ"):
    """Навес над перроном: низ ферм 520, конёк 660. Над путём открыто, вагоны выше навеса."""
    m = Mesh(102)
    posts = [-7900 + k * 900 for k in range(10)]
    for x in posts:
        m.box("SkinPillar", (x, -198, 320), (28, 28, 420))
        m.box("Stone", (x, -198, 126), (46, 42, 32))
        m.box("Brass", (x, -198, 470), (38, 38, 8))
        m.box("SkinPillar", (x, 0, 532), (20, 440, 22))
        m.box("SkinPillar", (x, 0, 590), (14, 14, 110))
        for s in (-1, 1):
            m.tube("SkinPillar", (x, -198, 400), (x + s * 120, -198, 524), 8, 8, 5)
            m.tube("SkinPillar", (x, s * 120, 540), (x, 0, 632), 6, 6, 5)
        m.tube("SkinPillar", (x, -186, 390), (x, -40, 522), 9, 9, 5)
    for y in (-198, 215):
        m.box("SkinPillar", (-3850, y, 530), (8500, 18, 24))
    slope, rise = 250.0, 110.0
    ln, deg = math.hypot(slope, rise), math.degrees(math.atan2(rise, slope))
    for s in (-1, 1):
        for k in range(86):
            x = -8100 + 50 + k * 99
            m.box("SkinRoof", (x, s * slope / 2, 546 + rise / 2 + m.rng.uniform(-1.5, 1.5)), (ln, 96, 9), 90 * s, -deg)
            m.box("PaintCream", (x - 25, s * (slope + 2), 530), (40, 4, 38))
            m.box("PaintCream", (x + 25, s * (slope + 2), 538), (40, 4, 22))
    m.box("SkinRoof", (-3850, 0, 662), (8530, 28, 16))
    for x in (-7400, -5600, -4100, -2600, -1300, 0):
        lantern(m, x, -20, 440, 60)
    for y, f in ((-258, -1), (258, 1)):
        for cx in (-700, -5000):
            m.box("PaintGreen", (cx, y - f * 6, 610), (1010, 8, 124))
            for dx in (-510, 510):
                m.box("Brass", (cx + dx, y - f * 5, 610), (12, 12, 134))
            for dz in (-66, 66):
                m.box("Brass", (cx, y - f * 5, 610 + dz), (1030, 12, 10))
            sign(m, title, (cx, y, 610), min(76, 970 * 7 / (6 * len(title) - 1)), f)
    m.tube("Brass", (-1809, -20, 450), (-1791, -20, 450), 44, 44, 24)
    for s in (-1, 1):
        m.tube("Paper", (-1800 + s * 9, -20, 450), (-1800 + s * 10, -20, 450), 37, 37, 24)
        m.box("Coal", (-1800 + s * 11, -20, 461), (2, 4, 26))
        m.box("Coal", (-1800 + s * 11, -10, 450), (2, 20, 4))
    m.box("Steel", (-1800, -20, 506), (5, 5, 30))
    return m


def station_house():
    """Касса у торца перрона: центр (-3265, -70), 450 x 290."""
    m = Mesh(103)
    lx, ly, wall = 430.0, 270.0, 290.0
    m.box("Stone", (0, 0, -20), (lx + 24, ly + 24, 122))
    m.box("PaintCream", (0, 0, 40 + wall / 2), (lx - 8, ly - 8, wall))
    for k in range(int(lx // 24)):  # вертикальная обшивка снизу
        for s in (-1, 1):
            m.box("PaintGreen", (-lx / 2 + 12 + k * 24, s * ly / 2, 92), (22, 8, 104))
    for k in range(int(ly // 24)):
        for s in (-1, 1):
            m.box("PaintGreen", (s * lx / 2, -ly / 2 + 14 + k * 24, 92), (8, 22, 104))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box("Timber", (sx * lx / 2, sy * ly / 2, 40 + wall / 2), (20, 20, wall))
    for z in (148, 40 + wall - 8):
        for s in (-1, 1):
            m.box("Timber", (0, s * ly / 2, z), (lx, 14, 12))
            m.box("Timber", (s * lx / 2, 0, z), (14, ly, 12))

    def window(x, y, along_x, s):
        n = 4 * s
        size = (80, 6, 90) if along_x else (6, 80, 90)
        m.box("Glow", (x, y, 215), size)
        for d in (-42, 0, 42):
            m.box("FreshWood", (x + d, y + n, 215) if along_x else (x + n, y + d, 215), (7, 7, 98))
        for d in (-47, 0, 47):
            m.box("FreshWood", (x, y + n, 215 + d) if along_x else (x + n, y, 215 + d),
                  (92, 7, 7) if along_x else (7, 92, 7))
    for x in (-120, 120):
        window(x, -ly / 2 - 2, True, -1)
        window(x, ly / 2 + 2, True, 1)
    window(-lx / 2 - 2, 0, False, -1)
    # Дверь и окно кассы на перрон (+X)
    m.box("Timber", (lx / 2 + 2, -70, 138), (10, 92, 196))
    m.box("Brass", (lx / 2 + 9, -38, 135), (6, 6, 12))
    m.box("Glow", (lx / 2 + 2, 60, 180), (8, 84, 74))
    for k in range(5):
        m.box("Brass", (lx / 2 + 7, 60 - 36 + k * 18, 180), (3, 3, 74))
    m.box("FreshWood", (lx / 2 + 16, 60, 140), (34, 110, 7))
    roof = Mesh(104)
    base.gable_roof(roof, lx, ly, 40 + wall, 130, 46)
    merge(m, roof)
    for s in (-1, 1):
        x = s * (lx / 2 - 2)
        m.face("PaintCream", [(x, -ly / 2, 40 + wall), (x, ly / 2, 40 + wall), (x, 0, 40 + wall + 126)], (0, 0, 300))
    m.box("Brick", (-110, 50, 440), (56, 56, 170))
    m.box("Stone", (-110, 50, 528), (68, 68, 12))
    return m


def track_segment():
    """120 см пути: рельсы на +-130, верх головки 16."""
    m = Mesh(105)
    prof = [(-260, -6), (-205, 5), (205, 5), (260, -6)]
    for (ya, za), (yb, zb) in zip(prof, prof[1:]):
        m.face("Stone", [(-63, ya, za), (63, ya, za), (63, yb, zb), (-63, yb, zb)], (0, 0, -300), 0.62)
    for _ in range(26):
        y = m.rng.choice((-1, 1)) * m.rng.uniform(5, 240)
        s = m.rng.uniform(5, 9)
        m.blob("Stone", (m.rng.uniform(-56, 56), y, 5 if abs(y) < 205 else 0), (s, s, s * 0.6), 5, 3, 0.3)
    for x in (-30, 30):
        m.box("Timber", (x, m.rng.uniform(-4, 4), 5), (30, 372, 8), m.rng.uniform(-1, 1))
    for s in (-1, 1):
        m.box("Steel", (0, s * 130, 9.5), (124, 16, 2))
        m.box("Steel", (0, s * 130, 12), (124, 4, 5))
        m.box("Steel", (0, s * 130, 14.6), (124, 10, 3))
        for x in (-30, 30):
            for d in (-11, 11):
                m.box("BlackMetal", (x, s * 130 + d, 10.5), (6, 5, 4))
    return m


# ---------------------------------------------------------------------------
# «Вечный Состав» (координаты AHoeTrainCar: пол 110, второй этаж 430, крыша 720; корпус 1600 x 520)
# ---------------------------------------------------------------------------
CL, CW, D1, D2, RF = 800.0, 260.0, 110.0, 430.0, 720.0
RAILTOP = 16.0

# (низ, верх, крыша) по роли. Этажность совпадает с AHoeTrainCar::GetStoreys.
CAR_LOOK = [
    (2, "Brick", "PaintCream", "PaintGreen", "gable"), (3, "Timber", "PaintCream", "PaintRust", "gable"),
    (2, "PaintTeal", "PaintCream", "Patina", "arch"), (3, "Brick", "PaintCream", "Timber", "gable"),
    (3, "Timber", "PaintRust", "PaintGreen", "gable"), (2, "PaintRust", "Timber", "BlackMetal", "arch"),
    (2, "Brick", "PaintCream", "Timber", "garden"), (3, "PaintTeal", "PaintCream", "PaintRust", "gable"),
    (2, "Timber", "PaintCream", "Patina", "arch"), (3, "Brick", "Timber", "PaintGreen", "gable"),
    (2, "PaintCream", "PaintTeal", "Timber", "garden"), (2, "PaintRust", "PaintCream", "PaintGreen", "gable"),
]


def trestle():
    """Пролёт деревянной эстакады 12 м вдоль X, верх под шпалы на Z=0, опоры уходят на 26 м вниз (docs/13, concept-07)."""
    m = Mesh(125)
    for y in (-130, 0, 130):
        m.box("Timber", (0, y, -32), (1200, 34, 44))
    for k in range(12):
        m.box("Timber", (-550 + k * 100, 0, -5), (34, 460, 10))
    for s in (-1, 1):
        m.box("FreshWood", (0, s * 240, 10), (1200, 60, 6))
        m.box("Timber", (0, s * 262, 96), (1200, 8, 10))
        for k in range(4):
            m.box("Timber", (-450 + k * 300, s * 262, 50), (12, 12, 92))
    m.box("Timber", (0, 0, -72), (46, 640, 36))
    for z0 in range(0, 4):
        top, low = -90 - z0 * 620, -90 - (z0 + 1) * 620
        w0, w1 = 250 + z0 * 70, 250 + (z0 + 1) * 70
        for y in (-1, -0.33, 0.33, 1):
            m.tube("Bark", (0, y * w0, top), (0, y * w1, low), 19, 21, 7)
        m.box("Timber", (0, 0, low), (42, 2 * w1 + 80, 28))
        m.tube("Timber", (24, -w0, top), (24, w1, low), 11, 11, 5)
        m.tube("Timber", (-24, w0, top), (-24, -w1, low), 11, 11, 5)
        m.tube("Timber", (0, -w0, top - 300), (600, -w0, top - 300), 10, 10, 5)
        m.tube("Timber", (0, w0, top - 300), (600, w0, top - 300), 10, 10, 5)
        m.tube("Timber", (0, -w0, top - 300), (-600, -w0, top - 300), 10, 10, 5)
        m.tube("Timber", (0, w0, top - 300), (-600, w0, top - 300), 10, 10, 5)
    return m


def bogie(m, cx):
    for s in (-1, 1):
        m.box("BlackMetal", (cx, s * 150, 58), (270, 12, 20))
        for dx in (-85, 85):
            m.box("Brass", (cx + dx, s * 156, 54), (26, 8, 26))
    m.box("BlackMetal", (cx, 0, 74), (90, 290, 16))


def slab_wall(m, mat, x0, x1, y, z0, z1, holes, t=16.0):
    """Стена вдоль X с проёмами holes: (x0, x1, z0, z1). Толщина t, центр по y."""
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
    for a, b in zip(xs, xs[1:]):
        cut = sorted((h[2], h[3]) for h in holes if h[0] <= a and h[1] >= b)
        z = z0
        for lo, hi in cut + [(z1, z1)]:
            if lo > z:
                m.box(mat, ((a + b) / 2, y, (z + lo) / 2), (b - a, t, lo - z))
            z = max(z, hi)


def window_x(m, x, y, z, w, h, out, shut="PaintGreen", lit=True):
    """Окно в стене вдоль X: светится наружу и внутрь."""
    m.box("Glow" if lit else "Coal", (x, y, z), (w, 4, h))
    for dx in (-w / 2, 0, w / 2):
        m.box("FreshWood", (x + dx, y, z), (6, 20, h + 8))
    for dz in (-h / 2, 0, h / 2):
        m.box("FreshWood", (x, y, z + dz), (w + 10, 20, 6))
    m.box("FreshWood", (x, y + out * 14, z - h / 2 - 4), (w + 26, 18, 6))
    if shut:
        for s in (-1, 1):
            m.box(shut, (x + s * (w / 2 + 20), y + out * 10, z), (30, 5, h + 6))


def half_timber(m, x0, x1, y, z0, z1, out, step=200.0):
    """Фахверк поверх стены."""
    yy = y + out * 10
    for z in (z0 + 8, z1 - 8):
        m.box("Timber", ((x0 + x1) / 2, yy, z), (x1 - x0, 10, 16))
    n = max(1, int(round((x1 - x0) / step)))
    w = (x1 - x0) / n
    for k in range(n + 1):
        m.box("Timber", (min(max(x0 + k * w, x0 + 8), x1 - 8), yy, (z0 + z1) / 2), (14, 10, z1 - z0))
    for k in (0, n - 1):
        a, b = x0 + k * w, x0 + (k + 1) * w
        if k:
            a, b = b, a
        m.tube("Timber", (a, yy, z0 + 10), (a + (b - a) * 0.32, yy, z1 - 10), 5.5, 5.5, 4)


def gable(m, mat, x0, x1, half, z0, rise, over=34.0, wall="PaintCream"):
    """Двускатная крыша вдоль X с фронтонами и чердачными окнами."""
    ln = math.hypot(half + over, rise * (half + over) / half)
    deg = math.degrees(math.atan2(rise, half))
    n = int((x1 - x0 + 80) // 62)
    for s in (-1, 1):
        for k in range(n):
            x = x0 - 40 + (k + 0.5) * (x1 - x0 + 80) / n
            m.box(mat, (x, s * (half + over) / 2, z0 + rise - rise * (half + over) / half / 2 + 8 + m.rng.uniform(-2, 2)),
                  (ln, (x1 - x0 + 80) / n - 2, 10), 90 * s, -deg)
    m.box("Timber", ((x0 + x1) / 2, 0, z0 + rise + 12), (x1 - x0 + 90, 24, 14))
    for x, o in ((x0, -1), (x1, 1)):
        m.face(wall, [(x, -half, z0), (x, half, z0), (x, 0, z0 + rise)], (x - o * 50, 0, z0 + 20))
        m.box("Glow", (x + o * 3, 0, z0 + rise * 0.36), (5, 48, 50))
        for d in (-27, 0, 27):
            m.box("Timber", (x + o * 6, d, z0 + rise * 0.36), (6, 6, 58))
        for d in (-29, 29):
            m.box("Timber", (x + o * 6, 0, z0 + rise * 0.36 + d), (6, 60, 6))


def chimney(m, x, y, z0, z1, brick=True):
    if brick:
        m.box("Brick", (x, y, (z0 + z1) / 2), (56, 56, z1 - z0))
        m.box("Stone", (x, y, z1), (70, 70, 12))
        m.tube("BlackMetal", (x, y, z1), (x, y, z1 + 46), 14, 14, 8)
    else:
        m.tube("BlackMetal", (x, y, z0), (x, y, z1), 15, 15, 10)
        m.tube("BlackMetal", (x, y, z1 + 4), (x, y, z1 + 24), 28, 5, 10)


def balcony(m, x0, x1, out, z, depth=72):
    y0 = out * CW
    for k in range(int((x1 - x0) // 32)):
        m.box("FreshWood", (x0 + 16 + k * 32, y0 + out * depth / 2, z - 5), (30, depth, 9))
    for x in (x0 + 12, (x0 + x1) / 2, x1 - 12):
        m.tube("Timber", (x, y0, z - 80), (x, y0 + out * (depth - 8), z - 8), 6, 6, 5)
    yy = y0 + out * (depth - 4)
    m.box("Timber", ((x0 + x1) / 2, yy, z + 92), (x1 - x0, 9, 8))
    for k in range(int((x1 - x0) // 26) + 1):
        m.box("BlackMetal", (min(x0 + k * 26, x1 - 2), yy, z + 44), (4, 4, 92))
    for x in (x0 + 2, x1 - 2):
        m.box("Timber", (x, y0 + out * depth / 2, z + 92), (8, depth, 8))


def train_car(role):
    storeys, low, high, roof, shape = CAR_LOOK[role]
    service = role < 4
    m = Mesh(110 + role)
    rng = m.rng
    # Рама
    m.box("BlackMetal", (0, 0, 78), (2 * CL - 8, 300, 24))
    for s in (-1, 1):
        m.box("Steel", (0, s * (CW - 8), 84), (2 * CL, 18, 44))
        m.box("Brass", (0, s * (CW + 2), 96), (2 * CL, 5, 8))
        for e in (-1, 1):
            m.tube("Steel", (e * CL, s * 150, 72), (e * (CL + 44), s * 150, 72), 8, 8, 8)
            m.tube("BlackMetal", (e * (CL + 44), s * 150, 72), (e * (CL + 52), s * 150, 72), 24, 24, 14)
    for cx in (-544, 544):
        bogie(m, cx)
    for x in (-200, 200):  # ящики под полом
        m.box("PaintGreen", (x, 0, 50), (150, 340, 40))
    for k in range(40):  # пол
        m.box("FreshWood" if k % 4 == role % 4 else "Timber", (-CL + 20 + k * 40, 0, D1 - 5), (38.5, 2 * CW - 34, 9))

    # Первый этаж
    z1t = D2 - 20
    if service:
        xs = (-640, -430, 280, 470, 660)
    else:
        xs = (-660, -400, -140, 140, 400, 660)
    for s in (-1, 1):
        y = s * (CW - 8)
        holes = [(-130, 130, D1, D1 + 235)] if service else []
        wins = [x for x in xs if not (service and s > 0 and x < -200)]  # за лестницей окон нет
        holes += [(x - 50, x + 50, 205, 315) for x in wins]
        slab_wall(m, low, -CL, CL, y, D1, z1t, holes)
        for x in wins:
            window_x(m, x, y, 260, 100, 110, s, None if low == "Brick" else "PaintGreen")
        if service:  # наличник и козырёк двери
            for x in (-136, 136):
                m.box("Timber", (x, y, D1 + 120), (14, 26, 244))
            m.box("Timber", (0, y, D1 + 243), (290, 28, 16))
            m.box(roof, (0, y + s * 40, D1 + 268), (310, 84, 7))
            m.tube("Brass", (0, y + s * 12, D1 + 250), (0, y + s * 28, D1 + 250), 5, 5, 6)
        for e in (-1, 1):
            m.box("Timber", (e * (CL - 10), s * (CW - 8), (D1 + RF) / 2), (24, 24, RF - D1))
    if service:  # подножки со стороны бора
        for yy, z in ((CW + 25, 70), (CW + 75, 34)):
            m.box("FreshWood", (0, yy, z), (260, 50, 6))
        for x in (-126, 126):
            m.box("BlackMetal", (x, CW + 50, 52), (6, 100, 10), 0, 0)
    # Торцы с проходом
    for e in (-1, 1):
        x = e * (CL - 8)
        for s in (-1, 1):
            m.box(low, (x, s * 175, (D1 + z1t) / 2), (16, 170, z1t - D1))
            m.box("Timber", (x, s * 94, D1 + 120), (24, 12, 240))
        m.box(low, (x, 0, (D1 + 235 + z1t) / 2), (16, 180, z1t - D1 - 235))
        m.box("Timber", (x, 0, D1 + 240), (24, 200, 14))
    if role == 11:
        for k in range(8):
            m.box("BlackMetal", (-CL + 8, -84 + k * 24, D1 + 55), (5, 5, 108))
        m.box("Brass", (-CL + 8, 0, D1 + 110), (12, 180, 8))
        for s in (-1, 1):
            m.tube("RedCloth", (-CL - 8, s * 215, 330), (-CL - 26, s * 215, 330), 14, 14, 10)
            m.tube("Glow", (-CL - 26, s * 215, 330), (-CL - 30, s * 215, 330), 10, 10, 10)
    else:  # переход
        for k in range(5):
            m.box("Steel", (-CL - 15 - k * 31, 0, D1 - 5), (29, 178, 7))
        for s in (-1, 1):
            m.box("Brass", (-CL - 72, s * 94, D1 + 102), (142, 8, 7))
            for k in range(5):
                m.box("BlackMetal", (-CL - 8 - k * 32, s * 94, D1 + 50), (5, 5, 100))

    # Перекрытие второго этажа
    if service:
        m.box("Timber", (0, -65, D2 - 12), (2 * CL - 4, 2 * 195 - 2, 14))
        m.box("Timber", (275, 187, D2 - 12), (1050, 113, 14))
        m.box("Timber", (-750, 187, D2 - 12), (100, 113, 14))
        for k in range(40):
            x = -CL + 20 + k * 40
            hole = -700 < x < -250
            m.box("FreshWood", (x, -65 if hole else -5, D2 - 3), (38, 386 if hole else 486, 6))
        for k in range(8):  # балки потолка
            m.box("Timber", (-700 + k * 200, -65, D2 - 26), (18, 380, 16))
        for k in range(14):  # ступени
            t = (k + 0.5) / 14.0
            m.box("FreshWood", (-250 - 450 * t, 187, D1 + 320 * t - 1), (38, 110, 7))
        for y in (132, 242):
            m.tube("Timber", (-250, y, D1 - 4), (-700, y, D2 - 4), 10, 10, 4)
        m.tube("Brass", (-250, 134, D1 + 92), (-660, 134, D2 + 62), 4, 4, 6)
        for k in range(10):  # перила проёма
            m.box("BlackMetal", (-695 + k * 49, 126, D2 + 45), (5, 5, 92))
        m.box("Timber", (-475, 126, D2 + 93), (458, 10, 8))
        m.box("Timber", (-246, 185, D2 + 93), (10, 120, 8))
        for y in (150, 185, 220):
            m.box("BlackMetal", (-246, y, D2 + 45), (5, 5, 92))
        interior(m, role)
    else:
        m.box("Timber", (0, 0, D2 - 12), (2 * CL - 4, 2 * CW - 4, 18))
        street(m, role)

    # Второй этаж
    xs2 = (-620, -360, -100, 160, 420, 660)
    for s in (-1, 1):
        y = s * (CW - 8)
        slab_wall(m, high, -CL, CL, y, D2, RF, [(x - 42, x + 42, 530, 640) for x in xs2])
        for i, x in enumerate(xs2):
            window_x(m, x, y, 585, 84, 110, s, None, lit=service or (i * 7 + role * 3 + s) % 4 != 0)
        half_timber(m, -CL, CL, s * CW, D2, RF, s)
        m.box("Timber", (0, s * (CW + 4), D2 - 8), (2 * CL + 20, 24, 26))
    for e in (-1, 1):
        m.box(high, (e * (CL - 8), 0, (D2 + RF) / 2), (16, 2 * CW - 34, RF - D2))
        for y in (-120, 0, 120):
            m.box("Timber", (e * (CL + 3), y, (D2 + RF) / 2), (8, 14, RF - D2))
        for z in (D2 + 10, RF - 10):
            m.box("Timber", (e * (CL + 3), 0, z), (8, 2 * CW, 16))
        for y in (-60, 60):
            m.box("Glow", (e * (CL + 2), y, 590), (5, 66, 84))
            m.box("FreshWood", (e * (CL + 5), y, 590), (6, 6, 90))
            m.box("FreshWood", (e * (CL + 5), y, 590), (6, 72, 6))
    m.box("Timber", (0, 0, RF + 2), (2 * CL + 8, 2 * CW + 8, 14))
    side = 1 if role % 2 else -1
    if role % 3 != 2:
        balcony(m, -480, -20 if role % 2 else 240, side, D2)

    # Третий этаж и крыша
    top, half, x0, x1 = RF + 8, CW, -CL, CL
    if storeys == 3:
        half, x0, x1 = CW - 20, -CL + 60, CL - 60
        for s in (-1, 1):
            m.box(high, (0, s * (half - 8), RF + 150), (x1 - x0, 16, 284))
            half_timber(m, x0, x1, s * half, RF + 8, RF + 290, s, 185)
            for i, x in enumerate((-560, -190, 185, 560)):
                window_x(m, x, s * (half - 2), RF + 160, 84, 100, s, "PaintGreen", (i + role + s) % 3 != 0)
        for x in (x0 + 8, x1 - 8):
            m.box(high, (x, 0, RF + 150), (16, 2 * half - 20, 284))
        for e in (-1, 1):
            m.box("Timber", (e * (x1 + 4), 0, RF + 20), (8, 2 * half, 16))
            m.box("Glow", (e * (x1 + 3), 0, RF + 160), (5, 90, 96))
            for y in (-48, 0, 48):
                m.box("Timber", (e * (x1 + 6), y, RF + 160), (7, 7, 106))
        m.box("Timber", (0, 0, RF + 290), (x1 - x0 + 10, 2 * half + 10, 12))
        top = RF + 294
        if role % 2:
            balcony(m, 60, 420, -side, RF + 14, 76)
    if shape == "gable":
        rise = 170 if storeys == 3 else 190
        gable(m, roof, x0, x1, half, top, rise, 34, high)
        for s in (-1, 1):  # слуховое окно
            dx = -260 if s > 0 else 300
            m.box(high, (dx, s * half * 0.62, top + 80), (120, half * 0.5, 100))
            m.box("Glow", (dx, s * (half * 0.87 + 3), top + 84), (62, 5, 54))
            m.box(roof, (dx, s * half * 0.64, top + 136), (150, half * 0.66, 9))
        chimney(m, 420, 60, top + 40, top + rise + 110)
        if storeys == 2:
            chimney(m, -560, -70, top + 40, top + rise + 70, False)
        crown = top + rise
    elif shape == "arch":
        arch_roof(m, roof, x0 - 24, x1 + 24, half + 18, top, 110, 9, 10)
        for x in (-400, 0, 400):
            m.box(roof, (x, 0, top + 122), (150, 110, 30))
            m.box("Glow", (x, 0, top + 122), (130, 114, 16))
            m.box("Brass", (x, 0, top + 140), (166, 126, 7))
        chimney(m, 620, 110, top + 40, top + 230, False)
        crown = top + 130
    else:  # сад на крыше
        for s in (-1, 1):
            m.box("Timber", (0, s * (half - 6), top + 44), (x1 - x0, 12, 80))
        for e in (-1, 1):
            m.box("Timber", (e * (x1 - 6), 0, top + 44), (12, 2 * half, 80))
        for bx in (-520, -170, 180):
            m.box("FreshWood", (bx, 60, top + 26), (290, 260, 44))
            m.box("Soil", (bx, 60, top + 50), (276, 246, 5))
            for _ in range(16):
                m.blob("Grass" if rng.random() < 0.5 else "Needles",
                       (bx + rng.uniform(-120, 120), 60 + rng.uniform(-105, 105), top + 64), (24, 24, rng.uniform(18, 46)), 6, 4, 0.3)
        m.box(low, (560, 0, top + 110), (320, 340, 220))
        m.box("Glow", (398, 60, top + 120), (5, 80, 70))
        m.box("Timber", (398, -70, top + 95), (8, 84, 190))
        m.box(roof, (560, 0, top + 226), (370, 400, 12), 0, 5)
        chimney(m, 640, 90, top + 200, top + 350, False)
        crown = top + 240
    # Бельё и флаг
    if not service:
        a, b = (-700, -120, crown + 40), (-60, -120, crown + 40)
        for p in (a, b):
            m.tube("Timber", (p[0], p[1], top + 20), p, 5, 4, 5)
        m.tube("Canvas", a, b, 1.5, 1.5, 4)
        for k in range(7):
            m.box(("Canvas", "RedCloth", "Paper")[k % 3], (-640 + k * 84, -120, crown + 8), (52, 2, rng.uniform(46, 70)))
    if role % 3 == 1:
        m.tube("Timber", (x1 - 60, 0, crown), (x1 - 60, 0, crown + 230), 5, 3, 6)
        m.face("RedCloth", [(x1 - 60, 0, crown + 225), (x1 - 60, 0, crown + 160), (x1 - 210, 20, crown + 188)], (x1 - 100, -40, crown + 190))
        m.face("RedCloth", [(x1 - 60, 0, crown + 225), (x1 - 60, 0, crown + 160), (x1 - 210, 20, crown + 188)], (x1 - 100, 60, crown + 190))
    # Фонари снаружи
    for s in (-1, 1):
        for x in (-740, 740):
            m.box("BlackMetal", (x, s * (CW + 18), 352), (5, 40, 5))
            lantern(m, x, s * (CW + 34), 318, 8)
    lantern(m, 0, 0, D1 + 245, 24)
    if service:
        lantern(m, 0, 0, D2 + 225, 24)
    if role == 2:  # лазарет
        for s in (-1, 1):
            m.box("PaintCream", (205, s * (CW + 3), 260), (74, 4, 74))
            m.box("RedCloth", (205, s * (CW + 6), 260), (54, 4, 17))
            m.box("RedCloth", (205, s * (CW + 6), 260), (17, 4, 54))
    return m


def interior(m, role):
    """Обстановка рабочих вагонов вдоль стен: проходы и места интерактивов свободны, коллизии нет."""
    # Второй этаж: стол со скамьями у передней стены, стеллаж у стены перрона.
    m.box("FreshWood", (560, 170, D2 + 74), (220, 90, 7))
    for dx in (-90, 90):
        m.box("Timber", (560 + dx, 170, D2 + 36), (10, 70, 70))
    m.box("Timber", (560, 222, D2 + 42), (220, 30, 7))
    for k in range(3):
        m.box("Timber", (300, -228, D2 + 50 + k * 62), (300, 30, 6))
        for j in range(7):
            mat = (("Paper", "Canvas", "Brass"), ("PaintGreen", "Brass", "PaintRust"),
                   ("Patina", "Paper", "Vein"), ("Canvas", "Brass", "RedCloth"))[role][(j + k) % 3]
            h = 18 + (j * 7 + k * 5) % 22
            m.box(mat, (175 + j * 42, -228, D2 + 53 + k * 62 + h / 2.0), (22, 18, h))
    for dx in (-150, 150):
        m.box("Timber", (300 + dx, -228, D2 + 100), (7, 32, 200))
    m.box(("PaintGreen", "RedCloth", "PaintTeal", "Canvas")[role], (150, 0, D2 + 1), (700, 190, 1.2))
    m.box(("PaintGreen", "RedCloth", "PaintTeal", "Canvas")[role], (430, 0, D1 + 1), (480, 170, 1.2))


def street(m, role):
    """Первый этаж жилого вагона: улица 200 см, двери и окна комнат по сторонам."""
    rng = m.rng
    for s in (-1, 1):
        y = s * 100
        m.box("PaintCream", (0, s * 106, (D1 + D2 - 20) / 2), (2 * CL - 34, 12, D2 - 20 - D1))
        m.box("Timber", (0, y, D1 + 40), (2 * CL - 34, 5, 80))
        m.box("Timber", (0, y, D1 + 284), (2 * CL - 34, 8, 14))
        for k in range(5):
            x = -620 + k * 310 + (40 if s > 0 else -30)
            mat = ("PaintRust", "PaintTeal", "PaintGreen", "FreshWood")[(k + role + (s > 0)) % 4]
            m.box(mat, (x, s * 98, D1 + 104), (84, 6, 206))
            for d in (-46, 46):
                m.box("Timber", (x + d, s * 97, D1 + 106), (9, 9, 214))
            m.box("Timber", (x, s * 97, D1 + 215), (102, 9, 10))
            m.box("Brass", (x + 30, s * 93, D1 + 100), (6, 5, 12))
            m.box("Brass", (x, s * 94, D1 + 168), (22, 2, 12))
            wx = x + 150
            if wx < CL - 80:
                m.box("Glow" if rng.random() < 0.7 else "Coal", (wx, s * 98, D1 + 150), (80, 5, 64))
                for d in (-42, 0, 42):
                    m.box("Timber", (wx + d, s * 96, D1 + 150), (6, 8, 72))
                m.box("Timber", (wx, s * 96, D1 + 114), (96, 12, 6))
                m.box("FreshWood", (wx, s * 92, D1 + 122), (70, 14, 12))
                for j in range(4):
                    m.blob("Needles" if j % 2 else "Grass", (wx - 26 + j * 17, s * 92, D1 + 132), (9, 7, 9), 5, 4, 0.3)
    for k in range(6):
        m.box("Timber", (-700 + k * 280, 0, D2 - 28), (16, 200, 14))
    for x in (-480, 480):
        lantern(m, x, 0, D1 + 245, 24)


def artel_sign(m, x, y, z, w, out, along_x=True):
    """Знак артели «Колокол в петле» (docs/18 §1.5, train-15): чёрный овал, латунная петля пути, колокол внутри."""
    def at(u, v, d):
        return (x + u, y + out * d, z + v) if along_x else (x + out * d, y + u, z + v)

    def oval(k, n=28):
        return [(w / 2 * k * math.cos(2 * math.pi * i / n), w * 0.29 * k * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.face("Coal", [at(u, v, 2) for u, v in oval(1.0)], at(0, 0, -50))
    for k, r in ((1.0, 2.6), (0.80, 1.3), (0.66, 1.3)):
        pts = [at(u, v, 3) for u, v in oval(k)]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            m.tube("Brass", a, b, r, r, 5)
    for (a, b), (c, d) in zip(oval(0.84), oval(0.62)):
        m.tube("Brass", at(a, b, 3), at(c, d, 3), 1.0, 1.0, 4)
    h = w * 0.11
    m.tube("Brass", at(0, -h, 4), at(0, h * 0.3, 4), h * 0.85, h * 0.5, 10)
    m.tube("Brass", at(0, h * 0.3, 4), at(0, h * 0.9, 4), h * 0.5, h * 0.16, 10)
    m.tube("Brass", at(0, -h * 1.35, 4), at(0, -h, 4), h * 0.2, h * 0.2, 6)


def gauge_dial(m, x, y, z, r, turn):
    """Манометр на лобовой стенке кабины, смотрит назад (-X)."""
    m.tube("Brass", (x, y, z), (x - 9, y, z), r, r, 16)
    m.tube("Paper", (x - 9, y, z), (x - 10, y, z), r * 0.82, r * 0.82, 16)
    m.tube("RedCloth", (x - 11, y, z), (x - 11, y + r * 0.7 * math.sin(turn), z + r * 0.7 * math.cos(turn)), 0.8, 0.5, 4)
    m.tube("Brass", (x - 4, y, z - r), (x - 2, y * 0.8, z - r - 26), 1.6, 1.6, 5)


CAB_FLOOR = 165


def locomotive():
    """Паровоз по видам train-09...15 (docs/21 §3.6.1): 2-3-2, медный котёл, открытая сзади кабина.
    Корпус x -950..950, пол кабины CAB_FLOOR. Кубы коллизии: AHoeTrainCar::ApplyCarRoleConfig."""
    m = Mesh(120)
    FL = CAB_FLOOR
    # Рама, буферный брус, цилиндры, мостики вдоль котла
    m.box("BlackMetal", (240, 0, 130), (1420, 190, 50))
    m.box("BlackMetal", (-710, 0, 140), (480, 250, 34))
    m.box("CabWood", (930, 0, 135), (60, 440, 66))
    m.box("Brass", (961, 0, 135), (5, 440, 12))
    for s in (-1, 1):
        m.tube("BlackMetal", (520, s * 182, 152), (740, s * 182, 152), 46, 46, 18)
        for x in (516, 744):
            m.tube("Brass", (x - 5, s * 182, 152), (x + 5, s * 182, 152), 50, 50, 18)
        m.box("PaintRust", (630, s * 176, 212), (120, 60, 36))
        m.box("Brass", (630, s * 176, 232), (126, 66, 5))
        m.box("CabWood", (190, s * 160, 238), (1320, 70, 10))
        m.box("Brass", (190, s * 196, 238), (1320, 4, 14))
        for k in range(8):
            x = -440 + k * 180
            m.tube("Brass", (x, s * 190, 242), (x, s * 190, 330), 3, 3, 6)
            m.blob("Brass", (x, s * 190, 332), (6, 6, 6), 6, 4, 0.0)
        m.tube("Brass", (-460, s * 190, 330), (830, s * 190, 330), 4, 4, 8)
        m.tube("Brass", (-460, s * 190, 286), (830, s * 190, 286), 2.5, 2.5, 6)
        m.tube("Brass", (-460, s * 112, 420), (640, s * 112, 420), 6, 6, 8)
        m.tube("Brass", (-250, s * 128, 396), (-250, s * 138, 250), 6, 6, 8)
        m.tube("Brass", (500, s * 126, 300), (640, s * 170, 232), 8, 8, 8)
        m.tube("Brass", (830, s * 110, 300), (930, s * 170, 170), 5, 5, 6)     # раскос к брусу
        m.tube("Steel", (960, s * 160, 120), (1000, s * 160, 120), 11, 11, 8)
        # Ровно два красных фонаря на углах бруса
        m.tube("Brass", (925, s * 196, 168), (925, s * 196, 178), 16, 14, 10)
        m.tube("RedGlow", (925, s * 196, 178), (925, s * 196, 206), 11, 13, 10)
        m.tube("Brass", (925, s * 196, 206), (925, s * 196, 222), 16, 4, 10)
        ring(m, "Brass", (925, s * 196, 226), 6, 1.4, 8, "y")
    # Котёл: клёпаная ржаво-медная обшивка, латунные бандажи, тёмная дымовая коробка
    m.tube("PaintRust", (-560, 0, 350), (-180, 0, 350), 125, 125, 32)
    m.tube("PaintRust", (-180, 0, 350), (-80, 0, 346), 125, 117, 32)
    m.tube("PaintRust", (-80, 0, 346), (600, 0, 346), 117, 117, 32)
    m.tube("BlackMetal", (600, 0, 346), (870, 0, 346), 122, 122, 32)
    m.tube("BlackMetal", (870, 0, 346), (890, 0, 346), 116, 100, 32)
    ring(m, "Brass", (888, 0, 346), 94, 6, 32, "x")
    m.tube("BlackMetal", (890, 0, 346), (902, 0, 346), 84, 70, 24)
    m.tube("Brass", (902, 0, 346), (920, 0, 346), 20, 14, 14)
    for dz in (-34, 34):
        m.box("Steel", (900, 46, 346 + dz), (8, 70, 9))
    for k in range(16):
        a = 2 * math.pi * k / 16
        m.tube("Brass", (884, 106 * math.cos(a), 346 + 106 * math.sin(a)), (893, 106 * math.cos(a), 346 + 106 * math.sin(a)), 4.5, 4, 6)
    for x, r, z in ((-440, 128, 350), (-310, 128, 350), (-185, 128, 350), (-75, 120, 346), (90, 120, 346), (260, 120, 346), (430, 120, 346), (598, 124, 346)):
        m.tube("Brass", (x - 6, 0, z), (x + 6, 0, z), r, r, 32)
        for k in range(14):
            a = math.pi * (k / 13.0 * 1.5 - 0.25)
            m.blob("Brass", (x + 16, (r - 2) * math.cos(a), z + (r - 2) * math.sin(a)), (2.6, 2.6, 2.6), 5, 3, 0.0)
    # Труба с раструбом, три купола, свисток и клапаны у кабины
    m.tube("BlackMetal", (700, 0, 455), (700, 0, 476), 62, 46, 20)
    m.tube("BlackMetal", (700, 0, 476), (700, 0, 640), 40, 46, 20)
    m.tube("Brass", (700, 0, 560), (700, 0, 567), 46, 46, 20)
    m.tube("BlackMetal", (700, 0, 640), (700, 0, 672), 50, 64, 20)
    m.tube("BlackMetal", (700, 0, 672), (700, 0, 690), 64, 56, 20)
    for x, r, h in ((-250, 44, 74), (60, 48, 82), (380, 40, 66)):
        m.tube("Brass", (x, 0, 455), (x, 0, 476), r * 1.35, r * 1.1, 20)
        m.tube("Brass", (x, 0, 476), (x, 0, 476 + h), r, r, 20)
        m.tube("Brass", (x, 0, 476 + h), (x, 0, 484 + h), r * 1.14, r * 1.14, 20)
        m.tube("Brass", (x, 0, 484 + h), (x, 0, 508 + h), r * 0.96, r * 0.3, 20)
        m.blob("Brass", (x, 0, 516 + h), (8, 8, 10), 8, 5, 0.0)
    for y, h in ((-26, 120), (0, 150), (26, 120)):
        m.tube("Brass", (-345, y, 468), (-345, y, 468 + h), 5, 5, 8)
        m.tube("Brass", (-345, y, 468 + h), (-345, y, 496 + h), 10, 10, 10)
    m.tube("Brass", (-470, 60, 470), (380, 40, 470), 4, 4, 6)
    # Прожектор над дымовой коробкой
    m.box("BlackMetal", (842, 0, 476), (70, 60, 24))
    m.box("Brass", (835, 0, 530), (62, 72, 84))
    m.tube("Brass", (866, 0, 530), (892, 0, 530), 32, 40, 20)
    m.tube("Glow", (889, 0, 530), (893, 0, 530), 35, 35, 20)
    m.tube("Brass", (835, 0, 572), (835, 0, 598), 34, 10, 12)
    # Латунный решётчатый отбойник
    for k in range(19):
        y = -207 + k * 23
        m.tube("Brass", (962, y, 140), (1112 - abs(y) * 0.42, y * 0.97, 26), 6.5, 6.5, 6)
    for s in (-1, 1):
        m.tube("BlackMetal", (1114, 0, 24), (1026, s * 204, 24), 9, 9, 6)
        m.tube("Brass", (1040, 0, 84), (996, s * 206, 84), 6, 6, 6)
    m.box("BlackMetal", (1010, 0, 120), (60, 46, 44))

    # Кабина: пол, борта с двумя окнами, ступени, открытый зад
    for k in range(16):
        m.box("CabWood" if k % 3 else "Timber", (-935 + k * 31, 0, FL - 4), (29.5, 380, 8))
    m.box("BlackMetal", (-710, 0, FL - 14), (484, 384, 12))
    for s in (-1, 1):
        y = s * 184
        wins = ((-775, -650), (-620, -495))
        slab_wall(m, "CabWood", -800, -470, y, FL - 26, 446, [(a, b, 285, 400) for a, b in wins], 12)
        for a, b in wins:
            for z in (283, 402):
                m.box("Brass", ((a + b) / 2, y, z), (b - a + 10, 18, 6))
            for x in (a - 2, b + 2):
                m.box("Brass", (x, y, 342), (6, 18, 122))
            m.box("Timber", ((a + b) / 2, y, 342), (4, 8, 116))
        for z in (FL + 4, 268):
            m.box("Brass", (-635, s * 191, z), (310, 3, 4))
        for x in (-788, -482):
            m.box("Brass", (x, s * 191, (FL + 272) / 2), (4, 3, 100))
        artel_sign(m, -635, s * 190, 219, 100, s)
        # Входной проём x -940..-800: стойка, поручни, три ступени
        m.box("CabWood", (-942, y, 306), (16, 14, 282))
        for x in (-932, -808):
            m.tube("Brass", (x, s * 204, 70), (x, s * 204, 340), 3.5, 3.5, 8)
            for z in (72, 338):
                m.tube("Brass", (x, s * 186, z), (x, s * 204, z), 3.5, 3.5, 6)
        for k in range(3):
            m.box("CabWood", (-870, s * (201 + k * 22), 122 - k * 40), (130, 24, 6))
        for x in (-937, -803):
            m.tube("BlackMetal", (x, s * 190, 150), (x, s * 250, 38), 5, 5, 6)
        # Задние перила, между ними проход 180 см на тендер
        for yy in (92, 182):
            m.tube("Brass", (-945, s * yy, FL), (-945, s * yy, FL + 108), 4, 4, 8)
        for z in (FL + 56, FL + 106):
            m.tube("Brass", (-945, s * 92, z), (-945, s * 182, z), 3, 3, 6)
        m.tube("Steel", (-950, s * 150, 80), (-980, s * 150, 80), 9, 9, 8)
        m.tube("BlackMetal", (-980, s * 150, 80), (-988, s * 150, 80), 25, 25, 14)
        # Лобовая стенка: узкое окно сбоку от котла
        m.box("CabWood", (-472, s * 160, (FL + 320) / 2), (12, 60, 320 - FL))
        m.box("CabWood", (-472, s * 160, 433), (12, 60, 26))
        for yy in (134, 184):
            m.box("Brass", (-472, s * yy, 370), (16, 5, 104))
        for z in (320, 420):
            m.box("Brass", (-472, s * 159, z), (16, 52, 5))
    m.box("CabWood", (-472, 0, 305), (12, 264, 282))
    m.box("CabWood", (-472, 0, 470), (12, 300, 52))
    arch_roof(m, "BlackMetal", -1010, -430, 214, 442, 78, 8, 12)
    for x in (-860, -720, -580):
        for k in range(12):     # рёбра потолка
            a, b = math.pi * k / 12, math.pi * (k + 1) / 12
            m.tube("Timber", (x, -206 * math.cos(a), 438 + 76 * math.sin(a)), (x, -206 * math.cos(b), 438 + 76 * math.sin(b)), 5, 5, 4)
    m.tube("Brass", (-720, 0, 522), (-720, 0, 538), 34, 30, 16)
    m.tube("Brass", (-720, 0, 538), (-720, 0, 552), 30, 8, 16)

    # Внутри (ref-23): топка слева внизу, гнездо живой Жилы в центре, манометры, место машиниста справа
    m.box("BlackMetal", (-522, 0, 232), (84, 210, 134))
    m.tube("BlackMetal", (-560, 0, 350), (-570, 0, 350), 125, 118, 32)
    for k in range(18):
        a = 2 * math.pi * k / 18
        m.blob("Brass", (-569, 110 * math.cos(a), 350 + 110 * math.sin(a)), (3, 3.5, 3.5), 5, 3, 0.0)
    m.box("Fire", (-566, -48, 222), (4, 62, 48))
    for k in range(6):
        m.blob("Fire" if k % 2 else "Coal", (-568, -74 + k * 10, 204), (6, 8, 8), 6, 4, 0.3)
    for dz in (-30, 30):
        m.box("Steel", (-568, -48, 222 + dz), (8, 80, 8))
    for dy in (-36, 36):
        m.box("Steel", (-568, -48 + dy, 222), (8, 8, 68))
    m.box("PaintRust", (-600, -88, 222), (62, 5, 56))                          # открытая дверца
    m.tube("Brass", (-622, -92, 222), (-622, -100, 222), 4, 4, 6)
    ring(m, "Brass", (-572, 0, 350), 24, 7, 20, "x")
    m.tube("Brass", (-570, 0, 350), (-580, 0, 350), 22, 18, 16)
    path = [(-580, 0, 350), (-606, 4, 338), (-620, 14, 306), (-618, 34, 284), (-608, 60, 282), (-596, 82, 300), (-590, 92, 326)]
    for i, (a, b) in enumerate(zip(path, path[1:])):
        m.tube("Flesh", a, b, 10 - i * 0.4, 10 - (i + 1) * 0.4, 10)
        for k in (-1, 1):
            m.tube("Vein", (a[0] - 8, a[1] + 5 * k, a[2] + 3 * k), (b[0] - 8, b[1] - 5 * k, b[2] - 3 * k), 1.8, 1.8, 5)
    m.tube("Brass", (-590, 92, 326), (-590, 92, 346), 16, 20, 14)
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.3
        m.tube("Vein" if k % 3 == 0 else "Flesh", (-573, 24 * math.cos(a), 350 + 24 * math.sin(a)), (-572, 70 * math.cos(a + 0.25), 350 + 70 * math.sin(a + 0.25)), 2.4, 0.8, 5)
    for k, (y, z, r) in enumerate(((-74, 428, 15), (-38, 446, 17), (0, 452, 19), (38, 446, 17), (74, 428, 15), (96, 392, 13), (-96, 392, 13))):
        gauge_dial(m, -570, y, z, r, -1.4 + k * 0.45)
    for y in (-70, 70):     # водомерные стёкла и вентили
        m.tube("Brass", (-574, y * 0.7, 378), (-574, y * 0.7, 412), 4, 4, 8)
        m.tube("Vein" if y > 0 else "Paper", (-576, y * 0.7, 384), (-576, y * 0.7, 406), 3.4, 3.4, 8)
        ring(m, "Brass", (-586, y * 1.2, 300), 9, 2, 10, "x")
        m.tube("Brass", (-570, y * 1.2, 300), (-586, y * 1.2, 300), 3, 3, 6)
    # Регулятор и тормозная колонка перед местом машиниста
    m.tube("Brass", (-574, 62, 372), (-590, 62, 372), 8, 8, 10)
    m.tube("Brass", (-588, 62, 372), (-604, 118, 352), 4.5, 4.5, 8)
    m.blob("CabWood", (-605, 122, 350), (7, 12, 7), 8, 5, 0.0)
    m.tube("BlackMetal", (-520, 148, FL), (-520, 148, 270), 9, 7, 10)
    m.tube("Brass", (-520, 148, 270), (-520, 148, 284), 15, 15, 12)
    m.tube("Brass", (-520, 148, 280), (-552, 158, 292), 3.5, 3.5, 6)
    m.blob("CabWood", (-554, 159, 293), (6, 6, 8), 8, 5, 0.0)
    m.tube("Brass", (-560, 100, 470), (-640, 120, 470), 2.5, 2.5, 6)           # тяга свистка
    m.tube("Brass", (-640, 120, 470), (-640, 120, 420), 1.5, 1.5, 5)
    m.box("CabWood", (-640, 120, 414), (4, 18, 8))
    # Кожаное кресло
    m.tube("BlackMetal", (-650, 128, FL), (-650, 128, FL + 40), 8, 8, 10)
    m.tube("BlackMetal", (-650, 128, FL), (-650, 128, FL + 5), 22, 18, 12)
    m.box("Leather", (-650, 128, FL + 46), (50, 50, 12))
    m.box("Leather", (-678, 128, FL + 82), (9, 48, 58), 0, -6)
    for dy in (-22, 22):
        m.tube("Brass", (-674, 128 + dy, FL + 44), (-682, 128 + dy, FL + 112), 2.2, 2.2, 6)
    # Лопата, ведро, уголь, маслёнка, фонарь
    m.tube("CabWood", (-600, -150, FL + 20), (-588, -172, FL + 120), 2.4, 2.4, 6)
    m.box("Steel", (-602, -146, FL + 12), (6, 26, 30), 0, 18)
    m.tube("Steel", (-690, -150, FL), (-690, -150, FL + 34), 14, 19, 14)
    m.tube("Coal", (-690, -150, FL + 26), (-690, -150, FL + 29), 17, 17, 12)
    for _ in range(34):
        x, y = m.rng.uniform(-770, -640), m.rng.uniform(-172, -110)
        m.blob("Coal", (x, y, FL + 3), (m.rng.uniform(4, 10), m.rng.uniform(4, 10), 6), 5, 3, 0.3)
    m.tube("Brass", (-540, -150, FL), (-540, -150, FL + 18), 8, 6, 10)
    lantern(m, -760, 0, 470, 22)
    return m


def wheelset(r, y_out, spokes, crank=0.0):
    """Колёсная пара с нулём на оси: её крутит AHoeTrainCar. crank: радиус пальца дышла."""
    m = Mesh(int(130 + r))
    for s in (-1, 1):
        wheel(m, 0, s * 112, s * y_out, 0, r, spokes)
        if crank:  # палец и противовес; правая сторона сдвинута на четверть оборота
            px, pz = (crank, 0) if s < 0 else (0, crank)
            m.tube("Steel", (px, s * (y_out - 6), pz), (px, s * (y_out + 30), pz), 9, 9, 10)
            m.tube("BlackMetal", (-px * 1.5, s * (y_out - 8), -pz * 1.5), (-px * 1.5, s * (y_out + 3), -pz * 1.5), 26, 26, 12)
    m.tube("Steel", (0, -112, 0), (0, 112, 0), max(7, r * 0.1), max(7, r * 0.1), 8)
    return m


def rod(x0, x1, pins):
    m = Mesh(140)
    m.box("Steel", ((x0 + x1) / 2, 0, 0), (x1 - x0, 9, 17))
    for x in pins:
        m.tube("Steel", (x, -7, 0), (x, 7, 0), 19, 19, 12)
        m.tube("Brass", (x, -9, 0), (x, 9, 0), 10, 10, 10)
    return m


TENDER_FLOOR = 138


def tender():
    """Тендер: бункер угля и бак воды, вдоль правого борта мостик с перилами из кабины в вагон 1 (docs/21 §3.6)."""
    m = Mesh(121)
    FL = TENDER_FLOOR
    for cx in (-230, 230):
        bogie(m, cx)
    m.box("BlackMetal", (0, 0, 100), (800, 400, 40))
    for k in range(26):
        m.box("CabWood" if k % 3 else "Timber", (-385 + k * 30.8, 0, FL - 5), (29.5, 446, 10))
    for s in (-1, 1):
        m.box("Brass", (0, s * 225, FL - 12), (800, 5, 10))
    # Бункер x -290..290, y -225..90
    y0, y1 = -222, 90
    mid, wide = (y0 + y1) / 2, y1 - y0
    m.box("PaintRust", (0, mid, 250), (580, wide, 224))
    for x in (-285, -95, 95, 285):
        m.box("Brass", (x, mid, 250), (9, wide + 6, 226))
    for z in (160, 340):
        for y in (y0 - 2, y1 + 2):
            m.box("Brass", (0, y, z), (584, 4, 7))
            for k in range(15):
                m.blob("Brass", (-266 + k * 38, y, z + 9), (2.6, 2.6, 2.6), 5, 3, 0.0)
    for y in (y0 + 6, y1 - 6):
        m.box("CabWood", (0, y, 378), (580, 12, 36))
        m.box("Brass", (0, y, 398), (584, 16, 5))
    for e in (-1, 1):
        m.box("CabWood", (e * 284, mid, 378), (12, wide, 36))
    m.box("Coal", (0, mid, 366), (560, wide - 20, 16))
    for _ in range(110):
        x, y = m.rng.uniform(-255, 255), m.rng.uniform(-135, 135)
        r = m.rng.uniform(18, 34)
        m.blob("Coal", (x, mid + y, 374 + 62 * (1 - (x / 300) ** 2) * (1 - (y / 170) ** 2)), (r, r, r * 0.8), 6, 4, 0.3)
    # Лоток угля к кабине, водяной кран, знак артели сзади и на левом борту
    m.box("BlackMetal", (294, mid, 190), (10, 110, 70))
    for _ in range(16):
        m.blob("Coal", (306 + m.rng.uniform(-6, 14), mid + m.rng.uniform(-45, 45), FL + 8), (12, 12, 9), 6, 4, 0.3)
    m.tube("Brass", (290, 60, 210), (310, 60, 210), 6, 6, 8)
    ring(m, "Brass", (314, 60, 210), 10, 2, 10, "x")
    artel_sign(m, 0, y0 - 2, 250, 130, -1)
    artel_sign(m, -292, mid, 262, 110, -1, False)
    # Перила мостика и площадок
    def rail(a, b):
        n = max(1, int(math.dist(a, b) / 90))
        for k in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            m.tube("Brass", (x, y, FL), (x, y, FL + 104), 3.2, 3.2, 6)
        for z in (FL + 54, FL + 104):
            m.tube("Brass", a + (z,), b + (z,), 3, 3, 6)
    rail((-396, 219), (396, 219))
    rail((-396, -219), (-296, -219))
    rail((296, -219), (396, -219))
    for e in (-1, 1):
        for s in (-1, 1):
            rail((e * 396, s * 94), (e * 396, s * 219))
            m.tube("Steel", (e * 400, s * 150, 72), (e * 436, s * 150, 72), 8, 8, 8)
            m.tube("BlackMetal", (e * 436, s * 150, 72), (e * 442, s * 150, 72), 24, 24, 14)
    # Переходы: в кабину и в вагон 1, над вторым навес
    m.box("Steel", (446, 0, FL - 4), (92, 176, 6))
    m.box("Steel", (-480, 0, D1 - 5), (164, 176, 8))
    for s in (-1, 1):
        m.tube("Brass", (-398, s * 92, D1 + 100), (-540, s * 92, D1 + 100), 3, 3, 6)
        m.tube("Brass", (-470, s * 92, D1), (-470, s * 92, D1 + 100), 3, 3, 6)
        m.tube("BlackMetal", (-300, s * 150, FL), (-300, s * 150, 372), 5, 5, 8)
        m.tube("BlackMetal", (-392, s * 150, FL), (-392, s * 150, 372), 5, 5, 8)
    arch_roof(m, "BlackMetal", -536, -292, 160, 368, 40, 7, 8)
    lantern(m, -344, 0, 366, 18)
    return m


# ---------------------------------------------------------------------------
# Интерактивы
# ---------------------------------------------------------------------------
def legs(m, mat, x, y, h, t=10):
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box(mat, (sx * x, sy * y, h / 2.0), (t, t, h))


def papers(m, n, put):
    for k in range(n):
        put(k, m.rng.uniform(-3, 3), m.rng.uniform(-4, 4))


def workbench():
    m = Mesh(130)
    legs(m, "Timber", 36, 66, 82, 12)
    for k in range(4):
        m.box("FreshWood", (-33 + k * 22, 0, 86), (21, 156, 8))
    m.box("Timber", (0, 0, 26), (70, 136, 6))
    m.box("Steel", (0, -38, 42), (34, 40, 26))
    m.tube("Timber", (-8, 22, 29), (-8, 22, 60), 17, 17, 10)
    # Наковальня
    m.box("BlackMetal", (6, 44, 95), (26, 22, 10))
    m.box("BlackMetal", (6, 44, 104), (14, 14, 10))
    m.box("Steel", (6, 44, 115), (44, 22, 13))
    m.tube("Steel", (28, 44, 115), (52, 44, 118), 9, 2, 8)
    # Тиски, молот, заготовка
    m.box("Steel", (36, -50, 98), (14, 22, 18))
    m.tube("Brass", (44, -50, 96), (66, -50, 96), 3, 3, 6)
    m.box("FreshWood", (4, -6, 92), (44, 5, 4), 25)
    m.box("Steel", (22, 3, 94), (12, 24, 11), 25)
    m.box("Brass", (-14, -30, 92), (30, 18, 5), -14)
    # Щит с инструментом
    for s in (-1, 1):
        m.box("Timber", (-38, s * 68, 136), (8, 10, 108))
    for k in range(5):
        m.box("Timber", (-38, 0, 112 + k * 18), (4, 130, 17))
    for k, h in enumerate((34, 26, 40, 30, 22)):
        y = -50 + k * 24
        m.box("FreshWood", (-33, y, 176 - h / 2.0), (4, 5, h))
        m.box("Steel", (-32, y, 176 - h), (6, 15 - k, 9))
    m.box("Timber", (-20, -68, 196), (44, 7, 7))
    lantern(m, -2, -68, 160, 14)
    return m


def auction_kiosk():
    m = Mesh(131)
    for k in range(7):
        m.box("PaintGreen", (30, -69 + k * 23, 48), (8, 21, 92))
    for s in (-1, 1):
        m.box("PaintGreen", (-2, s * 76, 48), (64, 8, 92))
        m.box("Timber", (30, s * 76, 118), (9, 9, 236))
        m.box("Timber", (-34, s * 76, 124), (9, 9, 248))
    m.box("FreshWood", (34, 0, 97), (44, 168, 7))
    m.box("Brass", (56, 0, 97), (3, 170, 9))
    for k in range(9):  # навес в полоску
        m.box("RedCloth" if k % 2 else "Canvas", (14, -80 + k * 20, 238), (124, 20, 4), 0, -14)
        m.box("RedCloth" if k % 2 else "Canvas", (74, -80 + k * 20, 214), (3, 20, 18))
    for k in range(6):  # доска лотов
        m.box("Timber", (-36, 0, 112 + k * 20), (5, 148, 19))
    for r in range(3):
        for c in range(5):
            m.box("Paper", (-32, -56 + c * 28 + m.rng.uniform(-3, 3), 128 + r * 34), (2, 20, 26 - 4 * (c % 2)))
            m.box("Brass", (-30, -56 + c * 28, 139 + r * 34), (2, 3, 3))
    # Весы, касса, колокольчик
    m.box("Brass", (34, 44, 108), (24, 30, 18))
    m.box("Brass", (26, 44, 124), (8, 28, 16))
    m.tube("Brass", (34, -40, 100), (34, -40, 138), 2.5, 2.5, 6)
    m.box("Brass", (34, -40, 138), (3, 44, 3))
    for s in (-1, 1):
        m.tube("Brass", (34, -40 + s * 21, 116), (34, -40 + s * 21, 119), 10, 12, 10)
        m.box("Brass", (34, -40 + s * 21, 128), (1.5, 1.5, 20))
    lantern(m, 34, 0, 188, 16)
    return m


def guild_chest():
    m = Mesh(132)
    for k in range(4):
        for s in (-1, 1):
            m.box("Timber", (s * 40, 0, 12 + k * 15), (6, 138, 14))
    for s in (-1, 1):
        m.box("Timber", (0, s * 68, 34), (82, 6, 60))
    m.box("Timber", (0, 0, 8), (80, 136, 8))
    for k in range(6):  # гнутая крышка
        a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
        pa, pb = (43 * math.cos(a0), 65 + 24 * math.sin(a0)), (43 * math.cos(a1), 65 + 24 * math.sin(a1))
        m.face("Timber", [(pa[0], -71, pa[1]), (pa[0], 71, pa[1]), (pb[0], 71, pb[1]), (pb[0], -71, pb[1])], (0, 0, 60))
    for s in (-1, 1):
        m.face("Timber", [(43 * math.cos(math.pi * k / 6), s * 71, 65 + 24 * math.sin(math.pi * k / 6))
                          for k in range(7)], (0, 0, 65))
    for y in (-52, 0, 52):
        for s in (-1, 1):
            m.box("Brass", (s * 44, y, 35), (3, 11, 64))
        for k in range(6):
            a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
            m.tube("Brass", (44 * math.cos(a0), y, 66 + 25 * math.sin(a0)), (44 * math.cos(a1), y, 66 + 25 * math.sin(a1)),
                   3.5, 3.5, 4)
    m.box("Brass", (47, 0, 58), (6, 24, 28))
    m.box("Coal", (51, 0, 56), (2, 5, 10))
    for s in (-1, 1):
        ring(m, "Steel", (0, s * 74, 42), 11, 2, 8, "x")
    return m


def telegraph():
    m = Mesh(133)
    legs(m, "Timber", 28, 42, 80, 8)
    m.box("FreshWood", (0, 0, 83), (70, 100, 7))
    m.box("Timber", (-4, 0, 66), (54, 88, 24))
    for s in (-1, 1):
        m.box("Brass", (24, s * 22, 66), (4, 14, 4))
    # Ключ, катушки, лента
    m.box("Timber", (14, 22, 89), (30, 18, 5))
    m.box("Brass", (14, 22, 95), (26, 4, 3), 0, 6)
    m.tube("Coal", (27, 22, 96), (27, 22, 102), 5, 5, 8)
    m.box("Brass", (-6, -20, 92), (34, 44, 10))
    for y in (-30, -12):
        m.tube("PaintRust", (-10, y, 97), (-10, y, 120), 7, 7, 10)
        m.tube("Brass", (-10, y, 120), (-10, y, 123), 8.5, 8.5, 10)
    m.tube("Paper", (8, -24, 108), (8, -18, 108), 13, 13, 14)
    m.box("Paper", (28, -21, 88), (40, 5, 1), 12)
    # Столб с изоляторами
    m.box("Timber", (-42, 0, 150), (15, 15, 300))
    for z in (238, 272):
        m.box("Timber", (-42, 0, z), (10, 140, 9))
        for y in (-60, -34, 34, 60):
            m.tube("Patina", (-42, y, z + 4), (-42, y, z + 18), 5, 3.5, 8)
    m.tube("Coal", (-34, 4, 240), (-10, -12, 124), 1.4, 1.4, 4)
    lantern(m, -22, 34, 150, 12)
    m.box("Timber", (-30, 34, 190), (28, 5, 5))
    return m


def contract_board():
    """В вагоне у дальнего борта: вдоль X, лицом к -Y."""
    m = Mesh(134)
    for s in (-1, 1):
        m.box("Timber", (s * 62, 34, 92), (10, 10, 184))
    for k in range(6):
        m.box("Timber", (0, 34, 76 + k * 18), (120, 5, 17))
    m.box("Brass", (0, 32, 186), (138, 12, 8))
    for r in range(3):
        for c in range(5):
            m.box("Paper", (-46 + c * 23 + m.rng.uniform(-3, 3), 30, 92 + r * 32), (17, 2, 24 - 5 * ((r + c) % 2)))
            m.box("RedCloth" if (r * c) % 3 == 1 else "Brass", (-46 + c * 23, 28.5, 102 + r * 32), (4, 2, 4))
    m.box("PaintGreen", (0, 4, 28), (124, 50, 56))
    m.box("FreshWood", (0, 2, 60), (132, 58, 6))
    m.box("Paper", (-24, -8, 64), (36, 26, 4), 8)
    m.tube("Brass", (34, -6, 63), (34, -6, 72), 9, 4, 10)
    return m


def tavern_counter():
    m = Mesh(135)
    for k in range(8):
        m.box("Timber", (-70 + k * 20, -30, 46), (18.5, 6, 90))
    for s in (-1, 1):
        m.box("Timber", (s * 80, 0, 46), (6, 62, 90))
    m.box("FreshWood", (0, -6, 95), (178, 72, 8))
    m.tube("Brass", (-84, -42, 20), (84, -42, 20), 3, 3, 8)
    m.tube("FreshWood", (-58, -6, 122), (-58, 32, 122), 22, 22, 12)
    for y in (2, 24):
        m.tube("Steel", (-58, y - 2, 122), (-58, y + 2, 122), 23.2, 23.2, 12)
    m.tube("Brass", (-58, -6, 116), (-58, -18, 114), 2.5, 2.5, 6)
    # Самовар
    m.tube("Brass", (10, 8, 99), (10, 8, 106), 14, 10, 12)
    m.tube("Brass", (10, 8, 106), (10, 8, 142), 13, 19, 12)
    m.tube("Brass", (10, 8, 142), (10, 8, 152), 19, 8, 12)
    m.tube("Brass", (10, 8, 152), (10, 8, 162), 5, 6, 8)
    m.tube("Brass", (10, -8, 116), (10, -22, 114), 2.2, 2.2, 6)
    for k, (x, y) in enumerate(((44, -20), (58, -8), (36, 0), (-20, -24))):
        m.tube("Patina" if k % 2 else "FreshWood", (x, y, 99), (x, y, 112), 5, 6, 8)
    for k in range(6):  # полка с бутылками
        m.tube("PaintGreen" if k % 2 else "PaintRust", (-30 + k * 20, 40, 134), (-30 + k * 20, 40, 154), 5, 5, 8)
        m.tube("PaintGreen" if k % 2 else "PaintRust", (-30 + k * 20, 40, 154), (-30 + k * 20, 40, 164), 2, 2, 6)
    m.box("Timber", (20, 41, 131), (124, 15, 5))
    return m


def infirmary_table():
    m = Mesh(136)
    legs(m, "Steel", 62, 30, 78, 6)
    m.box("Steel", (0, 0, 80), (142, 74, 5))
    m.box("Paper", (0, 0, 88), (134, 66, 12))
    m.box("Canvas", (-50, 0, 98), (30, 52, 12))
    m.box("RedCloth", (30, 0, 95), (40, 68, 3))
    for x in (-16, 30):
        m.box("Timber", (x, -38, 84), (7, 3, 22))
    m.tube("Brass", (64, 34, 80), (64, 34, 190), 2.5, 2.5, 6)
    m.box("Brass", (54, 34, 190), (24, 3, 3))
    m.tube("Patina", (44, 34, 160), (44, 34, 184), 7, 7, 8)
    m.tube("Vein", (44, 34, 158), (44, 34, 162), 5, 5, 8)
    m.box("Timber", (-40, 26, 40), (44, 30, 34))
    m.box("RedCloth", (-40, 10, 40), (16, 2, 5))
    m.box("RedCloth", (-40, 10, 40), (5, 2, 16))
    return m


def control_lever():
    m = Mesh(137)
    m.box("BlackMetal", (0, 0, 42), (52, 66, 84))
    m.box("Brass", (0, 0, 86), (58, 72, 6))
    for s in (-1, 1):
        m.box("Brass", (0, s * 16, 92), (44, 4, 8))
    for y, pitch, mat in ((-16, 22, "PaintRust"), (16, -12, "Timber")):
        dx = 46 * math.sin(math.radians(pitch))
        m.tube("Steel", (0, y, 90), (dx, y, 136), 3, 3, 6)
        m.tube(mat, (dx, y, 134), (dx * 1.25, y, 150), 5, 5, 8)
    m.tube("Brass", (-18, 34, 88), (-18, 34, 156), 4, 4, 8)
    for z, r in ((168, 18), (134, 11)):
        m.tube("Brass", (-18, 38, z), (-18, 28, z), r, r, 16)
        m.tube("Paper", (-18, 28, z), (-18, 27, z), r * 0.82, r * 0.82, 16)
        m.box("RedCloth", (-18 + r * 0.2, 26, z + r * 0.2), (r * 0.9, 1, 2), 0, 40)
    m.tube("Vein", (20, 34, 92), (20, 34, 140), 4, 4, 8)
    m.tube("Brass", (20, 34, 140), (20, 34, 146), 6, 6, 8)
    return m


def train_map():
    """Карта путей на стене первого вагона: лицом к +Y, лист внутри рамы кладёт AHoeTrainMap (252 x 227, центр Z 66)."""
    m = Mesh(143)
    m.box("Timber", (0, 3, 66), (264, 6, 239))
    for s in (-1, 1):
        m.box("Timber", (s * 130, 6, 66), (9, 12, 246))
        m.box("Brass", (s * 125.5, 9, 66), (2, 4, 229))
        m.box("Timber", (0, 6, 66 + s * 118), (269, 12, 9))
        m.box("Brass", (0, 9, 66 + s * 113.5), (253, 4, 2))
        for t in (-1, 1):
            m.box("Brass", (s * 130, 12.5, 66 + t * 118), (15, 2, 15))
    for x in (-70, 70):                     # лампы над листом
        m.tube("Brass", (x, 6, 190), (x, 30, 196), 1.6, 1.6, 6)
        m.tube("BlackMetal", (x, 30, 198), (x, 30, 188), 4, 11, 10)
        m.blob("Glow", (x, 30, 187), (6, 6, 4), 8, 5, 0)
    return m


def station_signal():
    m = Mesh(138)
    m.box("Stone", (0, 0, 8), (50, 50, 16))
    m.tube("BlackMetal", (0, 0, 14), (0, 0, 400), 9, 6, 10)
    m.tube("Brass", (0, 0, 400), (0, 0, 416), 8, 1, 10)
    m.box("RedCloth", (8, 48, 372), (4, 96, 20), 0, 0)
    m.box("Paper", (10.5, 74, 372), (1, 12, 20))
    for y, mat in ((-14, "Glow"), (-34, "Vein")):
        m.tube("BlackMetal", (4, y, 372), (12, y, 372), 10, 10, 10)
        m.tube(mat, (12, y, 372), (13, y, 372), 7.5, 7.5, 10)
    for k in range(17):
        m.box("Steel", (-16, 0, 40 + k * 20), (3, 26, 3))
    for s in (-1, 1):
        m.box("Steel", (-16, s * 13, 205), (3, 3, 350))
    m.box("Timber", (22, 0, 178), (44, 7, 7))  # колокол
    m.tube("Brass", (38, 0, 148), (38, 0, 170), 17, 8, 12)
    m.tube("Brass", (38, 0, 144), (38, 0, 148), 19, 17, 12)
    m.tube("Canvas", (38, 0, 144), (38, 0, 108), 1.5, 1.5, 4)
    return m


def chronicle_board():
    m = Mesh(139)
    m.box("Stone", (0, 0, 6), (60, 110, 14))
    for s in (-1, 1):
        m.box("Timber", (0, s * 46, 84), (12, 12, 150))
    m.box("Timber", (0, 0, 112), (8, 92, 80))
    for s in (-1, 1):
        m.box("Brass", (s * 5, 0, 112), (3, 82, 70))
        for k in range(6):
            m.box("Coal", (s * 7, -4 + 5 * (k % 2), 136 - k * 9), (1, 56 - 9 * (k % 3), 3))
    m.box("Timber", (0, 0, 162), (40, 126, 6), 0, 0)
    m.box("Timber", (0, 0, 168), (24, 132, 6))
    m.tube("Brass", (0, 0, 170), (0, 0, 178), 12, 9, 8)
    m.tube("Vein", (0, 0, 178), (0, 0, 204), 8, 1, 6)
    return m


def survey_beacon():
    m = Mesh(140)
    m.box("Stone", (0, 0, 10), (92, 92, 28))
    m.box("Stone", (0, 0, 32), (64, 64, 20), 8)
    m.tube("Brass", (0, 0, 40), (0, 0, 205), 15, 8, 8)
    for z in (70, 120, 170):
        m.tube("BlackMetal", (0, 0, z), (0, 0, z + 6), 16 - z * 0.03, 16 - z * 0.03, 8)
    ring(m, "Brass", (0, 0, 226), 27, 3.5, 16, "y")
    ring(m, "Vein", (0, 0, 226), 18, 2.5, 14, "x")
    m.blob("Vein", (0, 0, 226), (7, 7, 10), 6, 4, 0.1)
    m.box("Patina", (17, 0, 92), (3, 26, 34))
    return m


def synod_shrine():
    m = Mesh(141)
    for z, r, h in ((0, 92, 16), (16, 76, 14), (30, 60, 14)):
        m.tube("Stone", (0, 0, z - 4), (0, 0, z + h), r, r * 0.97, 12)
    m.tube("BlackMetal", (0, 0, 44), (0, 0, 236), 25, 15, 6)
    for k in range(3):
        a = 2 * math.pi * k / 3
        c, s = math.cos(a), math.sin(a)
        m.tube("BlackMetal", (48 * c, 48 * s, 42), (20 * c, 20 * s, 150), 7, 4, 5)
        m.tube("Brass", (52 * c, 52 * s, 44), (52 * c, 52 * s, 58), 8, 10, 8)
        m.tube("Glow", (52 * c, 52 * s, 58), (52 * c, 52 * s, 70), 5, 1, 6)
        m.box("Vein", (22 * c, 22 * s, 120), (3, 3, 100), math.degrees(a))
    ring(m, "Brass", (0, 0, 232), 50, 4, 20)
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.tube("Brass", (50 * math.cos(a), 50 * math.sin(a), 232), (66 * math.cos(a), 66 * math.sin(a), 238), 3, 0.8, 5)
    m.blob("Glow", (0, 0, 252), (9, 9, 12), 7, 4, 0.1)
    return m


def steam_barrel():
    m = Mesh(142)
    m.tube("PaintRust", (0, 0, 8), (0, 0, 104), 37, 37, 16)
    m.tube("BlackMetal", (0, 0, 0), (0, 0, 8), 34, 37, 16)
    m.tube("BlackMetal", (0, 0, 104), (0, 0, 114), 37, 24, 16)
    for z in (18, 56, 94):
        m.tube("Brass", (0, 0, z - 3), (0, 0, z + 3), 38.8, 38.8, 16)
    m.tube("Brass", (0, 0, 114), (0, 0, 128), 6, 6, 8)
    ring(m, "PaintRust", (0, 0, 130), 13, 2.2, 10)
    m.tube("Brass", (36, 0, 76), (44, 0, 76), 11, 11, 12)
    m.tube("Paper", (44, 0, 76), (45, 0, 76), 8.5, 8.5, 12)
    m.box("RedCloth", (46, 2, 78), (1, 8, 2))
    return m


def steam_vent():
    m = Mesh(143)
    m.box("Stone", (0, 0, 4), (84, 84, 14))
    m.tube("BlackMetal", (0, 0, 8), (0, 0, 44), 24, 24, 14)
    m.tube("Brass", (0, 0, 40), (0, 0, 48), 30, 30, 14)
    for k in range(5):
        m.box("Steel", (0, -18 + k * 9, 49), (44, 3, 3))
    m.tube("Brass", (20, 0, 26), (46, 0, 26), 8, 8, 10)
    ring(m, "PaintRust", (50, 0, 26), 17, 3, 12, "x")
    for k in range(3):
        a = k * math.pi / 3
        m.tube("PaintRust", (50, -16 * math.cos(a), 26 - 16 * math.sin(a)), (50, 16 * math.cos(a), 26 + 16 * math.sin(a)),
               1.8, 1.8, 5)
    m.tube("BlackMetal", (-20, 0, 24), (-60, 0, 24), 12, 12, 10)
    m.tube("BlackMetal", (-60, 0, 30), (-60, 0, -10), 13, 13, 10)
    return m


def resource_node(vein):
    m = Mesh(144 + vein)
    for x, y, s in ((0, 0, 40), (30, 18, 24), (-26, 22, 26), (6, -32, 28)):
        m.blob("Stone", (x, y, s * 0.45), (s, s * 0.9, s * 0.8), 8, 5, 0.2)
    for k in range(9):
        a, r = k * 2.4, 12 + (k % 3) * 11
        x, y = r * math.cos(a), r * math.sin(a)
        if vein:
            h = 34 + 14 * ((k * 5) % 4)
            m.tube("Vein", (x, y, 14), (x * 1.5, y * 1.5, 22 + h), 6, 0.8, 5)
        else:
            m.blob("Brass", (x * 1.15, y * 1.15, 34 - r * 0.5 + 4), (9, 8, 8), 6, 4, 0.25)
    return m


def guild_anvil():
    m = Mesh(150)
    m.box("Stone", (0, 0, 6), (110, 92, 12))
    m.tube("Bark", (0, 0, 10), (0, 0, 52), 34, 30, 12, "FreshWood")
    m.box("BlackMetal", (0, 0, 58), (46, 30, 12))
    m.box("BlackMetal", (0, 0, 70), (26, 20, 14))
    m.box("Steel", (0, 0, 84), (74, 30, 16))
    m.tube("Steel", (36, 0, 84), (66, 0, 88), 12, 2, 8)
    for s in (-1, 1):
        m.tube("Brass", (-8, s * 38, 10), (-8, s * 38, 136), 5, 5, 8)
    m.box("Brass", (-8, 0, 140), (30, 92, 12))
    m.tube("Brass", (-8, 0, 108), (-8, 0, 162), 10, 10, 10)
    m.tube("Steel", (-8, 0, 98), (-8, 0, 110), 15, 15, 10)
    ring(m, "PaintRust", (-8, 0, 164), 20, 3, 14)
    return m


def supply_caravan():
    m = Mesh(146)
    m.box("Timber", (0, 0, 62), (290, 130, 12))
    for s in (-1, 1):
        for x in (-95, 95):
            wheel(m, x, s * 66, s * 84, 46, 46, 8)
        for k in range(5):
            m.box("PaintGreen", (-62, s * 64, 78 + k * 13), (156, 6, 12))
        m.box("Brass", (-62, s * 66, 142), (160, 8, 5))
        for x in (-138, -62, 14):
            m.box("Timber", (x, s * 66, 112), (9, 9, 94))
    for s in (-1, 1):
        for k in range(5):
            m.box("PaintGreen", (-62 + s * 76, 0, 78 + k * 13), (6, 128, 12))
    arch_roof(m, "Canvas", -150, 26, 74, 146, 52, 4)
    # Паровой котёл спереди
    m.tube("BlackMetal", (88, 0, 68), (88, 0, 150), 38, 38, 14)
    m.tube("Brass", (88, 0, 150), (88, 0, 166), 38, 14, 14)
    m.tube("BlackMetal", (88, 0, 164), (88, 0, 222), 9, 12, 10)
    for z in (80, 140):
        m.tube("Brass", (88, 0, z - 3), (88, 0, z + 3), 39.5, 39.5, 14)
    m.box("Glow", (126, 0, 90), (4, 26, 18))
    m.tube("Brass", (126, 0, 122), (132, 0, 122), 9, 9, 12)
    lantern(m, 152, 0, 158, 8)
    m.box("Timber", (134, 0, 190), (40, 6, 6))
    for s in (-1, 1):
        m.tube("Steel", (88, s * 40, 110), (95, s * 72, 60), 4, 4, 6)
    return m


def bellbird_post():
    m = Mesh(147)
    m.tube("Bark", (0, 0, -10), (0, 0, 184), 9, 7, 7)
    m.tube("Timber", (0, -60, 182), (0, 60, 186), 4.5, 4, 6)
    for s in (-1, 1):
        m.tube("Timber", (0, 0, 150), (0, s * 34, 183), 3, 3, 5)
        m.tube("Brass", (0, s * 46, 160), (0, s * 46, 170), 8, 3, 8)
        m.box("Canvas", (0, s * 46, 176), (1.5, 1.5, 12))
    return m


def loot_satchel():
    m = Mesh(148)
    m.blob("Canvas", (0, 0, 20), (34, 26, 22), 9, 6, 0.1)
    m.tube("Canvas", (0, 0, 38), (0, 0, 52), 9, 14, 8)
    m.tube("Brass", (0, 0, 39), (0, 0, 43), 10.5, 10.5, 8)
    m.box("Timber", (30, 0, 18), (6, 18, 14))
    return m


def berth():
    """Полка купе, перекрашивается целиком: центр и габарит куба 175 x 82 x 42."""
    m = Mesh(149)
    legs(m, "Timber", 80, 34, 12, 10)
    for part in (dict(center=(0, 0, 16), size=(174, 80, 8)), dict(center=(4, 0, 27), size=(160, 72, 14)),
                 dict(center=(-62, 0, 38), size=(30, 56, 12)), dict(center=(-84, 0, 34), size=(7, 80, 52)),
                 dict(center=(84, 0, 24), size=(7, 80, 32))):
        m.box("Timber", part["center"], part["size"])
    return m


# ---------------------------------------------------------------------------
# Враги и фауна (ноль в центре капсулы, ступни на -88)
# ---------------------------------------------------------------------------
FEET = -88.0


def limb(m, mat, pts, r):
    for (a, b, ra, rb) in zip(pts, pts[1:], r, r[1:]):
        m.tube(mat, a, b, ra, rb, 7)


def humanoid(m, skin, cloth, lean=8.0, bulk=1.0, arms=((30, -36, -18), (30, 36, -18))):
    b = bulk
    for s in (-1, 1):
        limb(m, cloth, [(-4, s * 13 * b, -6), (8, s * 15 * b, -46), (-2, s * 16 * b, FEET + 8)], [13 * b, 10 * b, 7 * b])
        m.box("Timber", (7, s * 16 * b, FEET + 5), (30, 13 * b, 10))
    m.tube(cloth, (-4, 0, -14), (lean * 0.5, 0, 18), 19 * b, 21 * b, 9)
    m.tube(cloth, (lean * 0.5, 0, 18), (lean, 0, 50), 21 * b, 25 * b, 9)
    m.tube(cloth, (lean, 0, 50), (lean + 3, 0, 60), 25 * b, 10 * b, 9)
    m.blob(skin, (lean + 9, 0, 74), (13, 12, 15), 8, 6, 0.06)
    for s, hand in zip((-1, 1), arms):
        sh = (lean, s * 27 * b, 48)
        el = ((sh[0] + hand[0]) / 2 - 8, s * 36 * b, (sh[2] + hand[2]) / 2 - 6)
        limb(m, cloth, [sh, el], [10 * b, 8 * b])
        limb(m, skin, [el, hand], [7.5 * b, 5.5 * b])
        m.blob(skin, hand, (7, 6, 7), 6, 4, 0.1)


def dummy():
    m = Mesh(160)
    m.box("Timber", (0, 0, FEET + 5), (64, 12, 10))
    m.box("Timber", (0, 0, FEET + 5), (12, 64, 10))
    m.box("Timber", (0, 0, -20), (11, 11, 130))
    m.tube("Canvas", (0, 0, -18), (0, 0, 46), 22, 27, 10)
    m.box("Timber", (0, 0, 36), (9, 124, 9))
    m.blob("Canvas", (0, 0, 68), (17, 16, 19), 9, 6, 0.05)
    for z in (-6, 16, 36):
        m.tube("Wattle", (0, 0, z - 2), (0, 0, z + 2), 26, 26, 10)
    ring(m, "RedCloth", (27, 0, 16), 12, 1.8, 14, "x")
    return m


def walker():
    m = Mesh(161)
    humanoid(m, "Flesh", "Flesh", 18, 1.0, ((46, -34, -34), (44, 36, -30)))
    for s in (-1, 1):
        hand = (46, -34, -34) if s < 0 else (44, 36, -30)
        for k in range(3):
            m.tube("BlackMetal", hand, (hand[0] + 17, hand[1] + (k - 1) * 8, hand[2] - 18), 2.6, 0.5, 4)
        m.blob("Vein", (38, s * 5, 77), (2.5, 2.5, 2), 5, 4, 0.05)
    for k in range(5):  # хребет
        m.tube("Vein" if k % 2 else "BlackMetal", (-8 + k * 5, 0, 8 + k * 13), (-30 + k * 6, 0, 22 + k * 14), 5, 0.6, 5)
    m.tube("Vein", (32, -8, 20), (40, 6, 44), 2, 2, 5)
    m.tube("Canvas", (-2, 0, -32), (-2, 0, -8), 25, 20, 9)
    return m


def pressurer():
    m = Mesh(162)
    humanoid(m, "Flesh", "RedCloth", 12, 0.95, ((44, -40, 4), (42, 42, -4)))
    m.tube("RedCloth", (-4, 0, -52), (0, 0, -6), 30, 20, 9)
    m.tube("RedCloth", (14, 0, 60), (12, 0, 92), 19, 6, 9)
    m.box("Vein", (33, 0, 75), (2, 14, 3))
    m.box("Brass", (9, 0, -8), (34, 44, 6))
    for s, hand in ((-1, (44, -40, 4)), (1, (42, 42, -4))):
        m.tube("Timber", (hand[0] - 8, hand[1], hand[2] - 8), (hand[0] + 6, hand[1], hand[2] + 6), 3, 3, 6)
        m.box("Steel", (hand[0] + 28, hand[1] + s * 2, hand[2] + 26), (56, 2.5, 9), 0, 42)
    return m


def shieldbearer():
    m = Mesh(163)
    humanoid(m, "Flesh", "Canvas", 6, 1.15, ((40, -26, 14), (36, 46, 2)))
    m.tube("Patina", (4, 0, 8), (8, 0, 54), 28, 33, 10)
    for s in (-1, 1):
        m.blob("Patina", (6, s * 36, 54), (17, 16, 13), 8, 5, 0.05)
    m.tube("Patina", (15, 0, 66), (15, 0, 90), 17, 13, 10)
    m.tube("Patina", (15, 0, 90), (15, 0, 98), 13, 3, 10)
    m.box("Coal", (31, 0, 76), (3, 20, 4))
    for k in range(5):  # щит
        y = -74 + k * 22
        m.box("Patina", (54 - abs(k - 2) * 3, y, 2 - abs(k - 2) * 3), (6, 21.5, 138 - abs(k - 2) * 12))
    m.box("Brass", (58, -30, 2), (4, 10, 130))
    m.box("Brass", (58, -30, 14), (4, 104, 9))
    m.blob("Brass", (60, -30, 14), (9, 13, 13), 8, 5, 0.04)
    m.tube("Timber", (30, 46, FEET + 10), (38, 46, 104), 3, 3, 6)
    m.tube("Steel", (38, 46, 104), (40, 46, 134), 6, 0.5, 6)
    return m


def quadruped(m, fur, body, leg_h, head, neck=True, z=0.0):
    """body: (полудлина, полуширина, полувысота), спина на z."""
    lx, ly, lz = body
    m.blob(fur, (0, 0, z), (lx, ly, lz), 10, 7, 0.07)
    m.blob(fur, (lx * 0.55, 0, z + lz * 0.12), (lx * 0.5, ly * 0.98, lz * 1.05), 9, 6, 0.06)
    for sx in (-1, 1):
        for s in (-1, 1):
            x, y = sx * lx * 0.62, s * ly * 0.62
            top = z - lz * 0.35
            foot = z - leg_h
            limb(m, fur, [(x, y, top), (x - 6, y, (top + foot) / 2), (x + 2, y, foot + 6)],
                 [ly * 0.36, ly * 0.22, ly * 0.17])
            m.tube("BlackMetal", (x + 4, y, foot + 8), (x + 5, y, foot), ly * 0.2, ly * 0.24, 7)
    if neck:
        limb(m, fur, [(lx * 0.75, 0, z + lz * 0.3), head], [ly * 0.62, ly * 0.36])


def brass_stag():
    m = Mesh(164)
    quadruped(m, "FurLight", (66, 24, 27), 92, (78, 0, 60), True, 4)
    m.blob("FurLight", (88, 0, 64), (21, 10, 12), 8, 6, 0.05)
    m.blob("Coal", (107, 0, 60), (5, 5, 4), 6, 4, 0.05)
    for s in (-1, 1):
        m.tube("FurLight", (78, s * 8, 72), (68, s * 24, 80), 5, 1, 5)
        m.blob("Glow", (96, s * 8, 68), (2, 2, 2), 5, 4, 0.02)
        m.tube("Brass", (40, s * 22, 18), (-30, s * 23, 14), 2.5, 2.5, 5)
    m.tube("FurLight", (-64, 0, 14), (-78, 0, 2), 6, 2, 5)
    return m


def antler():
    """Рог, основание в нуле, растёт вверх и наружу (+Y). Красится целиком."""
    m = Mesh(165)
    limb(m, "Brass", [(0, 0, 0), (-8, 14, 26), (-6, 30, 56), (4, 34, 88)], [4.5, 4, 3.2, 1])
    for a, b in (((-8, 14, 26), (16, 18, 46)), ((-7, 24, 44), (20, 34, 70)), ((-6, 30, 56), (-22, 44, 84))):
        m.tube("Brass", a, b, 3.2, 0.7, 5)
    return m


def burrower():
    """Ноль на 24 см ниже центра капсулы, ступни на -64."""
    m = Mesh(166)
    quadruped(m, "Fur", (66, 42, 34), 64, (0, 0, 0), False, 0)
    m.blob("Fur", (66, 0, 0), (34, 25, 22), 9, 6, 0.06)
    m.blob("FurLight", (84, 0, -3), (24, 9, 12), 8, 5, 0.06)
    m.blob("Coal", (108, 0, -4), (5, 6, 5), 6, 4, 0.05)
    for s in (-1, 1):
        m.blob("Glow", (84, s * 14, 8), (2.4, 2.4, 2.4), 5, 4, 0.02)
        for k in range(4):
            m.tube("Steel", (48, s * 30 + (k - 1.5) * 7, -54), (84, s * 32 + (k - 1.5) * 9, -62), 3.6, 0.6, 5)
    for k in range(16):  # рудные пластины на спине
        a = k * 2.4
        x, y = 46 * math.cos(a) * (0.4 + 0.6 * (k % 3) / 2), 24 * math.sin(a)
        m.tube("Stone" if k % 4 else "Brass", (x, y, 22), (x * 1.1 - 8, y * 1.3, 48), 8, 1, 5)
    return m


def myco_bear():
    m = Mesh(167)
    quadruped(m, "Fur", (82, 50, 48), 92, (84, 0, 34), True, 4)
    m.blob("Fur", (102, 0, 34), (30, 27, 25), 9, 6, 0.06)
    m.blob("FurLight", (126, 0, 26), (16, 13, 11), 8, 5, 0.06)
    m.blob("Coal", (141, 0, 30), (5, 6, 4), 6, 4, 0.05)
    for s in (-1, 1):
        m.blob("Fur", (90, s * 22, 56), (7, 8, 9), 7, 5, 0.06)
        m.blob("Glow", (122, s * 13, 42), (2.4, 2.4, 2.4), 5, 4, 0.02)
        for x in (-50, 52):
            for k in range(4):
                m.tube("BlackMetal", (x + 10, s * 31 + (k - 1.5) * 7, -80), (x + 24, s * 31 + (k - 1.5) * 8, -87), 2.6, 0.5, 4)
    for k in range(9):
        a = k * 2.4
        x, y = -20 + 40 * math.cos(a), 30 * math.sin(a)
        h = 10 + 5 * (k % 3)
        m.tube("Paper", (x, y, 38), (x, y, 50 + h), 3.5, 3, 6)
        m.tube("Needles", (x, y, 48 + h), (x, y, 57 + h), 11, 3, 8)
    return m


def echo_pilgrim():
    m = Mesh(168)
    m.tube("Canvas", (0, 0, FEET), (0, 0, -6), 36, 22, 11)
    m.tube("Canvas", (0, 0, -6), (2, 0, 50), 22, 26, 11)
    m.tube("Canvas", (2, 0, 50), (4, 0, 60), 26, 12, 11)
    m.tube("Canvas", (0, 0, 56), (-4, 0, 96), 20, 7, 10)
    m.blob("Flesh", (13, 0, 70), (9, 10, 12), 7, 5, 0.05)
    for s in (-1, 1):
        m.blob("Vein", (21, s * 4, 73), (1.8, 1.8, 1.5), 5, 4, 0.02)
        hand = (44, s * 30, 22) if s > 0 else (34, -26, 6)
        limb(m, "Canvas", [(2, s * 25, 46), (14, s * 33, 18), hand], [10, 10, 11])
        m.blob("Flesh", (hand[0] + 5, hand[1], hand[2]), (6, 5, 6), 6, 4, 0.08)
    m.tube("Timber", (38, -26, FEET), (38, -26, 96), 2.8, 2.8, 6)
    ring(m, "Brass", (38, -26, 106), 10, 1.8, 12, "x")
    m.tube("Wattle", (0, 0, -8), (0, 0, -3), 24, 24, 11)
    return m


def node_guardian():
    """Капсула 155: ступни на -155."""
    m = Mesh(169)
    for s in (-1, 1):
        limb(m, "BlackMetal", [(0, s * 34, -30), (16, s * 46, -88), (0, s * 48, -140)], [26, 20, 17])
        m.box("BlackMetal", (12, s * 48, -146), (74, 42, 18))
        m.blob("Brass", (18, s * 46, -88), (20, 18, 18), 8, 5, 0.04)
        limb(m, "BlackMetal", [(0, s * 74, 88), (18, s * 104, 22), (46, s * 92, -44)], [24, 19, 24])
        m.box("BlackMetal", (54, s * 92, -62), (48, 44, 44))
        m.blob("Brass", (0, s * 78, 100), (36, 34, 28), 9, 6, 0.04)
        m.box("Vein", (26, s * 104, 24), (14, 5, 50))
    m.tube("BlackMetal", (0, 0, -46), (0, 0, 6), 42, 36, 8)
    m.tube("BlackMetal", (0, 0, 6), (6, 0, 108), 42, 70, 8)
    m.tube("Brass", (6, 0, 104), (6, 0, 116), 72, 60, 8)
    m.tube("BlackMetal", (10, 0, 114), (14, 0, 152), 26, 19, 8)
    m.box("Vein", (34, 0, 136), (4, 26, 6))
    for k in range(6):
        a = math.pi * (0.5 + k / 5.0)
        m.tube("BlackMetal", (-24 + 18 * math.cos(a), 44 * math.sin(a * 2) * 0.8, 104), (-72, 60 * math.sin(a * 2), 176), 9, 1, 5)
    return m


def tar_kiln():
    """Печь смолокурни вместо цилиндра: устье на -X."""
    m = Mesh(170)
    m.tube("Brick", (0, 0, 20), (0, 0, 190), 112, 104, 16)
    m.tube("Brick", (0, 0, 190), (0, 0, 262), 104, 46, 16)
    for z in (60, 130, 188):
        m.tube("BlackMetal", (0, 0, z - 4), (0, 0, z + 4), 113 - z * 0.04, 113 - z * 0.04, 16)
    m.tube("Brick", (0, 0, 255), (0, 0, 560), 34, 25, 10)
    m.tube("BlackMetal", (0, 0, 556), (0, 0, 572), 30, 30, 10)
    m.box("Brick", (-104, 0, 88), (46, 118, 130))
    m.box("Glow", (-128, 0, 78), (4, 62, 64))
    m.box("Stone", (-128, 0, 34), (40, 90, 16))
    return m


def shrine_spire():
    """Шпиль-реликварий Капища-озера, 78 м (ref-35): оплывший камень внизу, ажурный чёрный металл, огонь в сердце."""
    m = Mesh(171)
    rng = m.rng
    m.tube("Stone", (0, 0, -60), (0, 0, 900), 600, 470, 16)
    m.tube("Stone", (0, 0, 900), (0, 0, 1900), 470, 300, 16)
    for k in range(15):     # каменные «корни» обвивают основание
        a = 2 * math.pi * k / 15 + rng.uniform(-0.1, 0.1)
        twist, r, p = rng.uniform(-0.5, 0.5), rng.uniform(95, 150), None
        for j in range(9):
            t = j / 8.0
            big = 760 - 450 * t ** 0.7
            q = (big * math.cos(a + twist * t), big * math.sin(a + twist * t), -60 + 2150 * t)
            if p:
                m.tube("Stone", p, q, r * (1.15 - 0.75 * t), r * (1.05 - 0.75 * t), 8)
            p = q
    m.tube("BlackMetal", (0, 0, 1880), (0, 0, 2000), 360, 380, 8)
    for k in range(8):      # огненная камера за стрельчатыми рёбрами, вокруг башенки и аркбутаны
        a = 2 * math.pi * k / 8
        b, d = a + math.pi / 8, a + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        m.tube("BlackMetal", (340 * c, 340 * s, 1990), (300 * c, 300 * s, 3050), 34, 28, 6)
        m.tube("BlackMetal", (300 * c, 300 * s, 3050), (120 * c, 120 * s, 3650), 28, 18, 6)
        for e in (a, d):
            m.tube("BlackMetal", (322 * math.cos(e), 322 * math.sin(e), 2650), (310 * math.cos(b), 310 * math.sin(b), 2980), 14, 12, 5)
        m.tube("BlackMetal", (560 * c, 560 * s, 1150), (520 * c, 520 * s, 3000), 62, 46, 6)
        m.tube("BlackMetal", (520 * c, 520 * s, 3000), (510 * c, 510 * s, 3900 + 300 * (k % 2)), 60, 3, 6)
        for z in (2250, 2800):
            m.tube("BlackMetal", (530 * c, 530 * s, z), (315 * c, 315 * s, z + 260), 20, 16, 5)
        for z in (1900, 2500, 3000):
            m.tube("Brass", (525 * c, 525 * s, z), (525 * c, 525 * s, z + 24), 72, 72, 6)
    m.tube("Glow", (0, 0, 2000), (0, 0, 2500), 130, 170, 10)
    m.tube("Glow", (0, 0, 2500), (0, 0, 3200), 170, 10, 10)
    for z, r in ((3050, 320), (3650, 215), (4700, 170), (5500, 120)):
        ring(m, "Brass", (0, 0, z), r, 16, 16)
        m.tube("BlackMetal", (0, 0, z - 20), (0, 0, z + 30), r * 0.98, r * 0.9, 8)
    m.tube("BlackMetal", (0, 0, 3600), (0, 0, 5500), 190, 100, 8)
    m.tube("BlackMetal", (0, 0, 5500), (0, 0, 7800), 100, 5, 8)
    for z, r, h in ((3660, 205, 900), (4700, 165, 800), (5500, 115, 700)):
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            c, s = math.cos(a), math.sin(a)
            m.tube("BlackMetal", (r * c, r * s, z), (r * 1.04 * c, r * 1.04 * s, z + h), 20, 2, 5)
    for k in range(4):      # узкие окна с холодной Жилой
        a = math.pi * k / 2
        m.box("Vein", (172 * math.cos(a), 172 * math.sin(a), 4150), (12, 26, 620), math.degrees(a))
    return m


MESHES = {
    # имя: (функция, коллизия)
    "SM_Kit_ShrineSpire": (shrine_spire, "complex"),
    "SM_Kit_StationPlatform": (platform, "none"),
    "SM_Kit_StationCanopy": (canopy, "none"),
    "SM_Kit_StationCanopyZaimka": (lambda: canopy("СМОЛЯНАЯ ЗАИМКА"), "none"),
    "SM_Kit_StationCanopyKordon": (lambda: canopy("ДАЛЬНИЙ КОРДОН"), "none"),
    "SM_Kit_StationCanopyWest": (lambda: canopy("ЗАПАДНАЯ"), "none"),
    "SM_Kit_StationCanopyNorthEast": (lambda: canopy("СЕВЕРО-ВОСТОЧНАЯ"), "none"),
    "SM_Kit_StationCanopySouth": (lambda: canopy("ЮЖНАЯ"), "none"),
    "SM_Kit_StationCanopyBorder": (lambda: canopy("ТРОЙНОЙ КОРДОН"), "none"),
    "SM_Kit_StationCanopyFord": (lambda: canopy("ПОСАД У БРОДА"), "none"),
    "SM_Kit_StationCanopyHarbour": (lambda: canopy("ПОЛУКРУЖЬЕ"), "none"),
    "SM_Kit_StationCanopyMeadow": (lambda: canopy("ЛУГОВОЕ"), "none"),
    "SM_Kit_StationCanopyCastle": (lambda: canopy("ЧЕРНОКОРЬЕ"), "none"),
    "SM_Kit_StationCanopyPosad": (lambda: canopy("КАПИЩЕ УГЛЕЙ"), "none"),
    "SM_Kit_StationHouse": (station_house, "complex"),
    "SM_Kit_TrackSegment": (track_segment, "none"),
    "SM_Kit_Locomotive": (locomotive, "none"),
    "SM_Kit_Tender": (tender, "none"),
    "SM_Kit_Workbench": (workbench, "none"),
    "SM_Kit_AuctionKiosk": (auction_kiosk, "none"),
    "SM_Kit_GuildChest": (guild_chest, "none"),
    "SM_Kit_Telegraph": (telegraph, "none"),
    "SM_Kit_ContractBoard": (contract_board, "none"),
    "SM_Kit_TavernCounter": (tavern_counter, "none"),
    "SM_Kit_InfirmaryTable": (infirmary_table, "none"),
    "SM_Kit_ControlLever": (control_lever, "none"),
    "SM_Kit_TrainMap": (train_map, "none"),
    "SM_Kit_StationSignal": (station_signal, "none"),
    "SM_Kit_WheelDriver": (lambda: wheelset(104, 146, 12, 42), "none"),
    "SM_Kit_WheelPilot": (lambda: wheelset(50, 142, 8), "none"),
    "SM_Kit_WheelBogie": (lambda: wheelset(36, 140, 6), "none"),
    "SM_Kit_SideRod": (lambda: rod(-240, 240, (-240, 0, 240)), "none"),
    "SM_Kit_MainRod": (lambda: rod(0, 420, (0, 420)), "none"),
    "SM_Kit_Trestle": (trestle, "complex"),
    "SM_Kit_ChronicleBoard": (chronicle_board, "none"),
    "SM_Kit_SurveyBeacon": (survey_beacon, "none"),
    "SM_Kit_SynodShrine": (synod_shrine, "none"),
    "SM_Kit_SteamBarrel": (steam_barrel, "none"),
    "SM_Kit_SteamVent": (steam_vent, "none"),
    "SM_Kit_ResourceNode": (lambda: resource_node(0), "none"),
    "SM_Kit_ResourceNodeVein": (lambda: resource_node(1), "none"),
    "SM_Kit_GuildAnvil": (guild_anvil, "none"),
    "SM_Kit_SupplyCaravan": (supply_caravan, "none"),
    "SM_Kit_BellbirdPost": (bellbird_post, "none"),
    "SM_Kit_LootSatchel": (loot_satchel, "none"),
    "SM_Kit_Berth": (berth, "none"),
    "SM_Kit_TarKiln": (tar_kiln, "none"),
    "SM_Kit_EnemyDummy": (dummy, "none"),
    "SM_Kit_EnemyWalker": (walker, "none"),
    "SM_Kit_EnemyPressurer": (pressurer, "none"),
    "SM_Kit_EnemyShieldbearer": (shieldbearer, "none"),
    "SM_Kit_BrassStag": (brass_stag, "none"),
    "SM_Kit_Antler": (antler, "none"),
    "SM_Kit_Burrower": (burrower, "none"),
    "SM_Kit_MycoBear": (myco_bear, "none"),
    "SM_Kit_EchoPilgrim": (echo_pilgrim, "none"),
    "SM_Kit_NodeGuardian": (node_guardian, "none"),
}

for _role in range(12):
    MESHES["SM_Kit_TrainCar_%02d" % _role] = (lambda r=_role: train_car(r), "none")


def build_materials():
    parent = base.eal.load_asset(base.MAT_DIR + "/M_Ashwood_Surface")
    if parent is None:
        raise RuntimeError("сначала запустите dress_borpassazh_level.py: нет M_Ashwood_Surface")
    out = {slot: base.eal.load_asset("%s/%s" % (base.MAT_DIR, v[0])) for slot, v in base.SURFACES.items()}
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    for slot, (name, rgb, rough, metal, glow) in SURFACES.items():
        path = "%s/Materials/%s" % (KIT, name)
        mi = base.eal.load_asset(path) if base.eal.does_asset_exist(path) else None
        if mi is None:
            mi = tools.create_asset(name, KIT + "/Materials", unreal.MaterialInstanceConstant,
                                    unreal.MaterialInstanceConstantFactoryNew())
        base.mel.set_material_instance_parent(mi, parent)
        base.mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
        for pn, pv in (("Roughness", rough), ("Metallic", metal), ("EmissiveStrength", glow)):
            base.mel.set_material_instance_scalar_parameter_value(mi, pn, pv)
        base.mel.update_material_instance(mi)
        base.eal.save_loaded_asset(mi, False)
        out[slot] = mi
    # Слоты, которые AHoeStationHub перекрашивает под биом.
    out["SkinPillar"], out["SkinRoof"] = out["Timber"], out["PaintRust"]
    return out


def build_smoke_material():
    """M_Kit_Smoke для UHoeSmokeTrailComponent: мягкий край сферы, рваный шумом; плотность в данных экземпляра."""
    U, P = unreal, unreal.MaterialProperty
    mel, e, op = base.mel, base._expr, base._op
    path = KIT + "/Materials/M_Kit_Smoke"
    mat = base.eal.load_asset(path) if base.eal.does_asset_exist(path) else None
    if mat is None:
        mat = U.AssetToolsHelpers.get_asset_tools().create_asset("M_Kit_Smoke", KIT + "/Materials", U.Material, U.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", U.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("translucency_lighting_mode", U.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    color = e(mat, U.MaterialExpressionVectorParameter, -400, -200, parameter_name="Color", default_value=U.LinearColor(0.045, 0.040, 0.037, 1))
    mel.connect_material_property(color, "", P.MP_BASE_COLOR)
    mel.connect_material_property(e(mat, U.MaterialExpressionConstant, -400, 0, r=1.0), "", P.MP_ROUGHNESS)
    # 1 в центре сферы, 0 на краю.
    fres = e(mat, U.MaterialExpressionFresnel, -900, 200, exponent=1.0, base_reflect_fraction=0.0)
    soft = e(mat, U.MaterialExpressionOneMinus, -740, 200)
    base._link(fres, soft, "")
    sq = op(mat, U.MaterialExpressionMultiply, -600, 200, soft, soft)
    wp = e(mat, U.MaterialExpressionWorldPosition, -1300, 500)
    xz = e(mat, U.MaterialExpressionComponentMask, -1150, 500, r=True, g=False, b=True, a=False)
    base._link(wp, xz, "")
    tex = base.eal.load_asset("/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq")
    s = e(mat, U.MaterialExpressionTextureSample, -850, 500, texture=tex, sampler_type=base._sampler(tex))
    base._link(op(mat, U.MaterialExpressionMultiply, -1000, 500, xz, None, const_b=1 / 6000.0), s, "UVs")
    n = op(mat, U.MaterialExpressionLinearInterpolate, -600, 500, None, None, (s, "R"), const_a=0.45, const_b=1.3)
    data = e(mat, U.MaterialExpressionPerInstanceCustomData, -600, 700, data_index=0, const_default_value=0.0)
    a = op(mat, U.MaterialExpressionMultiply, -400, 300, op(mat, U.MaterialExpressionMultiply, -480, 300, sq, n), data)
    a = op(mat, U.MaterialExpressionMultiply, -320, 300, a, None, const_b=2.4)
    mel.connect_material_property(base._saturate(mat, -250, 300, a), "", P.MP_OPACITY)
    mel.recompile_material(mat)
    base.eal.save_loaded_asset(mat, False)


def build_map_material():
    """M_Kit_MapWest для AHoeTrainMap: лист карты материка на стене вагона."""
    U, P = unreal, unreal.MaterialProperty
    mel, e = base.mel, base._expr
    tex = base.eal.load_asset("/Game/HOE/Art/UI/T_UI_MapWest")
    if tex is None:
        unreal.log_warning("[KIT] нет T_UI_MapWest: сначала запустите import_ui_textures.py")
        return
    path = KIT + "/Materials/M_Kit_MapWest"
    mat = base.eal.load_asset(path) if base.eal.does_asset_exist(path) else None
    if mat is None:
        mat = U.AssetToolsHelpers.get_asset_tools().create_asset("M_Kit_MapWest", KIT + "/Materials", U.Material, U.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    s = e(mat, U.MaterialExpressionTextureSample, -400, 0, texture=tex, sampler_type=base._sampler(tex))
    mel.connect_material_property(s, "RGB", P.MP_BASE_COLOR)
    mel.connect_material_property(e(mat, U.MaterialExpressionConstant, -400, 300, r=0.9), "", P.MP_ROUGHNESS)
    mel.recompile_material(mat)
    base.eal.save_loaded_asset(mat, False)


def build():
    """HOE_KIT_ONLY="Locomotive,Wheel": пересобрать только меши, в имени которых есть одна из подстрок."""
    only = [w for w in os.environ.get("HOE_KIT_ONLY", "").split(",") if w]
    build_smoke_material()
    build_map_material()
    materials = build_materials()
    old = base.MESH_DIR
    base.MESH_DIR = KIT + "/Meshes"
    total = 0
    try:
        for name, (fn, collision) in MESHES.items():
            if only and not any(w in name for w in only):
                continue
            mesh = fn()
            dyn, slots = base.to_dynamic(mesh)
            sm = base.write_static_mesh(name, dyn, materials, slots, collision)
            base.set_simple_collision(sm, collision, mesh)
            base.eal.save_loaded_asset(sm, False)
            tris = sum(len(p[3]) for p in mesh.parts.values())
            total += tris
            unreal.log("[KIT] %s: %d треугольников, слоты %s" % (name, tris, ",".join(slots)))
    finally:
        base.MESH_DIR = old
    unreal.log("[KIT] готово: %d мешей, %d треугольников" % (len(MESHES), total))


if __name__ == "__main__":
    build()
