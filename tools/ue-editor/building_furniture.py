"""Мебель зданий (правило: docs/41 §5.5). Функция f_<вещь> строит вещь из buildings.ITEMS.

Оси вещи: X от стены в комнату, Y вдоль стены, начало посередине на полу.
"""
import math

import build_kit_meshes as kit


def legs(m, x, y, h, t=8, mat="Timber"):
    kit.legs(m, mat, x, y, h, t)


def seat(m, x, y, length):
    m.box("FreshWood", (x, y, 45), (34, length, 6))
    for s in (-1, 1):
        m.box("Timber", (x, y + s * (length / 2 - 18), 21), (28, 8, 42))


def jug(m, x, y, z, r=8.0):
    mat = m.rng.choice(("Brick", "Patina", "PaintGreen", "PaintRust", "FreshWood"))
    h = m.rng.uniform(1.6, 2.6) * r
    m.tube(mat, (x, y, z), (x, y, z + h), r * 0.7, r, 7)
    m.tube(mat, (x, y, z + h), (x, y, z + h * 1.35), r, r * 0.5, 7)


def candle(m, x, y, z):
    m.tube("Brass", (x, y, z), (x, y, z + 4), 8, 6, 8)
    m.tube("Paper", (x, y, z + 4), (x, y, z + 18), 2.6, 2.4, 6)
    m.tube("Glow", (x, y, z + 18), (x, y, z + 27), 3, 0.5, 5)


def seal(m, at, r, yaw=0.0):
    """Печать Ковчега, знак Синода (docs/18 §1.5): диск с 11 зубцами, кольцо, сомкнутое око без зрачка. При yaw 0 лицо смотрит вдоль Y."""
    s, t = type(m)(3), r * 0.16
    s.tube("Brass", (0, -t / 2, 0), (0, t / 2, 0), r * 0.84, r * 0.84, 22)
    for k in range(11):
        a = 360.0 * k / 11 + 90
        c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.box("Brass", (r * 0.88 * c, 0, r * 0.88 * n), (r * 0.24, t, r * 0.27), 0, a)
    for side in (-1, 1):
        y = side * t * 0.55
        kit.ring(s, "Brass", (0, y, 0), r * 0.64, r * 0.045, 22, "y")
        s.box("BlackMetal", (0, y, 0), (r * 0.92, t * 0.5, r * 0.05))
        arc = [(r * (-0.48 + 0.16 * k), r * 0.25 * (1 - ((k - 3) / 3.0) ** 2)) for k in range(7)]
        for up in (-1, 1):
            for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
                s.tube("BlackMetal", (x0, y, up * z0), (x1, y, up * z1), r * 0.03, r * 0.03, 5)
    kit.merge(m, s, at, yaw)


def f_table(m):
    for k in range(4):
        m.box("FreshWood", (-33 + k * 22, 0, 76), (21, 200, 7))
    for s in (-1, 1):
        m.box("Timber", (0, s * 76, 37), (60, 9, 73))
        seat(m, s * 76, 0, 180)
    m.box("Timber", (0, 0, 30), (8, 150, 10))
    for y in (-62, -10, 55):
        jug(m, m.rng.uniform(-24, 24), y, 80)
    candle(m, 4, 22, 80)


def f_roundtable(m):
    m.tube("FreshWood", (0, 0, 72), (0, 0, 80), 62, 62, 14)
    m.tube("Timber", (0, 0, 0), (0, 0, 72), 22, 9, 8)
    for k in range(4):
        a = math.pi / 2 * k + 0.5
        x, y = 80 * math.cos(a), 80 * math.sin(a)
        m.tube("FreshWood", (x, y, 42), (x, y, 47), 18, 18, 9)
        m.tube("Timber", (x, y, 0), (x, y, 42), 13, 7, 6)
    for k in range(9):
        m.box("Paper", (m.rng.uniform(-38, 38), m.rng.uniform(-38, 38), 81), (9, 13, 1), m.rng.uniform(0, 180))
    candle(m, 0, 0, 80)


