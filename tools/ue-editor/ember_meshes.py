"""Модели Угольного Края: посад паломников, обитель, табор, острог, огни-молельни (docs/41 §6.6, ref-77, 80, 81, 83). Запускается из build_west_settlements.py.

Дверь и лицо на +X, стены и частоколы вдоль X. Мел берётся из PaintCream, крыши постоялых дворов красные, у обители чёрные.
"""
import math

import build_kit_meshes as kit
import dress_borpassazh_level as base
import west_meshes as wm

Mesh = base.Mesh
DEEP = -260.0


def polar(r, a, z):
    return r * math.cos(a), r * math.sin(a), z


def roof(m, lx, ly, z, rise, over, mat, at=(0, 0, 0), yaw=0):
    """Крыша из dress_borpassazh_level, перекрашенная и без хвои на скатах."""
    r = Mesh(m.rng.randrange(10 ** 6))
    base.gable_roof(r, lx, ly, z, rise, over)
    r.parts.pop("Needles", None)
    r.parts[mat] = r.parts.pop("Timber")
    for s in (-1, 1):
        e = s * (lx / 2 - 4)
        r.face("PaintCream", [(e, -ly / 2, z - 4), (e, ly / 2, z - 4), (e, 0, z + rise - 8)], (0, 0, z))
    kit.merge(m, r, at, yaw)


def pane(m, x, y, z, axis, out, w=70, h=100, arch=False):
    """Светящееся окно в тёмной раме."""
    def put(mat, dy, dz, a, b, deep):
        if axis == "x":
            m.box(mat, (x + out * deep, y + dy, z + dz), (8, a, b))
        else:
            m.box(mat, (x + dy, y + out * deep, z + dz), (a, 8, b))
    put("Timber", 0, 0, w + 18, h + 18, 0)
    put("Glow", 0, 0, w, h, 3)
    put("Timber", 0, 0, 6, h, 5)
    put("Timber", 0, h * 0.12, w, 6, 5)
    if arch:
        put("Stone", 0, h / 2 + 16, w + 34, 20, 4)


def frame_floor(m, lx, ly, z0, z1, n_x, n_y):
    """Этаж фахверка с частыми окнами."""
    h, mid = z1 - z0, (z0 + z1) / 2
    m.box("PaintCream", (0, 0, mid), (lx - 14, ly - 14, h))
    for s in (-1, 1):
        for k in range(n_x + 1):
            m.box("Timber", (-lx / 2 + k * lx / n_x, s * ly / 2, mid), (20, 18, h))
        for k in range(n_y + 1):
            m.box("Timber", (s * lx / 2, -ly / 2 + k * ly / n_y, mid), (18, 20, h))
        for z in (z0 + 8, z1 - 8):
            m.box("Timber", (0, s * ly / 2, z), (lx + 18, 22, 16))
            m.box("Timber", (s * lx / 2, 0, z), (22, ly + 18, 16))
        for k in range(n_x):
            pane(m, -lx / 2 + (k + 0.5) * lx / n_x, s * (ly / 2 - 4), mid + 8, "y", s, 66, 96)
        for k in range(n_y):
            pane(m, s * (lx / 2 - 4), -ly / 2 + (k + 0.5) * ly / n_y, mid + 8, "x", s, 66, 96)


