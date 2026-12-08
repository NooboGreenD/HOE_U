"""Модели Засевья: замок Чернокорье, пятна прорастания, лагеря и заимки (docs/41 §6.7, ref-49...54). Запускается из build_west_settlements.py."""
import math

import build_kit_meshes as kit
import ember_meshes as em
import west_meshes as wm

Mesh, DEEP, polar, pane, roof = em.Mesh, em.DEEP, em.polar, em.pane, em.roof


def merlons(m, x0, x1, y, z, n, deep=50):
    for k in range(n):
        m.box("Stone", (x0 + (k + 0.5) * (x1 - x0) / n, y, z + 50), ((x1 - x0) / n * 0.58, deep, 100))


def stone_wall():
    """Секция стены 6 м вдоль X: кладка, боевой ход, зубцы с обеих сторон."""
    m = Mesh(401)
    m.box("Stone", (0, 0, (-700 + 820) / 2), (606, 190, 1520))
    wm.masonry(m, -303, 303, 92, -60, 820, 1, "Stone", 110, 190)
    wm.masonry(m, -303, 303, -92, -60, 820, -1, "Stone", 110, 190)
    m.box("Stone", (0, 0, 835), (610, 250, 30))
    for s in (-1, 1):
        merlons(m, -300, 300, s * 108, 850, 4, 40)
    return m


def stone_tower():
    """Круглая башня 9 м в поперечнике, 18 м высотой."""
    m = Mesh(402)
    m.tube("Stone", (0, 0, -800), (0, 0, 160), 470, 440, 18)
    m.tube("Stone", (0, 0, 160), (0, 0, 1500), 420, 395, 18)
    for r in range(11):
        z = 210 + r * 118
        for k in range(18):
            if (k * 7 + r * 5) % 4:
                a = 2 * math.pi * (k + 0.5 * (r % 2)) / 18
                m.box("Stone", polar(414 - r * 2.0, a, z), (26, 138, 108), math.degrees(a))
    m.tube("Stone", (0, 0, 1480), (0, 0, 1560), 400, 460, 18)
    for k in range(12):
        a = 2 * math.pi * k / 12
        m.box("Stone", polar(436, a, 1620), (46, 130, 130), math.degrees(a))
        if k % 3 == 0:
            m.box("Glow" if k % 2 else "Coal", polar(404, a, 1150), (16, 40, 130), math.degrees(a))
            m.box("Coal", polar(416, a, 620), (16, 26, 130), math.degrees(a))
    m.tube("Timber", (0, 0, 1560), (0, 0, 2150), 7, 5, 6)
    m.box("RedCloth", (62, 0, 2060), (120, 3, 150))
    return m


def stone_gate():
    """Воротная башня: проезд 5 м вдоль X."""
    m = Mesh(403)
    for s in (-1, 1):
        m.box("Stone", (0, s * 590, 250), (800, 640, 1900))
        for out in (-1, 1):
            for r in range(9):
                for k in range(3):
                    m.box("Stone", (out * 402, s * (390 + k * 200), 60 + r * 125), (20, 186 - 14 * (r % 2), 116))
        for x in (-408, 408):
            m.box("Glow", (x, s * 590, 880), (14, 44, 140))
        m.box("Timber", (330, s * 262, 250), (200, 14, 480))
        kit.lantern(m, 440, s * 330, 380, 40)
        m.box("RedCloth", (418, s * 590, 560), (6, 150, 330))
    m.box("Stone", (0, 0, 900), (780, 560, 600))
    m.box("Stone", (0, 0, 1215), (860, 1880, 40))
    for x in (-400, 400):
        for k in range(9):
            m.box("Stone", (x, -840 + k * 210, 1290), (46, 120, 110))
    for k in range(7):                                  # поднятая решётка
        m.box("BlackMetal", (250, -210 + k * 70, 560), (12, 12, 130))
    return m