def f_bar(m):
    for k in range(9):
        m.box("Timber", (26, -98 + k * 24.5, 46), (6, 23, 92))
    m.box("Timber", (-6, 0, 46), (52, 214, 88))
    m.box("FreshWood", (4, 0, 96), (78, 228, 8))
    m.tube("Brass", (40, -104, 18), (40, 104, 18), 3, 3, 8)
    for y in (-80, -50, 10, 64):
        jug(m, m.rng.uniform(-12, 12), y, 100)


def f_shelf(m):
    for s in (-1, 1):
        m.box("Timber", (0, s * 78, 100), (40, 5, 200))
    m.box("Timber", (-18, 0, 100), (4, 156, 200))
    for z in (12, 62, 110, 156, 198):
        m.box("FreshWood", (0, 0, z), (40, 156, 4))
        y = -66
        while y < 66 and z < 190:
            if m.rng.random() < 0.3:
                m.box(m.rng.choice(("Paper", "FreshWood", "PaintRust", "Canvas")), (2, y + 8, z + 14), (26, 22, 24))
                y += 30
            else:
                jug(m, m.rng.uniform(-2, 6), y, z + 2)
                y += 21


def f_bed(m):
    for s in (-1, 1):
        m.box("Timber", (0, s * 50, 34), (205, 6, 18))
    m.box("Timber", (-102, 0, 48), (7, 108, 95))
    m.box("Timber", (102, 0, 34), (7, 108, 66))
    m.box("Canvas", (0, 0, 44), (196, 94, 20))
    m.box(m.rng.choice(("PaintRust", "PaintTeal", "RedCloth")), (28, 0, 56), (140, 99, 7))
    m.box("Paper", (-46, 0, 58), (12, 99, 6))
    m.box("Paper", (-76, 0, 60), (36, 66, 14))


def f_wardbed(m):
    legs(m, 98, 45, 46, 5, "Steel")
    for x in (-100, 100):
        for z in (62, 92):
            m.tube("Steel", (x, -46, z), (x, 46, z), 2.5, 2.5, 6)
        for y in (-46, 46):
            m.tube("Steel", (x, y, 40), (x, y, 95), 3, 3, 6)
    m.box("Paper", (0, 0, 52), (196, 88, 14))
    m.box("PaintTeal", (34, 0, 61), (124, 92, 6))
    m.box("Paper", (-78, 0, 66), (34, 60, 12))


def f_bunk(m):
    for x in (-102, 102):
        for y in (-46, 46):
            m.box("Timber", (x, y, 95), (9, 9, 190))
    for z in (42, 132):
        m.box("Timber", (0, 0, z), (204, 98, 10))
        m.box("Canvas", (0, 0, z + 11), (194, 88, 12))
        m.box("PaintGreen", (30, 0, z + 19), (130, 92, 6))
        m.box("Paper", (-78, 0, z + 22), (30, 56, 10))


def f_chest(m):
    m.box("Timber", (0, 0, 24), (60, 104, 44))
    m.tube("FreshWood", (0, -52, 44), (0, 52, 44), 30, 30, 10)
    for y in (-38, 38):
        m.box("Brass", (0, y, 25), (63, 8, 46))
    m.box("Brass", (31, 0, 42), (5, 16, 18))


def cask(m, x, y, z, r=36.0, h=88.0):
    m.tube("FreshWood", (x, y, z), (x, y, z + h / 2), r * 0.84, r, 10)
    m.tube("FreshWood", (x, y, z + h / 2), (x, y, z + h), r, r * 0.84, 10)
    for f in (0.14, 0.86):
        m.tube("BlackMetal", (x, y, z + h * f - 3), (x, y, z + h * f + 3), r * 0.93, r * 0.93, 10)


def f_barrels(m):
    cask(m, 0, -44, 0)
    cask(m, 0, 40, 0)
    if m.rng.random() < 0.6:
        cask(m, -2, -2, 88, 28, 60)


def crate(m, x, y, z, s, yaw=0.0):
    m.box("FreshWood", (x, y, z + s / 2), (s - 6, s - 6, s - 4), yaw)
    c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for u in (-1, 1):
        for v in (-1, 1):
            a, b = u * (s / 2 - 4), v * (s / 2 - 4)
            m.box("Timber", (x + a * c - b * n, y + a * n + b * c, z + s / 2), (9, 9, s), yaw)
    for q in (5, s - 5):
        m.box("Timber", (x, y, z + q), (s, s, 8), yaw)