def guest_house(seed=301):
    """Гостинец: белёный каменный низ, два свеса фахверка, красная крыша, галерея и фонари."""
    m = Mesh(seed)
    lx, ly = 960.0, 1160.0
    m.box("Stone", (0, 0, (DEEP + 50) / 2), (lx + 30, ly + 30, 50 - DEEP))
    m.box("PaintCream", (0, 0, 205), (lx, ly, 310))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(5):
                m.box("Stone", (sx * (lx / 2 - 14), sy * (ly / 2 - 14), 80 + k * 62), (64 if k % 2 else 44, 44 if k % 2 else 64, 56))
    for s in (-1, 1):
        for k in range(3):
            pane(m, -290 + 290 * k, s * (ly / 2 + 2), 210, "y", s, 74, 120, True)
    for y in (-400, -230, 230, 400):
        pane(m, lx / 2 + 2, y, 210, "x", 1, 74, 120, True)
    m.box("Timber", (lx / 2 + 6, 0, 165), (14, 150, 235))
    m.box("Stone", (lx / 2 + 8, 0, 298), (24, 210, 28))
    for k in range(3):
        m.box("Stone", (lx / 2 + 30 + 42 * k, 0, 18 - 22 * k), (60, 250, 60))
    frame_floor(m, lx + 70, ly + 70, 360, 640, 4, 5)
    frame_floor(m, lx + 130, ly + 130, 640, 900, 4, 5)
    for s in (-1, 1):                                                       # галерея над входом
        m.box("Timber", (lx / 2 + 190, s * 330, 180), (20, 20, 400))
        kit.lantern(m, lx / 2 + 190, s * 180, 296, 40)
    m.box("FreshWood", (lx / 2 + 120, 0, 372), (180, 720, 14))
    m.box("Timber", (lx / 2 + 200, 0, 470), (12, 720, 12))
    for k in range(13):
        m.box("Timber", (lx / 2 + 200, -348 + k * 58, 424), (8, 8, 92))
    roof(m, ly + 130, lx + 130, 900, 640, 60, "PaintRust", yaw=90)
    for y in (-260, 260):                                                   # слуховые окна
        m.box("PaintCream", (330, y, 1080), (200, 150, 170))
        pane(m, 432, y, 1080, "x", 1, 70, 90)
        roof(m, 260, 170, 1160, 90, 16, "PaintRust", (330, y, 0))
    for x, y in ((-200, 380), (-200, -420)):
        m.box("Brick", (x, y, 1330), (110, 90, 620))
        m.box("Stone", (x, y, 1646), (134, 112, 20))
        m.tube("Brass", (x, y, 1650), (x, y, 1720), 22, 18, 8)
    m.box("RedCloth", (lx / 2 + 70, -470, 560), (5, 110, 300))
    m.box("RedCloth", (lx / 2 + 70, 470, 560), (5, 110, 300))
    return m


def white_wall():
    """Стена обители, секция 6 м: каменный цоколь, побелка, чёрная кровля поверху."""
    m = Mesh(302)
    m.box("Stone", (0, 0, (DEEP + 110) / 2), (612, 150, 110 - DEEP))
    m.box("PaintCream", (0, 0, 320), (606, 110, 430))
    m.box("Stone", (0, 0, 470), (608, 126, 22))
    for k in range(3):
        m.box("Coal", (-200 + 200 * k, 0, 400), (26, 116, 80))
    for s in (-1, 1):
        m.box("PaintCream", (0, s * 70, 250), (70, 60, 300))
        m.face("BlackMetal", [(-306, s * 100, 528), (306, s * 100, 528), (306, 0, 600), (-306, 0, 600)], (0, 0, 400))
        m.face("BlackMetal", [(-306, s * 100, 524), (306, s * 100, 524), (306, 0, 530), (-306, 0, 530)], (0, 0, 700))
    return m


def white_tower():
    m = Mesh(303)
    m.tube("Stone", (0, 0, DEEP), (0, 0, 160), 400, 380, 16)
    m.tube("PaintCream", (0, 0, 160), (0, 0, 900), 360, 330, 16)
    for z in (560, 900):
        m.tube("Stone", (0, 0, z - 14), (0, 0, z + 14), 366, 366, 16)
    m.tube("PaintCream", (0, 0, 914), (0, 0, 1080), 350, 350, 16)
    for k in range(8):
        a = math.pi * (k + 0.5) / 4
        m.box("Glow", polar(350, a, 1000), (10, 60, 96), math.degrees(a))
        m.box("Coal", polar(343, a, 420), (10, 24, 110), math.degrees(a))
    m.tube("BlackMetal", (0, 0, 1080), (0, 0, 1540), 420, 6, 16)
    m.tube("Brass", (0, 0, 1520), (0, 0, 1640), 10, 3, 6)
    m.blob("Brass", (0, 0, 1600), (28, 28, 28), 8, 5, 0)
    return m