def vein_strand(m, pts, r, glow=True):
    for n, (a, b) in enumerate(zip(pts, pts[1:])):
        m.tube("Flesh", a, b, r, r * 0.97, 7)
        if glow and n % 2 == 0:
            up = [(q[0], q[1], q[2] + r * 0.86) for q in (a, b)]
            m.tube("Vein", up[0], up[1], r * 0.18, r * 0.12, 4)


def vein_run():
    """Жила по земле, 8 м вдоль X: сплетение чёрных корней, местами светится. Середина уходит в траву, стык незаметен."""
    m = Mesh(404)
    for k in range(6):
        y, r, f = m.rng.uniform(-70, 70), m.rng.uniform(12, 34), m.rng.uniform(0, 6.28)
        pts = [(-410 + i * 102.5, y + 34 * math.sin(f + i * 0.9), m.rng.uniform(-6, 12)) for i in range(9)]
        vein_strand(m, pts, r, k < 2)
    for _ in range(5):
        x, s = m.rng.uniform(-340, 340), m.rng.choice((-1, 1))
        vein_strand(m, [(x, s * 60, 4), (x + 60, s * 150, 6), (x + 150, s * 250, -16)], 9, False)
    return m


def brass_fence():
    """Латунная ограда, секция 6,3 м: столбы с навершием и две цепи."""
    m = Mesh(405)
    m.tube("Stone", (-315, 0, -60), (-315, 0, 24), 34, 28, 8)
    m.tube("Brass", (-315, 0, 20), (-315, 0, 190), 13, 10, 8)
    m.blob("Brass", (-315, 0, 205), (19, 19, 24), 8, 5, 0)
    kit.ring(m, "Patina", (-315, 0, 120), 15, 4, 10)
    for z in (70, 150):
        prev = None
        for i in range(9):
            f = i / 8.0
            q = (-315 + 630 * f, 0, z - 26 * math.sin(math.pi * f))
            if prev:
                m.tube("Brass", prev, q, 2.6, 2.6, 4)
            prev = q
    return m


def ruin_house():
    """Дом проглоченной деревни: стены по плечо, остатки черепицы, жилы по камню. Дверной проём на +X."""
    m = Mesh(406)
    lx, ly = 760.0, 980.0
    m.box("Stone", (0, 0, -110), (lx, ly, 240))

    def wall(a, b, skip=()):
        n = max(2, round(math.dist(a, b) / 70))
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for k in range(n):
            if k not in skip:
                f = (k + 0.5) / n
                h = 150 + 110 * abs(math.sin(k * 1.3 + a[0])) + m.rng.uniform(-30, 50)
                m.box("Stone", (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, h / 2), (math.dist(a, b) / n + 1, 52, h), yaw)
    c = [(-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2)]
    for k in range(4):
        wall(c[k], c[(k + 1) % 4], (6, 7) if k == 1 else ())
    for s in (-1, 1):                                   # уцелевшие фронтоны и кусок крыши
        m.face("Stone", [(-lx / 2 + 10, s * ly / 2, 200), (lx / 2 - 10, s * ly / 2, 200), (0, s * ly / 2, 560)], (0, 0, 200))
        m.face("Stone", [(-lx / 2 + 10, s * (ly / 2 - 40), 200), (lx / 2 - 10, s * (ly / 2 - 40), 200), (0, s * (ly / 2 - 40), 560)], (0, s * 900, 200))
    for k in range(5):
        for s in (-1, 1):
            if (k + s) % 3:
                m.box("PaintRust", (s * 205, -ly / 2 + 60 + k * 96, 372), (470, 90, 10), 0, -s * 43)
    for k in range(4):
        m.box("Timber", (m.rng.uniform(-200, 200), m.rng.uniform(-300, 300), 40), (330, 18, 18), m.rng.uniform(0, 180), m.rng.uniform(-18, 18))
    for k in range(4):
        y = -380 + 240 * k
        vein_strand(m, [(520, y, -4), (400, y + 30, 30), (372, y + 50, 160), (330, y + 70, 235), (200, y + 60, 60), (60, y + 20, 8)], 13, k % 2 == 0)
    return m