def f_crates(m):
    crate(m, -14, -42, 0, 80, m.rng.uniform(-5, 5))
    crate(m, -14, 44, 0, 74, m.rng.uniform(-5, 5))
    crate(m, -16, m.rng.uniform(-20, 20), 80, 62, m.rng.uniform(-20, 20))
    crate(m, 38, -50, 0, 40, 12)


def f_stack(m):
    m.box("Timber", (0, 0, 6), (196, 196, 12))
    for x in (-48, 48):
        for y in (-48, 48):
            crate(m, x, y, 12, 90, m.rng.uniform(-2, 2))
    crate(m, -30, 10, 102, 84, 8)
    m.box("Canvas", (48, -40, 108), (80, 84, 14), 6)


def f_sacks(m):
    for k in range(5):
        x, y, z = (-10, -50 + k * 33, 20) if k < 4 else (-12, 0, 52)
        m.blob("Canvas" if k % 2 else "Wattle", (x, y, z), (26, 22, 25), 8, 5, 0.1)
        m.tube("Canvas", (x, y, z + 20), (x + 4, y, z + 34), 6, 10, 6)


def f_rstove(m):
    """Русская печь: устье с огнём и лежанка. Трубу ставит сборка здания."""
    m.box("PaintCream", (0, 0, 45), (222, 202, 90))
    m.box("Stone", (0, 0, 5), (230, 210, 12))
    m.box("PaintCream", (-30, 0, 130), (160, 202, 84))
    for s in (-1, 1):
        m.box("PaintCream", (80, s * 70, 130), (62, 62, 84))
    m.box("PaintCream", (80, 0, 178), (62, 202, 18))
    m.box("Coal", (52, 0, 130), (6, 78, 80))
    m.box("Glow", (58, 0, 104), (14, 54, 18))
    m.box("Stone", (96, 0, 92), (40, 202, 6))
    for k in range(3):
        m.tube("Bark", (84, -26 + k * 24, 100), (112, -26 + k * 24, 100), 6, 6, 7, "FreshWood")
    m.box("RedCloth", (-40, 0, 176), (130, 170, 8))
    jug(m, 98, -70, 95)
    jug(m, 98, 68, 95)


def f_fireplace(m):
    for s in (-1, 1):
        m.box("Stone", (0, s * 112, 75), (104, 52, 150))
    m.box("Stone", (-42, 0, 75), (20, 176, 150))
    m.box("Stone", (0, 0, 170), (106, 280, 44))
    m.box("Timber", (8, 0, 198), (112, 290, 14))
    m.box("Stone", (-10, 0, 300), (84, 180, 200))
    m.box("Stone", (24, 0, 5), (60, 176, 10))
    for k in range(4):
        m.tube("Bark", (-20 + 8 * k, -60, 18 + 9 * (k % 2)), (-8 + 5 * k, 60, 18 + 9 * (k % 2)), 9, 8, 7, "FreshWood")
    for k in range(7):
        y = -48 + k * 16
        m.tube("Glow", (-8, y, 22), (-8 + m.rng.uniform(-6, 6), y + m.rng.uniform(-6, 6), m.rng.uniform(56, 92)), 11, 1, 5)
    for k in range(7):
        jug(m, 12, -110 + k * 36, 205)


def f_range(m):
    m.box("BlackMetal", (0, 0, 46), (84, 174, 84))
    m.box("Steel", (0, 0, 91), (90, 180, 6))
    for y in (-48, 48):
        m.box("Brass", (43, y, 50), (4, 60, 4))
        m.box("Glow", (43, y, 26), (3, 40, 10))
    for y, r in ((-52, 24), (6, 19), (56, 22)):
        m.tube("Brass" if r == 19 else "BlackMetal", (4, y, 94), (4, y, 94 + r * 1.2), r, r, 10)