def seal_disc(m, at, r):
    """Печать Ковчега: латунное колесо с оком, лицом вдоль X."""
    x, y, z = at
    s = 1 if x >= 0 else -1
    m.tube("Brass", (x - 8, y, z), (x + 8, y, z), r, r, 24)
    for k in range(14):
        a = 2 * math.pi * k / 14
        m.box("Brass", (x, y + r * 1.06 * math.cos(a), z + r * 1.06 * math.sin(a)), (14, r * 0.2, r * 0.2))
    m.tube("BlackMetal", (x + s * 8, y, z), (x + s * 12, y, z), r * 0.66, r * 0.66, 20)
    m.tube("Brass", (x + s * 12, y, z), (x + s * 17, y, z), r * 0.5, r * 0.44, 18)
    m.tube("Glow", (x + s * 17, y, z), (x + s * 20, y, z), r * 0.18, r * 0.18, 12)


def white_gate():
    """Ворота обители: проезд 5 м вдоль X, две башни, над аркой Печать."""
    m = Mesh(304)
    for s in (-1, 1):
        m.box("Stone", (0, s * 560, (DEEP + 130) / 2), (640, 560, 130 - DEEP))
        m.box("PaintCream", (0, s * 560, 560), (590, 520, 880))
        m.box("Stone", (0, s * 560, 1000), (630, 560, 26))
        m.tube("BlackMetal", (0, s * 560, 1012), (0, s * 560, 1420), 430, 6, 4)
        m.tube("Brass", (0, s * 560, 1400), (0, s * 560, 1500), 8, 3, 6)
        for x in (-298, 298):
            m.box("Glow", (x, s * 560, 760), (10, 60, 130))
            m.box("Coal", (x, s * 560, 420), (10, 26, 110))
        m.box("Timber", (200, s * 272, 260), (230, 14, 500))
        kit.lantern(m, 340, s * 340, 360, 50)
    m.box("PaintCream", (0, 0, 780), (520, 640, 300))
    m.box("Stone", (0, 0, 640), (560, 620, 28))
    m.box("Stone", (0, 0, 940), (560, 640, 24))
    for s in (-1, 1):
        seal_disc(m, (s * 270, 0, 790), 110)
    return m


def seal_tower():
    """Шпиль обители, 46 м: белый низ, чёрный выросший металл, наверху колесо Печати (ref-77)."""
    m = Mesh(305)
    m.box("Stone", (0, 0, (DEEP + 140) / 2), (1200, 1200, 140 - DEEP))
    m.box("PaintCream", (0, 0, 800), (1080, 1080, 1340))
    for z in (520, 1000, 1470):
        m.box("Stone", (0, 0, z), (1120, 1120, 28))
    for s in (-1, 1):
        for q in (-300, 0, 300):
            for z in (760, 1240):
                pane(m, q, s * 542, z, "y", s, 80, 210, True)
                pane(m, s * 542, q, z, "x", s, 80, 210, True)
    m.box("Timber", (548, 0, 270), (20, 200, 300))
    for k in range(4):
        m.box("Stone", (600 + 44 * k, 0, 90 - 30 * k), (50, 360, 110))
    m.tube("BlackMetal", (0, 0, 1480), (0, 0, 2700), 500, 250, 12)
    m.tube("BlackMetal", (0, 0, 2700), (0, 0, 3900), 250, 90, 12)
    for k in range(8):
        a, prev = 2 * math.pi * k / 8, None
        for i in range(9):
            f = i / 8.0
            q = polar(620 - 520 * f ** 0.7, a + 0.9 * f, 1350 + 2600 * f)
            if prev:
                m.tube("BlackMetal", prev, q, 62 * (1.1 - f), 58 * (1.02 - f), 6)
            prev = q
        m.tube("BlackMetal", polar(560, a, 1480), polar(640, a, 2150), 60, 4, 6)
    for z, r in ((1500, 560), (2700, 290), (3500, 170)):
        kit.ring(m, "Brass", (0, 0, z), r, 18, 20)
    m.tube("Brass", (0, 0, 3880), (0, 0, 4250), 30, 22, 8)
    seal_disc(m, (0.1, 0, 4500), 330)
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        m.box("Glow", polar(400, a, 2050), (20, 40, 230), math.degrees(a))
    return m