def debris():
    """Обломки деревни, которые держит в воздухе Осколок: куски крыш, телега, доски в 6-14 м над землёй."""
    m = Mesh(407)
    for k in range(9):
        x, y, z = m.rng.uniform(-420, 420), m.rng.uniform(-420, 420), m.rng.uniform(600, 1400)
        yaw, tilt = m.rng.uniform(0, 360), m.rng.uniform(-35, 35)
        if k % 3 == 0:
            m.box("PaintRust", (x, y, z), (230, 160, 12), yaw, tilt)
            m.box("Timber", (x, y, z - 12), (250, 14, 12), yaw, tilt)
        elif k % 3 == 1:
            m.box("Timber", (x, y, z), (260, 16, 12), yaw, tilt)
        else:
            m.blob("Stone", (x, y, z), (44, 34, 28), 7, 4, 0.3)
    return m


def tripod():
    """Козлы с талью над жилой."""
    m = Mesh(408)
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.tube("Timber", polar(165, a, -20), polar(8, a, 380), 8, 6, 6)
    m.tube("Brass", (0, -14, 352), (0, 14, 352), 20, 20, 12)
    m.tube("Steel", (0, 0, 340), (0, 0, 120), 1.8, 1.8, 4)
    m.tube("Brass", (0, 0, 80), (0, 0, 122), 26, 20, 10)
    return m


def vein_crates():
    """Латунные ящики с жилой, приёмная клеть."""
    m = Mesh(409)
    for x, y, z, yaw in ((-80, -50, 0, 4), (30, -46, 0, -6), (-30, 54, 0, 9), (-30, -48, 62, 14), (96, 50, 0, 30)):
        m.box("Brass", (x, y, z + 30), (94, 66, 58), yaw)
        m.box("Patina", (x, y, z + 60), (100, 72, 8), yaw)
        m.box("BlackMetal", (x, y, z + 34), (98, 10, 60), yaw)
    m.box("Vein", (96, 50, 66), (60, 34, 5), 30)
    return m


def expedition_tent():
    """Шатёр экспедиции 6 x 8 м, вход на +X, внутри стол с приборами."""
    m = Mesh(410)
    lx, ly, wall, top = 600.0, 800.0, 190.0, 390.0
    c = [(-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2)]
    for k in range(4):
        a, b = c[k], c[(k + 1) % 4]
        parts = [(a, b)] if k != 1 else [(a, (lx / 2, -90)), ((lx / 2, 90), b)]
        for p, q in parts:
            for d, inner in ((0, False), (5, True)):
                f = 1 - d / 300.0
                pts = [(p[0] * f, p[1] * f, -10), (q[0] * f, q[1] * f, -10), (q[0] * f, q[1] * f, wall), (p[0] * f, p[1] * f, wall)]
                mid = ((p[0] + q[0]) * 2, (p[1] + q[1]) * 2, 90)
                m.face("Canvas", pts, mid if inner else (0, 0, 90))
        ra, rb = [(0, math.copysign(140, q[1]), top) for q in (a, b)]
        edge = [(a[0] * 1.07, a[1] * 1.05, wall - 14), (b[0] * 1.07, b[1] * 1.05, wall - 14)]
        pts = edge + ([rb] if ra == rb else [rb, ra])
        m.face("Canvas", pts, (0, 0, 0))
        m.face("Canvas", [(x, y, z - 4) for x, y, z in pts], (0, 0, 900))
        m.tube("Timber", (*a, -30), (*a, wall), 6, 5, 6)
        m.tube("Wattle", (a[0] * 1.05, a[1] * 1.04, wall - 10), (a[0] * 1.5, a[1] * 1.32, 0), 1.6, 1.6, 4)
    for s in (-1, 1):
        m.tube("Timber", (0, s * 140, -20), (0, s * 140, top + 30), 7, 6, 6)
    m.box("RedCloth", (0, 180, top + 46), (3, 80, 40))
    m.box("FreshWood", (-120, 120, 84), (110, 240, 8))
    for y in (20, 220):
        m.box("Timber", (-120, y, 40), (90, 8, 80))
    m.tube("Brass", (-120, 90, 88), (-120, 90, 130), 14, 8, 10)
    m.tube("Brass", (-130, 170, 88), (-110, 175, 150), 4, 10, 8)
    m.box("Paper", (-100, 130, 89), (50, 70, 1.5), 10)
    kit.lantern(m, 0, 0, 250, 110)
    return m