def f_worktable(m):
    legs(m, 28, 80, 84, 9)
    m.box("FreshWood", (0, 0, 87), (72, 176, 7))
    m.box("Timber", (0, 0, 28), (60, 160, 5))
    for k in range(5):
        jug(m, m.rng.uniform(-22, 16), -72 + k * 34, 91 if k % 2 else 31)
    m.box("Steel", (12, 30, 92), (8, 40, 3), 20)
    m.box("Paper", (6, -30, 91), (26, 36, 1.5), 8)


def f_bench(m):
    seat(m, 0, 0, 165)


def f_desk(m):
    """Стол у стены, стул с проходимой стороны."""
    for s in (-1, 1):
        m.box("Timber", (-24, s * 62, 38), (70, 34, 76))
        for z in (20, 44, 66):
            m.box("Brass", (13, s * 62, z), (3, 10, 3))
    m.box("FreshWood", (-24, 0, 79), (84, 168, 7))
    m.box("PaintGreen", (-20, 0, 83), (46, 84, 1.5))
    for k in range(4):
        m.box("Paper", (-30 + 10 * k, -22 + 16 * k, 84.5 + k), (22, 30, 1), m.rng.uniform(-20, 20))
    m.box("PaintRust", (-46, 56, 92), (24, 32, 18))
    candle(m, -44, -58, 83)
    m.tube("Timber", (44, 0, 0), (44, 0, 42), 14, 8, 6)
    m.box("FreshWood", (44, 0, 45), (40, 42, 6))
    m.box("Timber", (63, 0, 72), (5, 40, 52))


def f_washstand(m):
    legs(m, 18, 26, 78, 6)
    m.box("FreshWood", (0, 0, 80), (46, 64, 5))
    m.tube("Brass", (2, 0, 82), (2, 0, 94), 13, 22, 12)
    m.tube("Water", (2, 0, 94), (2, 0, 95), 19, 19, 12)
    m.box("Paper", (-20, 0, 118), (3, 42, 52))


def f_coats(m):
    m.box("Timber", (-12, 0, 176), (6, 136, 14))
    for k in range(4):
        y = -50 + k * 33
        m.box("Brass", (-4, y, 176), (14, 4, 4))
        if k != 2:
            m.tube(("Fur", "Canvas", "PaintGreen", "Wattle")[k], (0, y, 168), (0, y, 72), 8, 17, 7)


def f_cupboard(m):
    m.box("Timber", (0, 0, 102), (50, 126, 204))
    for s in (-1, 1):
        for z in (54, 150):
            m.box("FreshWood", (26, s * 30, z), (4, 54, 86))
        m.box("Brass", (30, s * 8, 104), (4, 4, 16))
    m.box("FreshWood", (0, 0, 205), (60, 136, 8))


def f_loom(m):
    for x in (-44, 44):
        for y in (-70, 70):
            m.box("FreshWood", (x, y, 84), (9, 9, 168))
    for z in (60, 160):
        for x in (-44, 44):
            m.box("FreshWood", (x, 0, z), (8, 150, 8))
        for y in (-70, 70):
            m.box("FreshWood", (0, y, z), (96, 8, 8))
    for k in range(18):
        y = -58 + k * 6.8
        m.box("RedCloth" if k % 5 == 0 else "Paper", (0, y, 68), (86, 2, 2))
        m.box("Paper", (-8, y, 114), (2, 2, 90))
    m.box("RedCloth", (30, 0, 70), (30, 124, 3))


def f_hearth(m):
    """Горн: кирпичный очаг под вытяжкой, латунный хомут на трубе."""
    m.box("Brick", (0, 0, 45), (226, 300, 90))
    m.box("Coal", (36, 0, 92), (120, 190, 8))
    for k in range(16):
        m.blob("Glow" if k % 3 == 0 else "Coal", (m.rng.uniform(0, 70), m.rng.uniform(-70, 70), 97), (12, 12, 9), 6, 4, 0.3)
    for s in (-1, 1):
        m.box("Brick", (-20, s * 125, 160), (170, 46, 140))
    m.box("Brick", (-84, 0, 160), (46, 300, 140))
    for k in range(5):
        f = 1 - k * 0.13
        m.box("Brick", (-20 - 10 * k, 0, 248 + k * 38), (190 * f, 300 * f, 40))
    for z in (404, 416):
        m.box("Brass", (-20, 0, z), (160, 182, 6))
    m.box("Steel", (112, -100, 62), (6, 70, 50))