def cells():
    """Кельи: длинный белый корпус вдоль Y, аркада по лицу +X."""
    m = Mesh(306)
    lx, ly = 780.0, 2760.0
    m.box("Stone", (0, 0, (DEEP + 60) / 2), (lx + 40, ly + 40, 60 - DEEP))
    m.box("PaintCream", (-70, 0, 350), (lx - 140, ly, 600))
    m.box("PaintCream", (lx / 2 - 70, 0, 500), (140, ly, 300))
    for k in range(12):
        y = -ly / 2 + k * ly / 11.0
        m.box("PaintCream", (lx / 2 - 30, min(max(y, -ly / 2 + 30), ly / 2 - 30), 200), (60, 60, 300))
        if k < 11:
            c = y + ly / 22.0
            for s in (-1, 1):
                m.box("Stone", (lx / 2 - 30, c + s * 76, 330), (64, 60, 34))
            m.box("Stone", (lx / 2 - 30, c, 352), (64, 110, 30))
            m.box("Timber" if k % 2 else "Glow", (lx / 2 - 144, c, 190 if k % 2 else 220), (12, 90, 220 if k % 2 else 90))
            pane(m, lx / 2 + 2, c, 530, "x", 1, 50, 80)
            pane(m, -lx / 2 - 2, c, 480, "x", -1, 50, 90)
    m.box("Stone", (0, 0, 654), (lx + 30, ly + 30, 20))
    roof(m, ly, lx, 664, 380, 50, "BlackMetal", yaw=90)
    for y in (-900, 0, 900):
        m.box("PaintCream", (-120, y, 1010), (90, 90, 260))
        m.box("Stone", (-120, y, 1146), (112, 112, 16))
    return m


def tent_cone(seed=307):
    m = Mesh(seed)
    n, r, top = 10, 215.0, 330.0
    for k in range(n):
        a, b = 2 * math.pi * (k - 0.5) / n, 2 * math.pi * (k + 0.5) / n
        if k == 0:                                                          # полог откинут
            m.face("Coal", [polar(r * 0.93, a, 4), polar(r * 0.93, b, 4), polar(40, 0, 270)], (0, 0, -500))
            continue
        m.face("RedCloth" if k % 5 == 3 else "Canvas", [polar(r, a, 0), polar(r, b, 0), polar(16, b, top), polar(16, a, top)], (0, 0, 0))
    for k in range(6):
        a = 2 * math.pi * (k + 0.2) / 6
        m.tube("FreshWood", polar(10, a, top - 20), polar(40, a + 2.6, top + 60), 4, 3, 5)
        m.tube("Wattle", polar(r * 0.8, a, 60), polar(r * 1.32, a, 0), 1.6, 1.6, 4)
    m.box("Wattle", (r + 60, 0, 3), (120, 110, 6))
    m.blob("Canvas", (r * 1.1, 110, 20), (42, 30, 24), 7, 4, 0.2)
    return m


def tent_ridge():
    m = Mesh(308)
    lx, ly, top = 460.0, 330.0, 235.0
    for s in (-1, 1):
        slope = [(-lx / 2, s * ly / 2, 0), (lx / 2, s * ly / 2, 0), (lx / 2, 0, top), (-lx / 2, 0, top)]
        m.face("Canvas", slope, (0, 0, 0))
        m.face("Canvas", [(x, y * 0.98, z - 4) for x, y, z in slope], (0, s * 900, 900))
        m.tube("Timber", (s * (lx / 2 + 14), 0, -20), (s * (lx / 2 + 14), 0, top + 26), 6, 5, 6)
        for x in (-lx / 2, 0, lx / 2):
            m.tube("Wattle", (x, s * ly / 2 * 0.7, 70), (x, s * (ly / 2 + 80), 0), 1.6, 1.6, 4)
    m.face("Canvas", [(-lx / 2, -ly / 2, 0), (-lx / 2, ly / 2, 0), (-lx / 2, 0, top)], (0, 0, 0))
    m.box("RedCloth", (-20, 70, 22), (190, 70, 24))
    m.box("Wattle", (20, -70, 12), (200, 70, 12))
    m.box("Timber", (lx / 2 + 70, 90, 22), (60, 44, 44))
    return m