def cottage():
    """Дом пастуха: толстые каменные стены, дерновая крыша, дверь на +X (ref-54)."""
    m = Mesh(411)
    lx, ly = 620.0, 980.0
    m.box("Stone", (0, 0, (DEEP + 250) / 2), (lx - 20, ly - 20, 250 - DEEP))
    for s in (-1, 1):
        wm.masonry(m, -lx / 2, lx / 2, s * (ly / 2 - 8), -40, 250, s, "Stone", 58, 100)
        for r in range(5):
            for k in range(9):
                m.box("Stone", (s * (lx / 2 - 8), -ly / 2 + 55 + k * 109 + (20 if r % 2 else 0) * (k < 8), r * 58 - 10), (24, 102, 54))
        m.face("Stone", [(-lx / 2, s * (ly / 2 - 6), 248), (lx / 2, s * (ly / 2 - 6), 248), (0, s * (ly / 2 - 6), 540)], (0, 0, 250))
        pane(m, lx / 2 + 6, s * 280, 140, "x", 1, 56, 56)
        pane(m, -lx / 2 - 6, s * 220, 140, "x", -1, 50, 50)
        slope = [(s * (lx / 2 + 50), -ly / 2 - 40, 205), (s * (lx / 2 + 50), ly / 2 + 40, 205), (0, ly / 2 + 40, 572), (0, -ly / 2 - 40, 572)]
        m.face("Grass", slope, (0, 0, 0))
        m.face("Soil", [(x, y, z - 26) for x, y, z in slope], (0, 0, 1500))
        m.face("Soil", [slope[0], slope[1], (slope[1][0], slope[1][1], 179), (slope[0][0], slope[0][1], 179)], (0, 0, 190))
        for _ in range(60):
            f, y = m.rng.random(), m.rng.uniform(-ly / 2, ly / 2)
            x, z = s * (lx / 2 + 40) * f, 572 - 367 * f
            m.tube("Grass", (x, y, z - 4), (x + s * m.rng.uniform(0, 14), y + m.rng.uniform(-10, 10), z + m.rng.uniform(12, 30)), 5, 1, 3)
    m.box("Timber", (lx / 2 + 8, 0, 105), (14, 100, 210))
    m.box("Stone", (lx / 2 + 50, 0, -6), (90, 160, 30))
    m.box("Stone", (0, ly / 2 - 60, 600), (90, 90, 190))
    return m


def dry_wall():
    """Сухая кладка, секция 4 м."""
    m = Mesh(412)
    for r in range(4):
        x = -205 + (22 if r % 2 else 0)
        while x < 196:
            w = min(m.rng.uniform(38, 66), 206 - x)
            m.box("Stone", (x + w / 2, m.rng.uniform(-4, 4), 6 + r * 27), (w - 2, 62 - r * 8, 26), m.rng.uniform(-4, 4))
            x += w
    for k in range(8):
        m.box("Stone", (-180 + k * 51, 0, 118), (14, 42, 34), m.rng.uniform(-8, 8), 12)
    return m