def f_anvil(m):
    m.tube("Bark", (0, 0, 0), (0, 0, 56), 32, 29, 10, "FreshWood")
    m.box("BlackMetal", (0, 0, 62), (30, 34, 12))
    m.box("BlackMetal", (0, 0, 73), (18, 20, 12))
    m.box("Steel", (0, 0, 86), (26, 56, 15))
    m.tube("Steel", (0, 28, 87), (0, 56, 91), 11, 2, 8)
    m.box("FreshWood", (6, -10, 96), (5, 44, 5), 30)
    m.box("BlackMetal", (16, 6, 98), (14, 24, 12), 30)


def f_engine(m):
    """Паровой привод мехов: котёл, цилиндр, коромысло, маховик."""
    m.box("Timber", (0, 0, 9), (116, 186, 18))
    m.tube("Brass", (0, -52, 18), (0, -52, 120), 33, 33, 14)
    m.blob("Brass", (0, -52, 120), (33, 33, 22), 14, 6, 0.01)
    for z in (36, 104):
        m.tube("BlackMetal", (0, -52, z - 4), (0, -52, z + 4), 35, 35, 14)
    m.tube("BlackMetal", (0, -52, 138), (0, -52, 188), 9, 11, 8)
    m.tube("Steel", (0, 44, 18), (0, 44, 70), 20, 20, 12)
    m.box("Timber", (0, 10, 92), (12, 12, 148))
    m.box("Brass", (0, 4, 164), (9, 124, 12))
    m.tube("Steel", (0, 58, 160), (0, 46, 70), 3.5, 3.5, 6)
    kit.wheel(m, 0, 74, 90, 56, 46, 6)


def f_tools(m):
    for k in range(6):
        m.box("Timber", (-12, 0, 90 + k * 18), (5, 214, 17))
    for k in range(10):
        y, h = -94 + k * 21, m.rng.uniform(26, 58)
        m.box("FreshWood", (-5, y, 182 - h / 2), (4, 5, h))
        m.box("Steel", (-4, y, 182 - h), (7, m.rng.uniform(8, 18), m.rng.uniform(8, 16)))
    for y in (-100, 100):
        m.box("Timber", (-12, y, 92), (10, 10, 184))


def f_coalbin(m):
    for s in (-1, 1):
        m.box("Timber", (s * 56, 0, 32), (7, 196, 64))
        m.box("Timber", (0, s * 96, 32), (116, 7, 64))
    m.box("Coal", (0, 0, 24), (106, 186, 46))
    for _ in range(22):
        m.blob("Coal", (m.rng.uniform(-42, 42), m.rng.uniform(-82, 82), m.rng.uniform(48, 64)), (15, 15, 12), 6, 4, 0.3)


def f_jars(m):
    """Срезы жил в банках светятся сквозь стекло."""
    for s in (-1, 1):
        m.box("BlackMetal", (0, s * 82, 102), (42, 5, 204))
    m.box("Timber", (-19, 0, 102), (4, 164, 204))
    for z in (14, 62, 110, 158, 203):
        m.box("FreshWood", (0, 0, z), (42, 162, 4))
        for k in range(6 if z < 200 else 0):
            y = -66 + k * 26
            m.tube("Vein" if (k + z) % 3 else "Patina", (2, y, z + 2), (2, y, z + 25), 8, 8, 8)
            m.tube("Brass", (2, y, z + 25), (2, y, z + 30), 9, 9, 8)