def campfire():
    m = Mesh(309)
    for k in range(9):
        m.blob("Stone", polar(62, 2 * math.pi * k / 9, 6), (17, 15, 13), 6, 4, 0.25)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.tube("Bark", polar(48, a, 4), polar(4, a + 0.4, 44), 7, 6, 6)
    m.blob("Glow", (0, 0, 34), (24, 24, 40), 7, 5, 0.35)
    for s in (-1, 1):
        m.tube("BlackMetal", (s * 84, 0, -10), (s * 84, 0, 130), 3, 3, 5)
    m.tube("BlackMetal", (-88, 0, 126), (88, 0, 126), 3, 3, 5)
    m.tube("BlackMetal", (0, 0, 70), (0, 0, 98), 22, 26, 10)
    return m


def banner():
    """Стяг на высоком древке, полотнище вдоль X."""
    m = Mesh(310)
    m.tube("Timber", (0, 0, -60), (0, 0, 760), 9, 6, 7)
    m.box("Timber", (58, 0, 720), (140, 8, 8))
    for k in range(6):
        m.box("RedCloth" if k != 2 else "PaintCream", (62, 0, 686 - k * 62), (112 - 4 * k, 3, 62))
    m.tube("Brass", (0, 0, 760), (0, 0, 830), 12, 1, 6)
    return m


def causeway():
    """Секция гати 6 м вдоль X, настил 5 м, нулевая высота на настиле."""
    m = Mesh(311)
    for k in range(17):
        m.box("FreshWood" if k % 6 == 1 else "Timber", (-288 + k * 36, m.rng.uniform(-5, 5), -5), (33.5, 500, 10))
    for s in (-1, 1):
        m.box("Timber", (0, s * 190, -28), (604, 26, 36))
        for x in (-200, 100):
            m.tube("Timber", (x, s * 236, -2400), (x, s * 226, 118), 17, 13, 7)
            m.tube("Timber", (x, s * 236, -420), (x, -s * 236, -60), 8, 8, 5)
            m.box("Brass", (x, s * 226, 116), (30, 30, 6))
        for a, b, za, zb in ((-300, -200, 94, 102), (-200, 100, 102, 102), (100, 300, 102, 94)):
            m.tube("Wattle", (a, s * 226, za), (b, s * 226, zb), 3.5, 3.5, 5)
    return m


def causeway_fire():
    """Две жаровни на сваях по бокам гати."""
    m = Mesh(312)
    for s in (-1, 1):
        m.tube("Timber", (0, s * 300, -2400), (0, s * 300, 230), 20, 15, 8)
        m.tube("BlackMetal", (0, s * 300, 230), (0, s * 300, 272), 18, 44, 10)
        kit.ring(m, "Brass", (0, s * 300, 270), 45, 4, 12)
        m.blob("Glow", (0, s * 300, 300), (30, 30, 52), 7, 5, 0.35)
    return m


def ostrog_tower():
    """Башня острога 14 м: брёвна в железе, площадка под крышей, стяг на +X (ref-81)."""
    m = Mesh(313)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube("Timber", (sx * 260, sy * 260, DEEP), (sx * 225, sy * 225, 1240), 30, 24, 8)
    for k in range(13):
        q = -240 + 40 * k
        for s in (-1, 1):
            m.tube("Timber", (q, s * 246, DEEP), (q * 0.9, s * 222, 900), 21, 18, 6)
            m.tube("Timber", (s * 246, q, DEEP), (s * 222, q * 0.9, 900), 21, 18, 6)
    for z in (90, 380, 680):
        w = 560 - z * 0.06
        for s in (-1, 1):
            m.box("PaintRust", (0, s * w / 2, z), (w, 12, 110))
            m.box("PaintRust", (s * w / 2, 0, z), (12, w, 110))
            for k in range(6):
                m.blob("Steel", (-w / 2 + (k + 0.5) * w / 6, s * (w / 2 + 8), z + 36), (7, 7, 7), 5, 3, 0)
    m.box("FreshWood", (0, 0, 910), (660, 660, 20))
    for s in (-1, 1):
        for k in range(9):
            q = -300 + 75 * k
            m.box("Timber", (q, s * 318, 980), (62, 12, 120))
            m.box("Timber", (s * 318, q, 980), (12, 62, 120))
    roof(m, 640, 640, 1230, 300, 50, "Timber")
    kit.lantern(m, 0, 0, 1120, 80)
    m.tube("Timber", (290, 0, 900), (290, 0, 1700), 9, 6, 6)
    m.box("RedCloth", (296, 60, 1500), (4, 120, 330))
    m.box("Brass", (299, 60, 1540), (4, 60, 60))
    for k in range(14):
        m.box("Timber", (-275, 0, 60 + 60 * k), (8, 90, 8))
    return m