def vein_cut():
    """Раскоп со вскрытой жилой: лежит вдоль Y, резчик стоит с +X. Светящаяся сердцевина отдельной моделью."""
    m = Mesh(413)
    for s in (-1, 1):
        m.box("Soil", (s * 92, 0, 2), (46, 500, 34), 0, s * 14)
        for k in range(5):
            m.tube("Timber", (s * 72, -200 + k * 100, -40), (s * 74, -200 + k * 100, 34), 6, 5, 5)
        m.box("FreshWood", (s * 68, 0, 14), (6, 470, 30))
    for k in range(5):
        f, r = m.rng.uniform(0, 6.28), (34, 28, 22, 16, 14)[k]
        pts = [(-30 + 15 * k + 12 * math.sin(f + i), -280 + i * 70, 14 + 14 * math.sin(i * 0.8 + f)) for i in range(9)]
        vein_strand(m, pts, r, False)
    for y in (-150, 150):
        m.box("Brass", (0, y, 50), (130, 16, 8))
        for s in (-1, 1):
            m.tube("Brass", (s * 60, y, -10), (s * 60, y, 54), 5, 5, 6)
    m.tube("Brass", (74, 100, 0), (74, 100, 46), 20, 24, 10)
    m.box("Steel", (80, -90, 26), (12, 70, 4), 20)
    m.box("Timber", (80, -140, 28), (10, 44, 8), 20)
    return m


def vein_core():
    m = Mesh(414)
    prev = None
    for i in range(9):
        q = (8 * math.sin(i * 1.1), -140 + i * 35, 46 + 6 * math.sin(i * 0.9))
        if prev:
            m.tube("Vein", prev, q, 17, 17, 8)
        prev = q
    return m


def licence_desk():
    """Стол конторы: бумаги, печать, весы. Посетитель с +X."""
    m = Mesh(415)
    m.box("FreshWood", (0, 0, 88), (90, 210, 8))
    m.box("Timber", (-6, 0, 43), (66, 190, 84))
    m.box("RedCloth", (30, 0, 66), (4, 150, 40))
    for k in range(5):
        m.box("Paper", (-10 + 12 * (k % 2), -70 + 22 * k, 93 + k % 2), (30, 22, 2 + 3 * (k % 3)), 8 * k)
    m.tube("Brass", (18, 50, 92), (18, 50, 112), 9, 5, 10)
    m.tube("Brass", (-16, 78, 92), (-16, 78, 140), 2.5, 2.5, 6)
    m.box("Brass", (-16, 78, 138), (4, 50, 3))
    for s in (-1, 1):
        m.tube("Brass", (-16, 78 + s * 23, 110), (-16, 78 + s * 23, 113), 11, 11, 10)
    for y in (-100, 100):
        m.box("Timber", (-46, y, 115), (9, 9, 240))
    m.box("Timber", (-46, 0, 214), (8, 215, 46))
    em.seal_disc(m, (-34, 0, 214), 18)
    kit.lantern(m, -30, -74, 168, 22)
    return m


SHARD = {
    "SM_West_StoneWall": (stone_wall, "box"), "SM_West_StoneTower": (stone_tower, "complex"), "SM_West_StoneGate": (stone_gate, "complex"),
    "SM_West_VeinRun": (vein_run, "none"), "SM_West_BrassFence": (brass_fence, "box"), "SM_West_RuinHouse": (ruin_house, "complex"), "SM_West_Debris": (debris, "none"),
    "SM_West_Tripod": (tripod, "complex"), "SM_West_VeinCrates": (vein_crates, "box"), "SM_West_ExpeditionTent": (expedition_tent, "complex"),
    "SM_West_Cottage": (cottage, "complex"), "SM_West_DryWall": (dry_wall, "box"),
}
KIT = {"SM_Kit_VeinCut": (vein_cut, "none"), "SM_Kit_VeinCore": (vein_core, "none"), "SM_Kit_LicenceDesk": (licence_desk, "none")}