def f_boiler(m):
    m.box("Brick", (0, 0, 20), (150, 160, 40))
    m.tube("BlackMetal", (0, 0, 40), (0, 0, 200), 66, 66, 16)
    m.blob("BlackMetal", (0, 0, 200), (66, 66, 34), 16, 6, 0.01)
    for z in (66, 124, 184):
        m.tube("Brass", (0, 0, z - 4), (0, 0, z + 4), 69, 69, 16)
    m.box("Steel", (64, 0, 78), (12, 44, 36))
    m.box("Glow", (71, 0, 72), (3, 30, 12))
    m.tube("Brass", (62, 0, 148), (72, 0, 148), 15, 15, 12)
    m.tube("Paper", (72, 0, 148), (73, 0, 148), 12, 12, 12)
    m.tube("Brass", (20, 60, 170), (20, 74, 170), 6, 6, 8)
    m.tube("Brass", (20, 74, 4), (20, 74, 176), 6, 6, 8)


def f_scales(m):
    m.box("Timber", (0, 0, 8), (126, 166, 16))
    m.box("Steel", (10, 0, 19), (96, 130, 6))
    m.box("BlackMetal", (-50, 0, 90), (16, 24, 150))
    m.box("Brass", (-46, 0, 166), (12, 150, 8))
    m.tube("Brass", (-40, -40, 150), (-40, -40, 164), 14, 14, 10)
    m.tube("Brass", (-40, 0, 118), (-36, 0, 118), 24, 24, 16)
    m.blob("Canvas", (12, 10, 44), (32, 28, 26), 8, 5, 0.1)


def f_winch(m):
    for y in (-76, 76):
        m.box("Timber", (0, y, 60), (16, 16, 120))
        m.box("Timber", (0, y, 8), (104, 16, 16))
    m.tube("FreshWood", (0, -70, 96), (0, 70, 96), 22, 22, 12)
    for k in range(7):
        kit.ring(m, "Wattle", (0, -42 + k * 14, 96), 25, 5, 10, "y")
    for s in (-1, 1):
        m.box("Steel", (0, 88, 96), (110, 8, 8), 0, 45 * s)


def f_rope(m):
    for y, n in ((-34, 4), (32, 3)):
        for k in range(n):
            kit.ring(m, "Wattle", (0, y, 7 + k * 12), 25 - k, 6, 12)
    m.tube("FreshWood", (-30, -60, 6), (-30, 62, 190), 3, 3, 6)
    m.tube("Steel", (-30, 62, 190), (-30, 72, 214), 3, 1, 5)


def f_weapons(m):
    m.box("Timber", (-10, 0, 20), (30, 196, 10))
    m.box("Timber", (-16, 0, 130), (10, 196, 10))
    for k in range(8):
        y = -84 + k * 24
        m.tube("FreshWood", (2, y, 24), (-12, y, 120), 4, 3.5, 6)
        m.tube("Steel", (-12, y, 120), (-17, y, 182), 3, 2.4, 6)
    for s in (-1, 1):
        m.box("Timber", (-14, s * 96, 80), (12, 8, 160))


def f_altar(m):
    m.box("PaintCream", (0, 0, 48), (80, 190, 96))
    m.box("RedCloth", (2, 0, 97), (84, 120, 4))
    for y in (-76, 76):
        candle(m, 0, y, 98)


def f_bell(m):
    """Резонатор-глушитель: латунный колокол на постаменте, трубки к полу."""
    m.tube("Stone", (0, 0, 0), (0, 0, 24), 112, 108, 8)
    m.tube("PaintCream", (0, 0, 24), (0, 0, 100), 84, 76, 8)
    m.tube("Stone", (0, 0, 100), (0, 0, 112), 88, 88, 8)
    prof = ((112, 82), (126, 80), (160, 62), (216, 46), (252, 36), (270, 14))
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
        m.tube("Brass", (0, 0, z0), (0, 0, z1), r0, r1, 18)
    seal(m, (0, 0, 304), 36, 90)
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        c, s = math.cos(a), math.sin(a)
        m.tube("Brass", (96 * c, 96 * s, 14), (96 * c, 96 * s, 230), 6, 6, 8)
        m.tube("Brass", (96 * c, 96 * s, 226), (44 * c, 44 * s, 244), 6, 6, 8)
        m.tube("Vein", (96 * c, 96 * s, 120), (96 * c, 96 * s, 150), 7.5, 7.5, 8)