def barrack():
    """Казарма: длинный сруб вдоль Y, дверь на +X."""
    m = Mesh(314)
    lx, ly = 700.0, 1960.0
    m.box("Stone", (0, 0, (DEEP + 30) / 2), (lx + 30, ly + 30, 30 - DEEP))
    m.box("Timber", (0, 0, 170), (lx - 20, ly - 20, 290))
    for k in range(9):
        z = 48 + k * 32
        for s in (-1, 1):
            m.tube("Timber", (s * lx / 2, -ly / 2 - 26, z), (s * lx / 2, ly / 2 + 26, z), 17, 17, 7)
            m.tube("Timber", (-lx / 2 - 26, s * ly / 2, z + 14), (lx / 2 + 26, s * ly / 2, z + 14), 17, 17, 7)
    for s in (-1, 1):
        for y in (-760, -440, 440, 760):
            pane(m, s * (lx / 2 + 14), y, 190, "x", s, 76, 70)
    m.box("FreshWood", (lx / 2 + 18, 0, 140), (12, 130, 220))
    m.box("Stone", (lx / 2 + 70, 0, 6), (110, 200, 40))
    roof(m, ly, lx, 340, 300, 55, "Timber", yaw=90)
    for y in (-500, 500):
        m.box("Stone", (-60, y, 640), (80, 80, 300))
    for k in range(4):
        m.box("PaintRust", (lx / 2 + 26, -240 - 40 * k, 90), (8, 34, 120))
    return m


def revetment():
    """Секция бруствера 4 м: дощатая стенка лицом к +Y, за ней земляной вал."""
    m = Mesh(315)
    for k in range(4):
        m.box("Timber" if k % 3 else "FreshWood", (m.rng.uniform(-4, 4), 0, 18 + k * 34), (404, 10, 31))
    for x in (-150, 0, 150):
        m.tube("Timber", (x, 12, -90), (x, 10, 168), 10, 8, 6)
    xs = [-205 + k * 102.5 for k in range(5)]
    rows = [[(x, -8, 128) for x in xs],
            [(x, -115 + m.rng.uniform(-12, 12), 96 + m.rng.uniform(-8, 12)) for x in xs],
            [(x, -240 + m.rng.uniform(-25, 25), -50) for x in xs]]
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            m.face("Soil", [a[k], a[k + 1], b[k + 1]], (0, -60, -400))
            m.face("Soil", [a[k], b[k + 1], b[k]], (0, -60, -400))
    for _ in range(5):
        m.blob("Canvas", (m.rng.uniform(-170, 170), -18, 140), (34, 20, 13), 6, 4, 0.15)
    return m


def stakes():
    """Рогатки: ряд заострённых кольев в сторону -Y."""
    m = Mesh(316)
    for k in range(9):
        x = -250 + k * 62 + m.rng.uniform(-10, 10)
        m.tube("Timber", (x, 60, -40), (x, -70, 150), 9, 7, 6)
        m.tube("FreshWood", (x, -70, 150), (x + m.rng.uniform(-6, 6), -98, 190), 7, 1, 6)
    m.tube("Timber", (-280, 8, 46), (280, 4, 50), 8, 8, 6)
    m.tube("Steel", (-280, -40, 110), (280, -44, 104), 1.5, 1.5, 4)
    return m