def f_pew(m):
    m.box("FreshWood", (0, 0, 45), (38, 146, 6))
    m.box("FreshWood", (-18, 0, 72), (5, 146, 44))
    for y in (-66, 66):
        m.box("Timber", (-2, y, 40), (42, 7, 80))


def f_woodstack(m):
    for row in range(6):
        for k in range(9):
            y = -108 + k * 27 + (row % 2) * 8
            m.tube("Bark", (-48, y, 14 + row * 25), (48, y + m.rng.uniform(-3, 3), 14 + row * 25), 12.5, 11.5, 7, "FreshWood")
    for y in (-122, 122):
        for x in (-34, 34):
            m.box("Timber", (x, y, 84), (9, 7, 168))


def f_pit(m):
    """Яма-печь: земляной вал и жар внутри."""
    for k in range(14):
        a = 2 * math.pi * k / 14
        m.blob("Soil", (104 * math.cos(a), 104 * math.sin(a), 10), (36, 36, 32), 7, 4, 0.2)
    m.tube("Coal", (0, 0, -10), (0, 0, 8), 88, 84, 14)
    for k in range(7):
        a = 0.9 * k
        m.blob("Glow" if k % 2 else "Coal", (44 * math.cos(a), 44 * math.sin(a), 10), (20, 20, 9), 7, 4, 0.3)
    m.tube("Bark", (-70, 20, 24), (60, -30, 30), 11, 9, 7, "FreshWood")


def f_vein(m):
    """Жила лезет от пола по стене, латунное кольцо держит её."""
    rng = m.rng
    for k in range(5):
        p, r = (-16, rng.uniform(-14, 14), 0), 9.0 - k
        a = -0.9 + 0.45 * k
        for j in range(5):
            q = (-22 + rng.uniform(-3, 3), p[1] + 24 * math.sin(a), p[2] + 34 * math.cos(a))
            m.tube("Flesh", p, q, r, r * 0.8, 6)
            if j % 2 == 0:
                m.tube("Vein", (p[0] + r * 0.7, p[1], p[2]), (q[0] + r * 0.6, q[1], q[2]), r * 0.35, r * 0.3, 4)
            p, r, a = q, r * 0.8, a + rng.uniform(-0.35, 0.35)
    kit.ring(m, "Brass", (-8, 0, 16), 24, 5, 12)


def f_corner(m):
    """Красный угол: полка, рушник, Печать Ковчега."""
    m.box("FreshWood", (-6, 0, 160), (34, 84, 5))
    m.box("Paper", (12, 0, 146), (2, 70, 30))
    m.box("RedCloth", (13.2, 0, 136), (1.5, 70, 6))
    seal(m, (-12, 0, 182), 17, 90)
    for y in (-30, 30):
        candle(m, 0, y, 163)


def f_cloth(m):
    """Стенное полотнище на латунной рейке."""
    m.tube("Brass", (2, -56, 222), (2, 56, 222), 3, 3, 6)
    mat = m.rng.choice(("RedCloth", "PaintTeal", "PaintGreen", "PaintRust"))
    m.box(mat, (0, 0, 158), (3, 96, 126))
    m.box("Paper", (1, 0, 110), (3, 96, 8))
    m.box("Paper", (1, 0, 206), (3, 96, 6))


def f_post(m):
    """Опорный столб с подкосами. Высоту подгоняет сборка здания."""
    m.box("Stone", (0, 0, 10), (40, 40, 20))
    m.box("Timber", (0, 0, 200), (24, 24, 400))
    for s in (-1, 1):
        m.box("Timber", (0, s * 42, 340), (110, 14, 14), 90, 45 * s)
    kit.ring(m, "Brass", (0, 0, 180), 18, 4, 8)


def f_rug(m):
    m.box(m.rng.choice(("RedCloth", "PaintRust", "PaintTeal")), (0, 0, 0.6), (210, 320, 1.2))
    for s in (-1, 1):
        m.box("Paper", (s * 92, 0, 0.8), (8, 300, 1.4))
        m.box("Paper", (0, s * 146, 0.8), (190, 8, 1.4))
    m.box("PaintCream", (0, 0, 0.9), (70, 110, 1.4))