def siege_tower():
    """Осадная башня 18 м на колёсах, ржавые щиты (ref-81). Ход вдоль X."""
    m = Mesh(317)

    def shrink(z):
        return 1 - (z - 70) / 1710.0 * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube("Timber", (sx * 360, sy * 270, 70), (sx * 180, sy * 135, 1780), 24, 18, 7)
    for k in range(7):
        z = 160 + 250 * k
        f, g = shrink(z), shrink(z + 250)
        for s in (-1, 1):
            m.box("Timber", (0, s * 270 * f, z), (720 * f, 18, 22))
            m.box("Timber", (s * 360 * f, 0, z), (18, 540 * f, 22))
            if k < 6:
                d = 1 if k % 2 else -1
                m.tube("Timber", (-d * 360 * f, s * 270 * f, z), (d * 360 * g, s * 270 * g, z + 250), 10, 10, 6)
        m.box("FreshWood", (0, 0, z), (690 * f, 500 * f, 10))
    for z, h in ((330, 420), (1500, 320)):
        f = shrink(z)
        for k in range(4):
            for s in (-1, 1):
                m.box("PaintRust", (-270 * f + k * 180 * f, s * (290 * f + 12), z + m.rng.uniform(-20, 20)), (172 * f, 10, h))
        m.box("PaintRust", (385 * f, 0, z), (10, 500 * f, h))
    for x in (-260, 0, 260):
        for s in (-1, 1):
            m.tube("Timber", (x, s * 300, 74), (x, s * 334, 74), 76, 76, 14)
            m.tube("Steel", (x, s * 334, 74), (x, s * 342, 74), 24, 22, 10)
    roof(m, 400, 360, 1790, 170, 30, "Timber")
    m.box("RedCloth", (190, 190, 1560), (90, 4, 260))
    return m


def haystack():
    m = Mesh(318)
    m.blob("Hay", (0, 0, 120), (185, 185, 190), 11, 7, 0.10)
    m.blob("Hay", (0, 0, 250), (95, 95, 130), 9, 5, 0.10)
    m.tube("Timber", (0, 0, 200), (6, 0, 440), 7, 4, 6)
    for _ in range(26):
        a = m.rng.uniform(0, 6.28)
        m.tube("Hay", polar(150, a, m.rng.uniform(10, 120)), polar(m.rng.uniform(200, 240), a + 0.1, -4), 5, 1, 3)
    return m


def reeds():
    """Куртина тростника: стебли растут из-под воды, тёмные метёлки."""
    m = Mesh(319)
    for _ in range(46):
        x, y, h = m.rng.gauss(0, 120), m.rng.gauss(0, 90), m.rng.uniform(170, 300)
        tip = (x + m.rng.uniform(-26, 40), y + m.rng.uniform(-24, 24), h)
        m.tube("Hay", (x, y, -160), tip, 2.6, 1.2, 3)
        if m.rng.random() < 0.6:
            m.tube("Bark", (tip[0], tip[1], h - 12), (tip[0] + 2, tip[1], h + 26), 5, 4, 4)
    return m


def candle_stall():
    """Прилавок Свечного торга: полосатый навес, свечи, латунные Печати. Покупатель подходит с +X."""
    m = Mesh(320)
    for x, h in ((-150, 290), (150, 236)):
        for y in (-200, 200):
            m.box("Timber", (x, y, h / 2 - 10), (12, 12, h + 20))
        m.box("Timber", (x, 0, h), (10, 420, 10))
    for k in range(7):
        y0, y1, mat = -222 + k * 63.4, -222 + (k + 1) * 63.4, ("Canvas", "RedCloth", "PaintCream")[k % 3]
        top, mid, low = (-190, 310), (10, 274), (195, 246)
        for (xa, za), (xb, zb) in ((top, mid), (mid, low)):
            m.face(mat, [(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)], (0, 0, 0))
            m.face(mat, [(xa, y0, za - 3), (xa, y1, za - 3), (xb, y1, zb - 3), (xb, y0, zb - 3)], (0, 0, 900))
        m.face(mat, [(195, y0, 246), (195, y1, 246), (199, (y0 + y1) / 2, 212)], (0, 0, 220))
    m.box("FreshWood", (80, 0, 92), (100, 370, 10))
    m.box("Timber", (80, 0, 46), (84, 350, 86))
    for k in range(9):
        y = -165 + k * 41
        for x in (60, 100):
            h = m.rng.uniform(12, 34)
            m.tube("PaintCream", (x, y, 97), (x, y, 97 + h), 4.5, 4, 6)
            m.blob("Glow", (x, y, 102 + h), (2.8, 2.8, 6), 5, 4, 0)
    for k in range(5):
        y = -150 + k * 75
        m.tube("Steel", (150, y, 236), (150, y, 206), 0.8, 0.8, 3)
        m.tube("Brass", (149, y, 190), (152, y, 190), 15, 15, 12)
    m.box("Timber", (-110, 0, 120), (40, 340, 10))
    for k in range(12):
        m.tube("PaintCream", (-110, -150 + k * 27, 125), (-110, -150 + k * 27, 150 + (k * 7) % 22), 6, 6, 6)
    for y in (-160, 160):
        m.box("Timber", (-110, y, 58), (36, 10, 116))
    m.box("Wattle", (-50, 150, 26), (70, 60, 52))
    kit.lantern(m, 130, 0, 196, 24)
    return m


def ember_pillar():
    """Огонь-молельня, 6,4 м: чёрный металл на каменном цоколе, ниша со свечами, латунная чаша (ref-80). Пламя отдельной моделью."""
    m = Mesh(321)
    m.tube("Stone", (0, 0, -120), (0, 0, 40), 170, 150, 12)
    m.tube("Stone", (0, 0, 40), (0, 0, 86), 126, 118, 12)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        m.tube("BlackMetal", polar(104, a, 80), polar(46, a, 520), 15, 9, 6)
        m.tube("BlackMetal", polar(74, a, 330), polar(74, a + math.pi / 2, 330), 5, 5, 5)
        m.tube("BlackMetal", polar(90, a, 190), polar(58, a + math.pi / 2, 430), 4, 4, 5)
    m.tube("BlackMetal", (0, 0, 80), (0, 0, 520), 52, 34, 8)
    m.box("Brass", (62, 0, 170), (10, 74, 130))
    m.box("Coal", (66, 0, 165), (8, 54, 100))
    for k in range(5):
        m.tube("PaintCream", (74, -20 + 10 * k, 116), (74, -20 + 10 * k, 130 + (k * 5) % 13), 3, 3, 5)
    seal_disc(m, (70, 0, 290), 30)
    m.tube("BlackMetal", (0, 0, 510), (0, 0, 540), 60, 60, 12)
    m.tube("Brass", (0, 0, 540), (0, 0, 625), 62, 150, 14)
    kit.ring(m, "Brass", (0, 0, 625), 150, 9, 18)
    m.tube("Coal", (0, 0, 612), (0, 0, 628), 138, 138, 14)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.tube("BlackMetal", polar(150, a, 625), polar(164, a, 672), 6, 3, 5)
    return m


def ember_flame():
    """Пламя чаши: начало на углях."""
    m = Mesh(322)
    m.blob("Glow", (0, 0, 30), (112, 112, 46), 10, 5, 0.2)
    for k in range(7):
        x, y, _ = polar(52, 2 * math.pi * k / 7, 0)
        m.tube("Glow", (x, y, 20), (x * 0.5 + m.rng.uniform(-16, 16), y * 0.5 + m.rng.uniform(-16, 16), m.rng.uniform(130, 210)), 34, 2, 6)
    m.tube("Glow", (0, 0, 30), (10, 4, 280), 48, 2, 7)
    return m


wm.SURFACES["Hay"] = ("MI_West_Hay", (0.330, 0.225, 0.085), 0.95, 0, 0)
EMBER = {
    "SM_West_GuestHouse": (guest_house, "complex"), "SM_West_WhiteWall": (white_wall, "box"), "SM_West_WhiteTower": (white_tower, "complex"),
    "SM_West_WhiteGate": (white_gate, "complex"), "SM_West_SealTower": (seal_tower, "complex"), "SM_West_Cells": (cells, "complex"),
    "SM_West_TentCone": (tent_cone, "box"), "SM_West_TentRidge": (tent_ridge, "box"), "SM_West_Campfire": (campfire, "none"), "SM_West_Banner": (banner, "none"),
    "SM_West_Causeway": (causeway, "complex"), "SM_West_CausewayFire": (causeway_fire, "complex"), "SM_West_OstrogTower": (ostrog_tower, "complex"),
    "SM_West_Barrack": (barrack, "complex"), "SM_West_Revetment": (revetment, "complex"), "SM_West_Stakes": (stakes, "box"),
    "SM_West_SiegeTower": (siege_tower, "complex"), "SM_West_Haystack": (haystack, "complex"), "SM_West_Reeds": (reeds, "none"),
    "SM_West_CandleStall": (candle_stall, "complex"),
}
KIT = {"SM_Kit_CandleStall": (candle_stall, "none"), "SM_Kit_EmberPillar": (ember_pillar, "none"), "SM_Kit_EmberFlame": (ember_flame, "none")}
