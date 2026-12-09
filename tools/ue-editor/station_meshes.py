"""Станции запада: один кит, у каждой провинции своя кожа и компоновка (docs/23 §1, §4, docs/13 §5; правило: docs/41 §5.6).

Перрон и навес стоят в осях AHoeStationHub: X по ходу поезда, путь на Y 545. Размеры перрона обязаны совпадать с коллизией актора.
Вещи двора: лицо на +X, начало на земле. Вокзалы с интерьером собирает building_meshes.py, здесь только их украшения (DECO).
"""
import math

import build_kit_meshes as kit
import building_furniture as bf
import building_meshes as bm
import dress_borpassazh_level as base
import ember_meshes as em

Mesh = base.Mesh
X0, X1, DEEP = -8200.0, 600.0, -260.0
SHORT = -3300.0             # откуда начинается навес полустанка
# deck: настил и кромка; posts: опоры; roof: вид, кровля, карниз; board: поле вывески; load: что лежит на перроне.
STYLES = {
    "home": dict(title="БОР-ПАССАЖ", deck=("plank", "Timber", "Stone"), posts=("iron", "BlackMetal"), roof=("gable", "Tar", "PaintCream"), needles=True, x0=X0, board="PaintGreen", load="forest"),
    "west": dict(title="ЗАПАДНАЯ", deck=("plank", "Tar", "Boulder"), posts=("log", "Timber"), roof=("shed", "Timber", "FreshWood"), needles=True, x0=SHORT, board="Tar", load="forest"),
    "north_east": dict(title="СЕВЕРО-ВОСТОЧНАЯ", deck=("plank", "FreshWood", "Log"), posts=("log", "FreshWood"), roof=("gable", "Timber", "FreshWood"), needles=True, x0=-5300.0, board="PaintRust", load="tar"),
    "south": dict(title="ЮЖНАЯ", deck=("slab", "Stone", "Stone"), posts=("iron", "PaintGreen"), roof=("shed", "Tar", "PaintCream"), needles=True, x0=-4200.0, board="PaintGreen", load="mail"),
    "border": dict(title="ТРОЙНОЙ КОРДОН", deck=("plank", "Timber", "Log"), posts=("log", "Timber"), roof=("gable", "GreyWood", "Timber"), x0=-5300.0, board="Tar", load="army"),
    "ford": dict(title="ПОСАД У БРОДА", deck=("plank", "GreyWood", "Boulder"), posts=("bent", "Patina"), roof=("sieve", "Felt", "Brass"), x0=-6200.0, board="Patina", load="spore"),
    "harbour": dict(title="ПОЛУКРУЖЬЕ", deck=("slab", "Ashlar", "Ashlar"), posts=("iron", "Patina"), roof=("arch", "Patina", "Brass"), x0=X0, board="PaintTeal", load="sea"),
    "meadow": dict(title="ЛУГОВОЕ", deck=("plank", "GreyWood", "Boulder"), posts=("log", "GreyWood"), roof=("cloth", "Canvas", "Brass"), x0=-4200.0, board="Tar", load="expedition"),
    "castle": dict(title="ЧЕРНОКОРЬЕ", deck=("slab", "WetStone", "Boulder"), posts=("stone", "Stone"), roof=("shed", "Tar", "RedCloth"), x0=SHORT, board="RedCloth", load="toll"),
    "posad": dict(title="КАПИЩЕ УГЛЕЙ", deck=("slab", "Lime", "Stone"), posts=("arcade", "Lime"), roof=("gable", "Coal", "Brass"), crest=True, x0=X0, board="Coal", load="candle"),
    # Мглистое Поморье: обожжённый кирпич, чугун, просмолённая кровля
    "pristan": dict(title="КРАНОВАЯ ГАЛЕРЕЯ", deck=("slab", "Brick", "Ashlar"), posts=("iron", "BlackMetal"), roof=("arch", "Tar", "Brass"), x0=X0, board="PaintTeal", load="sea"),
    "shlyuz": dict(title="РЯЖЕВЫЙ ШЛЮЗ", deck=("plank", "GreyWood", "Log"), posts=("iron", "Patina"), roof=("gable", "Tar", "PaintCream"), x0=-4200.0, board="PaintTeal", load="mail"),
    "strelka": dict(title="ПОМОРСКАЯ СТРЕЛКА", deck=("slab", "Brick", "Stone"), posts=("iron", "BlackMetal"), roof=("gable", "Tar", "Brick"), x0=X0, board="PaintTeal", load="mail"),
    "most": dict(title="МГЛИЦКИЙ МОСТ", deck=("plank", "Tar", "Boulder"), posts=("iron", "BlackMetal"), roof=("shed", "Tar", "PaintCream"), x0=SHORT, board="PaintTeal", load="sea"),
}


# ---------------------------------------------------------------------------
# Перрон
# ---------------------------------------------------------------------------
def edge(m, kind, mat):
    """Лицевая стена перрона к пути и торцы."""
    rng = m.rng
    for y, s in ((270, 1), (-220, -1)):
        x = X0
        while x < X1 - 5:
            if kind == "Boulder":
                w = min(rng.uniform(70, 130), X1 - x)
                for z, h in ((20, 34), (62, 30)):
                    m.blob("Stone" if rng.random() < 0.7 else "WetStone", (x + w / 2, y - s * 20, z), (w * 0.56, 30, h), 7, 4, 0.16)
                x += w
            elif kind == "Log":
                w = min(400.0, X1 - x)
                for z in (14, 43, 72):
                    m.tube("Timber", (x + 2, y - s * 16, z), (x + w - 2, y - s * 16, z), 15, 15, 8, "FreshWood")
                m.tube("Timber", (x + 8, y - s * 4, -40), (x + 8, y - s * 4, 96), 15, 14, 8, "FreshWood")
                x += w
            else:
                w = min(rng.uniform(120, 190), X1 - x)
                m.box(mat, (x + w / 2, y - s * 16, 24), (w - 3, 34, 60))
                m.box(mat, (x + w / 2, y - s * 15, 74), (w - 3, 32, 36))
                x += w


def platform(style):
    """88 x 4,9 м, верх 110 см, со стороны посёлка две ступени."""
    top, mat, side = STYLES[style]["deck"]
    m = Mesh(400 + sum(map(ord, style)))
    wall = mat if top == "slab" else "Stone"
    m.box(wall, ((X0 + X1) / 2, 25, 48), (X1 - X0 - 6, 470, 98))
    edge(m, side, wall)
    tread = mat if top == "slab" else ("FreshWood" if mat != "FreshWood" else "Timber")
    for k in range(44):
        x = X0 + 100 + k * 200
        m.box(wall, (x, -247, 34), (197, 55, 70))
        m.box(tread, (x, -247, 71), (197, 56, 5))
        m.box(wall, (x, -302, 15), (197, 55, 34))
        m.box(tread, (x, -302, 34.5), (197, 56, 5))
    if top == "plank":
        for k in range(146):
            m.box(mat if k % 5 else "FreshWood", (X0 + 30 + k * 60.3, 25, 104.5), (57.5, 488, 11))
    else:
        for k in range(59):
            for j in range(4):
                shift = 30 if j % 2 and 0 < k < 58 else 0
                m.box(mat if (k + j) % 7 else "Stone", (X0 + 75 + k * 149.1 + shift, -159 + j * 122.5, 103.5 + m.rng.uniform(-0.6, 0.6)), (146, 119.5, 12))
    m.box("Brass" if style == "posad" else "PaintCream", ((X0 + X1) / 2, 228, 110.6), (X1 - X0 - 10, 8, 0.8))
    benches(m, style)
    LOADS[STYLES[style]["load"]](m)
    return m


def benches(m, style):
    wood = {"posad": "Lime", "harbour": "PaintTeal", "south": "PaintGreen", "castle": "Tar"}.get(style, "FreshWood")
    for x in (-7300, -6400, -5100, -4300, -3000, -2200):
        if style in ("west", "castle") and x < -5000:
            continue
        for s in (-1, 1):
            m.box("BlackMetal", (x + s * 85, -170, 132), (6, 46, 44))
            m.box("BlackMetal", (x + s * 85, -192, 172), (6, 6, 50))
        for k in range(3):
            m.box(wood, (x, -186 + k * 15, 156), (210, 12, 5))
            m.box(wood, (x, -194, 166 + k * 14), (210, 5, 11))


def put(m, fn, x, y=-150.0, yaw=90.0, z=110.0):
    """Вещь из набора мебели: её лицо (X) смотрит на путь."""
    part = Mesh(m.rng.randrange(10 ** 6))
    fn(part)
    kit.merge(m, part, (x, y, z), yaw)


def logs(m, x, n=5, r=15.0, length=420.0):
    for row in range(3):
        for k in range(n - row):
            y, z = -190 + (k + row / 2.0) * r * 1.8, 110 + r + row * r * 1.6
            m.tube("Timber", (x - length / 2, y, z), (x + length / 2, y, z), r, r * 0.92, 7, "FreshWood")


def casks(m, x, n):
    for k in range(n):
        bf.cask(m, x + (k % 4) * 78, -165 + (k // 4) * 74, 110)


def load_forest(m):
    logs(m, -7850)
    put(m, bf.f_crates, -5900)
    put(m, bf.f_rope, -3600)
    casks(m, -6950, 3)


def load_tar(m):
    for x in (-7900, -6850, -3700):
        casks(m, x, 4)
    logs(m, -5700, 4)


def load_mail(m):
    for x in (-7700, -5800, -3600):
        put(m, bf.f_crates, x)
    put(m, bf.f_sacks, -6850)
    put(m, bf.f_sacks, -3350)
    for k in range(4):                                      # чемоданы
        m.box(("PaintRust", "Leather", "PaintTeal", "Leather")[k], (-2650 + (k % 2) * 66, -165, 124 + (k // 2) * 27), (62, 40, 26), 6 * k)


def load_army(m):
    for x in (-7900, -7700, -5900):
        put(m, bf.f_crates, x)
    put(m, bf.f_weapons, -3600, -185)
    put(m, bf.f_weapons, -6850, -185)
    for x in (-5550, -2750):                                # мешки с песком
        for row in range(3):
            for k in range(6 - row):
                m.blob("Canvas", (x + (k + row / 2.0) * 58, -175, 124 + row * 23), (33, 24, 14), 7, 4, 0.08)


def load_spore(m):
    for x in (-7800, -6850, -3500):                         # корзины с грибами под сеткой
        for k in range(4):
            bx, by = x + (k % 2) * 92, -175 + (k // 2) * 78
            m.tube("Canvas", (bx, by, 110), (bx, by, 150), 30, 38, 10)
            for j in range(5):
                a = 1.26 * j
                m.blob("Cap" if j % 2 else "Gill", (bx + 17 * math.cos(a), by + 17 * math.sin(a), 156), (14, 14, 9), 7, 4, 0.1)
            kit.ring(m, "Brass", (bx, by, 152), 38, 2.5, 12)
    put(m, bf.f_jars, -5700, -190)


def load_sea(m):
    for x in (-7900, -5900, -3700):
        put(m, bf.f_crates, x)
    for x in (-6900, -2800):                                # рыбные бочки и бухты каната
        casks(m, x, 3)
        for k in range(4):
            kit.ring(m, "Canvas", (x + 280, -160, 115 + k * 9), 34 - k, 5, 14)
    for k in range(5):                                      # верши
        x, z = -5650 + (k % 3) * 74, 132 + (k // 3) * 44
        m.tube("GreyWood", (x, -170, z), (x + 60, -170, z), 22, 22, 8)
        kit.ring(m, "BlackMetal", (x + 30, -170, z), 23, 2, 10, "x")


def cage(m, x, y, z, s=60.0):
    """Латунная клетка с ячейкой Жилы: сток живой руды."""
    for dz in (0, s):
        m.box("Brass", (x, y, z + dz), (s, s, 4))
    for k in range(5):
        t = -s / 2 + s * k / 4
        for a, b in ((t, -s / 2), (t, s / 2), (-s / 2, t), (s / 2, t)):
            m.box("Brass", (x + a, y + b, z + s / 2), (2.5, 2.5, s))
    m.blob("Flesh", (x, y, z + s * 0.42), (s * 0.3, s * 0.3, s * 0.36), 8, 5, 0.2)
    m.blob("Vein", (x, y, z + s * 0.46), (s * 0.2, s * 0.31, s * 0.2), 6, 4, 0.3)


def load_expedition(m):
    for x in (-7900, -5800):
        put(m, bf.f_crates, x)
    for x in (-6850, -3650):
        for k in range(5):
            cage(m, x + (k % 3) * 72, -165, 112 + (k // 3) * 66)
    put(m, bf.f_rope, -2650)


def load_toll(m):
    put(m, bf.f_sacks, -7700)
    put(m, bf.f_sacks, -5900)
    put(m, bf.f_scales, -3600, -120)
    for k in range(3):                                      # доски с рисунками для неграмотных: мешок, бык, телега
        x = -5400 + k * 160
        m.box("Timber", (x, -200, 190), (8, 8, 160))
        m.box("Paper", (x, -192, 232), (96, 5, 74))
        if k == 0:
            m.blob("Canvas", (x, -188, 226), (20, 4, 24), 8, 5, 0.05)
        elif k == 1:
            m.blob("Leather", (x, -188, 234), (28, 4, 14), 8, 5, 0.05)
            for dx in (-18, -8, 8, 18):
                m.box("Leather", (x + dx, -188, 217), (5, 4, 22))
        else:
            m.box("Timber", (x, -188, 238), (56, 4, 14))
            for dx in (-16, 16):
                kit.ring(m, "Coal", (x + dx, -187, 223), 11, 2, 12, "y")


def load_candle(m):
    for x in (-7800, -6850, -5750, -3600, -2650):           # свечные лотки
        m.box("Timber", (x, -165, 150), (220, 70, 80))
        m.box("RedCloth", (x, -165, 192), (232, 80, 4))
        for k in range(22):
            a, b, h = x - 100 + (k % 11) * 20, -183 + (k // 11) * 34, m.rng.uniform(14, 40)
            m.tube("Paper", (a, b, 194), (a, b, 194 + h), 4.5, 4, 6)
            if k % 2:
                m.tube("Glow", (a, b, 194 + h), (a, b, 205 + h), 3.5, 0.5, 5)


LOADS = {"forest": load_forest, "tar": load_tar, "mail": load_mail, "army": load_army, "spore": load_spore, "sea": load_sea,
         "expedition": load_expedition, "toll": load_toll, "candle": load_candle}


# ---------------------------------------------------------------------------
# Навес
# ---------------------------------------------------------------------------
def post(m, kind, mat, x):
    if kind == "iron":                                      # литая колонна с кронштейнами
        m.tube(mat, (x, -198, 108), (x, -198, 150), 22, 17, 10)
        m.tube(mat, (x, -198, 150), (x, -198, 520), 10, 8, 10)
        for z in (210, 430):
            m.tube("Brass", (x, -198, z), (x, -198, z + 10), 14, 14, 10)
        for s in (-1, 1):
            arc = [(x + s * 130 * math.sin(a), 400 + 125 * (1 - math.cos(a))) for a in (0, 0.5, 1.0, 1.5)]
            for (xa, za), (xb, zb) in zip(arc, arc[1:]):
                m.tube(mat, (xa, -198, za), (xb, -198, zb), 5, 5, 5)
    elif kind == "log":
        m.tube(mat, (x, -198, 100), (x, -198, 530), 18, 15, 9, "FreshWood")
        for s in (-1, 1):
            m.tube(mat, (x, -198, 400), (x + s * 120, -198, 526), 9, 8, 6)
    elif kind == "stone":
        for k in range(7):
            m.box(mat if k % 3 else "WetStone", (x, -192, 140 + k * 60), (66 + m.rng.uniform(-5, 5), 58 + m.rng.uniform(-4, 4), 58))
    elif kind == "bent":                                    # гнутые трубы, как грибные ножки
        arc = [(x, -198 + 26 * math.sin(3.1 * t), 108 + 420 * t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        for k, (a, b) in enumerate(zip(arc, arc[1:])):
            m.tube(mat, a, b, 13 - 1.5 * k, 11.5 - 1.5 * k, 8)
        m.tube("Flesh", (x + 14, -200, 100), (x + 9, -186, 330), 7, 3, 6)
        m.tube("Vein", (x + 18, -192, 120), (x + 14, -180, 300), 2, 1.2, 4)
    if kind != "arcade":
        m.tube(mat if kind != "stone" else "Tar", (x, -188, 390), (x, -40, 530), 8, 8, 6)


def arcade(m, mat, xs, step):
    """Белые арки вдоль задней стороны, как в торговых рядах Капища."""
    for x in xs:
        m.tube(mat, (x, -198, 108), (x, -198, 146), 30, 24, 10)
        m.tube(mat, (x, -198, 146), (x, -198, 350), 17, 15, 12)
        m.box(mat, (x, -198, 360), (54, 50, 22))
        m.tube("Brass", (x, -198, 342), (x, -198, 350), 20, 20, 12)
    for a, b in zip(xs, xs[1:]):
        c, r, n = (a + b) / 2, (b - a) / 2 - 22, 10
        pts = [(c - r * math.cos(math.pi * k / n), 370 + 130 * math.sin(math.pi * k / n)) for k in range(n + 1)]
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            for y, inner in ((-212, 900), (-184, -900)):
                m.face(mat, [(xa, y, za), (xb, y, zb), (xb, y, 536), (xa, y, 536)], ((xa + xb) / 2, y + inner, 450), 0.9)
            m.face(mat, [(xa, -212, za), (xb, -212, zb), (xb, -184, zb), (xa, -184, za)], (c, -198, 900), 0.7)
        for x in (a + 11, b - 11):
            m.box(mat, (x, -198, 452), (24, 28, 168))
        kit.lantern(m, c, -150, 400, 60)


def board(m, title, mat, cx, y, z, f, w=1030.0, posts=False):
    m.box(mat, (cx, y - f * 6, z), (w - 20, 8, 124))
    for dx in (-w / 2 + 5, w / 2 - 5):
        m.box("Brass", (cx + dx, y - f * 5, z), (12, 12, 134))
    for dz in (-66, 66):
        m.box("Brass", (cx, y - f * 5, z + dz), (w, 12, 10))
    kit.sign(m, title, (cx, y, z), min(76, (w - 60) * 7 / (6 * len(title) - 1)), f, "PaintCream" if mat == "RedCloth" else "Brass")
    if posts:
        for dx in (-w / 2 + 60, w / 2 - 60):
            m.box("Timber", (cx + dx, y - f * 14, z / 2 + 80), (16, 16, z - 60))


def slopes(m, s, kind, rmat, trim, beam, x0, x1, xs):
    """gable: два ската; shed: один скат от посёлка к пути."""
    lx, mid = x1 - x0, (x0 + x1) / 2
    count = int(lx // 99)
    cell = lx / count
    for q in ((-1, 1) if kind == "gable" else (0,)):
        slope, rise, cy, cz, yaw = (250.0, 110.0, q * 125.0, 601.0, 90 * q) if q else (530.0, 130.0, 5.0, 612.0, 90)
        ln, deg = math.hypot(slope, rise), math.degrees(math.atan2(rise, slope))
        for k in range(count):
            x = x0 + (k + 0.5) * cell
            m.box(rmat, (x, cy, cz + m.rng.uniform(-1.5, 1.5)), (ln, cell - 3, 9), yaw, -deg)
            if s.get("needles") and m.rng.random() < 0.45:
                m.box("Needles", (x, cy, cz + 7), (ln * m.rng.uniform(0.2, 0.5), cell - 8, 5), yaw, -deg)
            if trim != "FreshWood" and q >= 0:
                m.box(trim, (x, 262, 534), (cell * 0.42, 4, 38))
    if kind == "gable":
        m.box(rmat, (mid, 0, 662), (lx + 30, 28, 16))
    else:
        for x in xs:
            m.box(beam, (x, -198, 600), (14, 14, 130))
    if s.get("crest"):                                      # золотой гребень на чёрной кровле Капища
        for k in range(int(lx // 60)):
            x = x0 + 30 + k * 60
            m.tube("Brass", (x, 0, 670), (x, 0, 708), 7, 1, 6)
            m.blob("Brass", (x + 30, 0, 682), (9, 5, 9), 8, 4, 0.02)
        m.box("Brass", (mid, 0, 672), (lx + 30, 10, 6))


def vault(m, rmat, x0, x1):
    """Медный свод в гнутых рёбрах."""
    kit.arch_roof(m, rmat, x0, x1, 255, 545, 130)
    for k in range(int((x1 - x0) // 150)):
        x = x0 + 75 + k * 150
        for a in range(8):
            p, q = math.pi * a / 8, math.pi * (a + 1) / 8
            m.tube("Brass" if k % 3 == 0 else "BlackMetal", (x, -256 * math.cos(p), 553 + 130 * math.sin(p)), (x, -256 * math.cos(q), 553 + 130 * math.sin(q)), 6, 6, 5)
    for k in range(int((x1 - x0) // 48)):
        m.box("PaintCream", (x0 + 24 + k * 48, 262, 528), (26, 4, 34 if k % 2 else 22))


def sieve(m, x0, x1):
    """Войлочные шляпки над людьми, дальше латунное сито от спор."""
    felt = x1 - 3300
    kit.arch_roof(m, "GreyWood", felt, x1, 238, 535, 104)
    for k in range(int((x1 - felt) // 62)):
        for j in range(9):
            a = math.pi * (j + 0.5 + (k % 2) * 0.4) / 9.6
            m.blob("Felt" if (j * 3 + k) % 4 else "Cap", (felt + 31 + k * 62, -245 * math.cos(a), 545 + 118 * math.sin(a)), (41, 38, 13), 7, 4, 0.12)
    for k in range(int((felt - x0) // 36)):
        m.tube("Brass", (x0 + k * 36, -240, 562), (x0 + k * 36, 250, 548), 1.8, 1.8, 4)
    for j in range(15):
        m.tube("Brass", (x0, -240 + j * 35, 562 - j), (felt, -240 + j * 35, 562 - j), 1.8, 1.8, 4)
    for y in (-242, 252):
        m.tube("Patina", (x0, y, 556), (felt, y, 556), 7, 7, 6)


def awning(m, beam, xs):
    """Вощёная парусина экспедиции, провисает между опорами."""
    for n, (a, b) in enumerate(zip(xs, xs[1:])):
        for k in range(6):
            t0, t1 = k / 6, (k + 1) / 6
            xa, xb, da, db = a + (b - a) * t0, a + (b - a) * t1, 208 * t0 * (1 - t0), 208 * t1 * (1 - t1)
            for low, inner in ((0, -900), (3, 900)):
                m.face("Canvas" if n % 2 else "PaintCream", [(xa, -245, 648 - da - low), (xb, -245, 648 - db - low), (xb, 250, 560 - db * 0.5 - low), (xa, 250, 560 - da * 0.5 - low)],
                       ((xa + xb) / 2, 0, 600 + inner), 0.6 if low else 0.85)
    for x in xs:
        m.tube(beam, (x, -198, 520), (x, -240, 655), 9, 8, 6)
        m.tube(beam, (x, -243, 652), (x, 250, 562), 8, 7, 6)
        m.tube("Canvas", (x, -243, 650), (x, -330, 112), 1.6, 1.6, 4)


def canopy(style):
    """Низ ферм 520, конёк до 680. Над путём открыто: вагоны выше навеса."""
    s = STYLES[style]
    m = Mesh(500 + sum(map(ord, style)))
    (kind, pmat), (roof, rmat, trim), x0, x1 = s["posts"], s["roof"], s["x0"] + 100, 400.0
    n = round((x1 - 100 - x0) / (600.0 if kind == "arcade" else 900.0))
    step = (x1 - 150 - x0) / n
    xs, lx, mid = [x0 + 100 + k * step for k in range(n + 1)], x1 - x0, (x0 + x1) / 2
    beam = {"stone": "Tar", "arcade": "Lime"}.get(kind, pmat)
    for x in xs:
        post(m, kind, pmat, x)
        m.box(beam, (x, 10, 536), (16, 450, 20))
    if kind == "arcade":
        arcade(m, pmat, xs, step)
    m.box(beam, (mid, -198, 530), (lx, 18, 24))
    m.box(beam, (mid, 222, 530), (lx, 14, 20))
    if roof in ("gable", "shed"):
        slopes(m, s, roof, rmat, trim, beam, x0, x1, xs)
    elif roof == "arch":
        vault(m, rmat, x0, x1)
    elif roof == "sieve":
        sieve(m, x0, x1)
    else:
        awning(m, beam, xs)
    # Фонари висят там, где у актора свет; вне навеса стоят столбы с рожком.
    for x in (-7400, -5600, -4100, -2600, -1300, 0):
        if x > x0 + 60:
            kit.lantern(m, x, -20, 440, 60)
        elif x in (-7400, -5600):
            m.tube("BlackMetal", (x, -200, 108), (x, -200, 520), 11, 8, 8)
            m.tube("BlackMetal", (x, -200, 515), (x, -20, 530), 6, 5, 6)
            kit.lantern(m, x, -20, 470, 34)
    for y, f in ((-266, -1), (268, 1)):
        board(m, s["title"], s["board"], -700, y, 612, f)
        if x0 < -5600:
            board(m, s["title"], s["board"], -5000, y, 612, f)
    if x0 >= -5600:                                         # у короткого навеса вторая вывеска на столбах
        board(m, s["title"], s["board"], -6500, -186, 330, 1, 760, True)
        board(m, s["title"], s["board"], -6500, -212, 330, -1, 760)
    clock(m)
    if style in ORNAMENT:
        ORNAMENT[style](m, x0, x1)
    return m


def clock(m):
    m.tube("Brass", (-1809, -20, 450), (-1791, -20, 450), 44, 44, 24)
    for s in (-1, 1):
        m.tube("Paper", (-1800 + s * 9, -20, 450), (-1800 + s * 10, -20, 450), 37, 37, 24)
        m.box("Coal", (-1800 + s * 11, -20, 461), (2, 4, 26))
        m.box("Coal", (-1800 + s * 11, -10, 450), (2, 20, 4))
    m.box("Steel", (-1800, -20, 510), (5, 5, 40))


def flag(m, x, y, z, w=90.0, h=200.0):
    """Стяг барона лицом вдоль Y: чёрный знак на алом."""
    m.box("Timber", (x, y, z + 6), (w + 24, 8, 8))
    m.box("RedCloth", (x, y, z - h / 2), (w, 3, h))
    for s in (-1, 1):
        m.face("RedCloth", [(x - w / 2, y, z - h), (x + w / 2, y, z - h), (x, y, z - h - 40)], (x, y - s * 50, z), 0.8)
        m.box("Coal", (x, y + s * 3, z - h * 0.45), (w * 0.2, 2, h * 0.5))
        m.box("Coal", (x, y + s * 3, z - h * 0.32), (w * 0.62, 2, h * 0.1))


def antlers(m, x, y, z, f):
    """Рога латунного оленя: знак бора."""
    for s in (-1, 1):
        b = (x + s * 34, y + f * 14, z + 26)
        m.tube("Brass", (x, y, z), b, 5, 4, 5)
        m.tube("Brass", b, (x + s * 46, y + f * 8, z + 66), 4, 1.5, 5)
        m.tube("Brass", b, (x + s * 64, y + f * 22, z + 40), 3.5, 1, 5)


def o_forest(m, x0, x1):
    for x in range(int(x0) + 500, int(x1), 1800):
        antlers(m, x, 268, 560, 1)


def o_castle(m, x0, x1):
    for x in (-2900, -1900, 200):
        flag(m, x, -160, 505, 80, 150)


def o_border(m, x0, x1):
    for k in range(int((x1 - x0) // 220)):                  # полосатый брус заставы вдоль края
        m.box("PaintCream" if k % 2 else "RedCloth", (x0 + 110 + k * 220, 266, 556), (216, 8, 18))


def o_meadow(m, x0, x1):
    bf.seal(m, (-2350, -266, 600), 56)
    for x in range(int(x0) + 300, int(x1), 900):
        kit.lantern(m, x, 200, 420, 80)


def o_posad(m, x0, x1):
    for x in (-3400, -6700):
        bf.seal(m, (x, 268, 606), 62)
        bf.seal(m, (x, -266, 606), 62)


def o_harbour(m, x0, x1):
    for x in (x0 - 4, x1 + 4):                              # веер в торце свода
        for k in range(1, 8):
            a = math.pi * k / 8
            m.tube("Brass", (x, 0, 548), (x, -240 * math.cos(a), 548 + 124 * math.sin(a)), 4, 4, 5)


ORNAMENT = {"home": o_forest, "west": o_forest, "castle": o_castle, "border": o_border, "meadow": o_meadow, "posad": o_posad, "harbour": o_harbour}


# ---------------------------------------------------------------------------
# Украшения вокзалов. Оси модели: фасад на +X, длина вдоль Y; top: верх стен, peak: конёк
# ---------------------------------------------------------------------------
def facing_x(m, at, fn, *args):
    """Деталь, собранная лицом вдоль Y, повёрнутая лицом на +X."""
    part = Mesh(4)
    fn(part, *args)
    kit.merge(m, part, at, -90)


def banner_x(m, x, y, z):
    facing_x(m, (x, y, z), flag, 0, 0, 0, 110, 230)


def d_home(m, b, top, peak):
    """Два щипца над фасадом и башенка с часами."""
    for y in (-900, 900):
        em.roof(m, 620, 560, top - 20, 320, 40, "Tar", (260, y, 0))
        em.pane(m, 575, y, top + 70, "x", 1, 80, 90)
    m.box("PaintCream", (0, 0, peak + 60), (230, 230, 260))
    for s in (-1, 1):
        for q in (-1, 1):
            m.box("Timber", (s * 115, q * 115, peak + 60), (20, 20, 270))
        m.tube("Brass", (s * 116, 0, peak + 80), (s * 124, 0, peak + 80), 78, 78, 24)
        m.tube("Paper", (s * 124, 0, peak + 80), (s * 126, 0, peak + 80), 66, 66, 24)
        m.box("Coal", (s * 128, 0, peak + 102), (3, 6, 46))
        m.box("Coal", (s * 128, 17, peak + 80), (3, 36, 6))
    m.tube("Tar", (0, 0, peak + 188), (0, 0, peak + 440), 190, 6, 4)
    m.tube("Brass", (0, 0, peak + 430), (0, 0, peak + 520), 5, 2, 6)
    facing_x(m, (530, 0, top - 60), antlers, 0, 0, 0, 1)


def coal_shed(m, b, top=0, peak=0):
    """Угольный навес у торца."""
    y = -(b.w / 2 + 170)
    for x in (-380, 380):
        m.box("Timber", (x, -(b.w / 2 + 310), 110), (20, 20, 260))
    m.box("Timber", (0, y, 258), (860, 350, 12))
    m.box("Timber", (-390, y, 100), (14, 300, 240))
    for _ in range(26):
        m.blob("Coal", (m.rng.uniform(-330, 250), y + m.rng.uniform(-100, 100), m.rng.uniform(10, 60)), (60, 55, 40), 6, 4, 0.3)


def d_forest(m, b, top, peak):
    coal_shed(m, b)
    for y in (330, -700):
        facing_x(m, (560, y, top - 70), antlers, 0, 0, 0, 1)
    y = b.w / 2 + 20                                        # Жила в латунных хомутах по углу
    for k in range(3):
        kit.ring(m, "Brass", (505, y, 70 + 90 * k), 30 - 4 * k, 6, 12)
    m.tube("Flesh", (505, y, DEEP), (505, y, 330), 22, 6, 8)
    m.tube("Vein", (528, y, 0), (512, y, 300), 4, 2, 5)


def d_border(m, b, top, peak):
    """Сторожевая надстройка на коньке и стяги."""
    for x, y in ((-140, -140), (140, -140), (140, 140), (-140, 140)):
        m.tube("Timber", (x, y, top), (x, y, peak + 330), 13, 12, 7)
    m.box("Timber", (0, 0, peak + 60), (330, 330, 14))
    for s in (-1, 1):
        m.box("Timber", (s * 158, 0, peak + 115), (10, 330, 100))
        m.box("Timber", (0, s * 158, peak + 115), (330, 10, 100))
    m.tube("GreyWood", (0, 0, peak + 325), (0, 0, peak + 520), 270, 8, 4)
    m.tube("Brass", (0, 0, peak + 240), (0, 0, peak + 300), 40, 22, 12)
    for y in (-420, 420):
        banner_x(m, 545, y, top - 60)


def d_border_small(m, b, top, peak):
    banner_x(m, 545, 420, top - 30)
    banner_x(m, 545, -420, top - 30)


def d_ford(m, b, top, peak):
    """Свод из войлочных шляпок вместо скатов, латунная сетка на окнах, бидоны у стены."""
    half, rise, n = 560.0, 330.0, 12
    for k in range(int((b.w + 100) // 88)):
        for j in range(15):
            a = math.pi * (j + 0.5 + (k % 2) * 0.4) / 15.6
            m.blob("Felt" if (j * 3 + k) % 4 else "Cap", (-half * math.cos(a), -b.w / 2 - 20 + k * 88, top + 12 + rise * math.sin(a)), (60, 56, 22), 7, 4, 0.14)
    arc = [(-half * math.cos(math.pi * k / n), top + rise * math.sin(math.pi * k / n)) for k in range(n + 1)]
    for (xa, za), (xb, zb) in zip(arc, arc[1:]):
        m.face("GreyWood", [(xa, -b.w / 2 - 50, za), (xa, b.w / 2 + 50, za), (xb, b.w / 2 + 50, zb), (xb, -b.w / 2 - 50, zb)], (0, 0, top - 200))
    for s in (-1, 1):
        m.face("GreyWood", [(x, s * (b.w / 2 + 20), z) for x, z in arc], (0, 0, top))
        m.tube("Brass", (0, s * (b.w / 2 + 18), top + 150), (0, s * (b.w / 2 + 32), top + 150), 70, 70, 16)
    for w in (w for w in b.floors[0].walls if w.side):
        for h in (h for h in w.holes if h[0] == "window"):
            x, y = b.local(*w.point(h[1], w.side * 30))
            along = w.axis == "h"                           # после поворота такая стена идёт вдоль Y
            for k in range(-3, 4):
                m.box("Brass", (x + (0 if along else k * 14), y + (k * 14 if along else 0), bm.FLOOR + 150), (3, 3, 130))
            for k in range(8):
                m.box("Brass", (x, y, bm.FLOOR + 92 + k * 17), (3, 94, 3) if along else (94, 3, 3))
    for k in range(3):
        m.tube("Patina", (560, -330 - k * 60, 0), (560, -330 - k * 60, 62), 24, 24, 10)
        m.tube("Patina", (560, -330 - k * 60, 62), (560, -330 - k * 60, 82), 24, 13, 10)


def d_harbour(m, b, top, peak):
    """Пилястры, фронтон с круглым окном, медный фонарь на крыше."""
    for x in (-505, 505):
        for y in (-b.w / 2, -b.w / 6, b.w / 6, b.w / 2):
            m.box("Ashlar", (x, y, top / 2), (54, 70, top + 20))
            m.box("Ashlar", (x, y, top + 10), (76, 92, 24))
    for s in (-1, 1):                                       # межэтажный карниз
        m.box("Ashlar", (s * 522, 0, bm.FLOOR + 402), (24, b.w + 60, 26))
        m.box("Ashlar", (0, s * (b.w / 2 + 22), bm.FLOOR + 402), (1060, 24, 26))
    tri = [(-420, top), (420, top), (0, top + 400)]
    m.face("Ashlar", [(560, y, z) for y, z in tri], (0, 0, top + 100), 0.9)
    m.box("Ashlar", (530, 0, top + 6), (80, 880, 24))
    for s in (-1, 1):
        m.face("Patina", [(590, s * 450, top - 10), (590, 0, top + 420), (0, 0, top + 420), (0, s * 450, top - 10)], (300, 0, top - 400), 0.85)
    m.tube("Stone", (556, 0, top + 165), (572, 0, top + 165), 92, 92, 22)
    m.tube("Glow", (572, 0, top + 165), (575, 0, top + 165), 74, 74, 22)
    for k in range(4):
        a = math.pi * k / 4
        c, s = 74 * math.cos(a), 74 * math.sin(a)
        m.tube("BlackMetal", (577, -c, top + 165 - s), (577, c, top + 165 + s), 3, 3, 4)
    m.tube("Ashlar", (0, 0, peak - 60), (0, 0, peak + 50), 130, 120, 8)
    for k in range(8):
        a = math.pi * k / 4
        m.tube("Patina", (95 * math.cos(a), 95 * math.sin(a), peak + 50), (95 * math.cos(a), 95 * math.sin(a), peak + 220), 9, 9, 6)
    m.tube("Glow", (0, 0, peak + 60), (0, 0, peak + 200), 40, 40, 8)
    m.tube("Patina", (0, 0, peak + 220), (0, 0, peak + 330), 132, 60, 12)
    m.tube("Patina", (0, 0, peak + 330), (0, 0, peak + 470), 60, 4, 12)


def d_meadow(m, b, top, peak):
    """Большая Печать, фонари на стене, клетки с ячейками."""
    facing_x(m, (552, -900, bm.FLOOR + 590), bf.seal, (0, 0, 0), 120)
    for y in (200, 520, 840, 1160, 1480):
        kit.lantern(m, 566, y, bm.FLOOR + 480, 26)
        m.box("BlackMetal", (545, y, bm.FLOOR + 530), (46, 5, 5))
    for k in range(4):
        cage(m, 570, 1100 + k * 76, 4, 66)


def d_castle(m, b, top, peak):
    for y in (-860, 860):
        banner_x(m, 545, y, top - 30)
    for s in (-1, 1):                                       # контрфорсы из валунов
        for x in (-470, 470):
            for k in range(5):
                m.blob("WetStone", (x, s * (b.w / 2 + 34 - 5 * k), 20 + k * 62), (74 - 6 * k, 70 - 7 * k, 42), 7, 4, 0.14)


def d_posad(m, b, top, peak):
    """Золотой гребень на чёрной кровле, Печать, огни у фасада."""
    for k in range(int(b.w // 60)):
        y = -b.w / 2 + 30 + k * 60
        m.tube("Brass", (0, y, peak + 14), (0, y, peak + 62), 8, 1, 6)
    m.box("Brass", (0, 0, peak + 18), (12, b.w + 60, 8))
    facing_x(m, (552, 0, bm.FLOOR + 620), bf.seal, (0, 0, 0), 130)
    for y in (-b.w / 2 + 120, b.w / 2 - 120):
        m.tube("Brass", (610, y, 0), (610, y, 110), 12, 9, 8)
        m.tube("Brass", (610, y, 110), (610, y, 140), 18, 46, 12)
        m.tube("Fire", (610, y, 138), (610, y, 190), 34, 4, 7)


def d_pomor(m, b, top, peak):
    """Ступенчатые кирпичные щипцы, белёные пояса, торфяная труба, у большого вокзала башенка с часами."""
    for s in (-1, 1):
        y, n = s * (b.w / 2 + 16), 6
        for k in range(n):
            w = 1060 * (1 - k / n)
            m.box("Brick", (0, y, top + (peak + 60 - top) * (k + 0.5) / n), (w, 44, (peak + 60 - top) / n + 2))
            for q in (-1, 1):
                m.box("Stone", (q * (w / 2 - 30), y, top + (peak + 60 - top) * (k + 1) / n + 6), (80, 56, 12))
        m.box("Lime", (s * 512, 0, top - 24), (20, b.w + 40, 26))
        m.box("Lime", (0, s * (b.w / 2 + 14), top - 24), (1040, 20, 26))
    m.box("Brick", (-220, b.w * 0.28, peak + 60), (110, 110, 420))
    m.box("Stone", (-220, b.w * 0.28, peak + 276), (136, 136, 22))
    if b.w > 3000:
        m.box("Brick", (330, 0, (top + peak) / 2 + 130), (330, 330, peak - top + 500))
        z = peak + 290
        for a, yaw in (((500, 0), 0), ((330, 170), 90), ((330, -170), 90)):
            p, q = ((a[0] - 6, a[1]), (a[0] + 6, a[1])) if yaw == 0 else ((a[0], a[1] * 0.96), (a[0], a[1] * 1.04))
            m.tube("Brass", (*p, z), (*q, z), 98, 98, 24)
            m.tube("Glow", (*p, z), (q[0] + (3 if yaw == 0 else 0), q[1] * (1 if yaw == 0 else 1.02), z), 82, 82, 24)
        m.tube("Tar", (330, 0, peak + 400), (330, 0, peak + 760), 260, 8, 4)
        m.tube("Brass", (330, 0, peak + 750), (330, 0, peak + 860), 5, 2, 6)


bm.DECO.update({"st-pomor": d_pomor, "st-pomor_small": d_pomor})
bm.DECO.update({"st-home": d_home, "st-west": d_forest, "st-north_east": d_forest, "st-south": coal_shed, "st-border": d_border, "st-border_small": d_border_small,
                "st-ford": d_ford, "st-harbour": d_harbour, "st-meadow": d_meadow, "st-castle": d_castle, "st-posad": d_posad})


# ---------------------------------------------------------------------------
# Двор станции
# ---------------------------------------------------------------------------
def vein_clamps(m, x, y, h):
    """Жила у воды: её держат латунные хомуты (docs/23 §1)."""
    m.tube("Flesh", (x, y, DEEP), (x, y, h), 24, 9, 8)
    m.tube("Vein", (x + 24, y, 0), (x + 12, y, h - 20), 4, 2, 5)
    for k in range(3):
        kit.ring(m, "Brass", (x, y, 40 + k * h / 3.5), 28 - k * 5, 5, 12)
    for k in range(6):
        a = 1.05 * k
        m.tube("Flesh", (x, y, 20), (x + 190 * math.cos(a), y + 190 * math.sin(a), -16), 13, 4, 6)


def water_tower(kind):
    """Водокачка: бак на брусьях, на каменной или белёной башне."""
    m, z = Mesh(601 + len(kind)), 620.0
    if kind == "wood":
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.tube("Timber", (sx * 220, sy * 220, DEEP), (sx * 165, sy * 165, z), 17, 15, 8)
        for s in (-1, 1):
            for a, b in ((60, 320), (340, 600)):
                for d in (-1, 1):
                    m.tube("Timber", (s * 200, d * 200, a), (s * 185, -d * 185, b), 8, 8, 6)
                    m.tube("Timber", (d * 200, s * 200, a), (-d * 185, s * 185, b), 8, 8, 6)
        tank, hoop, cap = "FreshWood", "BlackMetal", "Timber"
    else:
        wall, tank, hoop, cap = ("Stone", "Tar", "Brass", "Tar") if kind == "stone" else ("Lime", "Timber", "Brass", "Coal")
        for k in range(10):
            r = 235 - 5 * k
            m.tube(wall if k % 4 else "Stone", (0, 0, DEEP if k == 0 else z * k / 10), (0, 0, z * (k + 1) / 10 + 1), r + m.rng.uniform(-3, 3), r + m.rng.uniform(-5, 2), 14)
        m.box("Timber", (228, 0, 105), (24, 110, 210))
        for a in (0.0, 1.57, 3.14, 4.71):
            m.box("Glow", (205 * math.cos(a), 205 * math.sin(a), 420), (14, 46, 84), math.degrees(a))
    m.tube("Timber", (0, 0, z), (0, 0, z + 26), 270, 270, 16)
    for k in range(22):
        a = 2 * math.pi * k / 22
        m.box(tank if k % 4 else "Timber", (226 * math.cos(a), 226 * math.sin(a), z + 160), (20, 66, 270), math.degrees(a))
    m.tube("Timber", (0, 0, z + 20), (0, 0, z + 280), 214, 214, 16)
    for dz in (60, 160, 260):
        kit.ring(m, hoop, (0, 0, z + dz), 238, 6, 22)
    m.tube(cap, (0, 0, z + 296), (0, 0, z + 470), 286, 10, 14)
    m.tube("Brass", (0, 0, z + 460), (0, 0, z + 540), 7, 2, 6)
    m.tube("BlackMetal", (0, 0, 0), (0, 0, z + 20), 22, 22, 10)
    for k in range(int((z + 250) // 34)):                   # лестница к люку
        m.box("BlackMetal", (262, 150, 20 + k * 34), (4, 46, 4))
    for s in (-1, 1):
        m.box("BlackMetal", (262, 150 + s * 24, (z + 270) / 2), (5, 5, z + 270))
    vein_clamps(m, -150, 300, 210)
    return m


def signal_box():
    """Сигнальная будка: каменный низ, остеклённая комната с рычагами, лестница."""
    m = Mesh(611)
    m.box("Stone", (0, 0, (DEEP + 250) / 2), (420, 560, 250 - DEEP))
    for _ in range(40):
        m.box("Stone", (m.rng.choice((-211, 211)), m.rng.uniform(-240, 240), m.rng.uniform(20, 230)), (10, 70, 30))
    m.box("Timber", (0, 0, 258), (480, 620, 20))
    for x in (-205, 205):
        for k in range(6):
            m.box("Timber", (x, -270 + k * 108, 400), (16, 16, 270))
        m.box("PaintGreen", (x, 0, 305), (12, 540, 80))
        for k in range(5):
            m.box("Glow", (x, -216 + k * 108, 425), (5, 90, 140))
            m.box("PaintCream", (x * 1.01, -216 + k * 108, 425), (8, 4, 150))
    for y in (-270, 270):
        m.box("PaintGreen", (0, y, 305), (400, 12, 80))
        for k in range(3):
            m.box("Timber", (-100 + k * 100, y, 400), (14, 16, 270))
        m.box("Glow", (0, y, 425), (380, 5, 140))
    em.roof(m, 560, 440, 535, 190, 46, "Tar", yaw=90)
    for k in range(9):
        m.tube("Steel", (150, -190 + k * 46, 268), (172, -190 + k * 46, 395), 4, 4, 6)
    for k in range(12):
        m.box("FreshWood", (-150, 320 + k * 26, 248 - k * 21), (100, 28, 6))
    for x in (-198, -102):
        m.tube("Timber", (x, 310, 240), (x, 630, -10), 5, 5, 6)
    m.box("Brick", (60, -130, 780), (50, 50, 200))
    board(m, "ПОСТ", "PaintGreen", 0, -330, 305, -1, 260)
    return m


def turntable():
    """Паровозный круг, 22 м: каменная яма, настил на ферме, вымбовки."""
    m, r = Mesh(612), 1000.0
    for k in range(48):
        a = 2 * math.pi * k / 48
        m.box("Stone", (r * math.cos(a), r * math.sin(a), 2), (64, 134, 60), math.degrees(a))
    m.tube("Coal", (0, 0, -40), (0, 0, 3), r - 20, r - 20, 40)
    kit.ring(m, "Steel", (0, 0, 8), r - 120, 6, 40)
    a = Mesh(5)
    for s in (-1, 1):
        a.box("BlackMetal", (0, s * 170, 24), (2 * r - 80, 18, 44))
        a.box("Steel", (0, s * 130, 52), (2 * r - 74, 12, 10))
        a.box("BlackMetal", (0, s * 215, 95), (2 * r - 300, 5, 5))
        for k in range(12):
            a.box("BlackMetal", (-825 + 150 * k, s * 215, 70), (6, 6, 60))
        a.box("Timber", (s * (r - 130), s * 330, 70), (14, 330, 14))
    for k in range(int((2 * r - 80) // 42)):
        a.box("Timber", (-r + 60 + k * 42, 0, 43), (38, 440, 9))
    a.tube("Brass", (0, 0, 46), (0, 0, 56), 50, 46, 16)
    kit.merge(m, a)
    for d in (0, 180):                                      # путь к депо и к магистрали
        s = Mesh(6)
        for k in range(4):
            s.box("Timber", (r + 50 + k * 62, 0, 26), (30, 360, 14))
        for q in (-1, 1):
            s.box("Steel", (r + 130, q * 130, 39), (250, 12, 12))
        kit.merge(m, s, yaw=d)
    return m


def engine_shed():
    """Депо на два стойла: валун, ворота, дымники."""
    m, lx, ly, h = Mesh(613), 1500.0, 1300.0, 620.0
    for s in (-1, 1):
        m.box("Stone", (0, s * ly / 2, (DEEP + h) / 2), (lx, 50, h - DEEP))
        for k in range(4):
            em.pane(m, -540 + k * 360, s * (ly / 2 + 26), 330, "y", s, 90, 170)
    m.box("Stone", (-lx / 2, 0, (DEEP + h) / 2), (50, ly, h - DEEP))
    for y, w in ((-ly / 2 + 60, 120), (0, 160), (ly / 2 - 60, 120)):
        m.box("Stone", (lx / 2, y, (DEEP + h) / 2), (60, w, h - DEEP))
    m.box("Stone", (lx / 2, 0, h - 40), (60, ly, 80))
    for s in (-1, 1):
        c = s * 305
        m.box("Timber", (lx / 2 - 6, c, h - 92), (40, 450, 26))
        for q in (-1, 1):
            m.box("PaintGreen", (lx / 2 + 120, c + q * 232, 255), (200, 10, 500))
            for z in (90, 420):
                m.box("BlackMetal", (lx / 2 + 120, c + q * 239, z), (200, 6, 14))
            m.box("Steel", (60, c + q * 130, 8), (lx, 12, 12))
        for k in range(20):
            m.box("Timber", (-680 + k * 72, c, 0), (34, 340, 10))
        for x in (-300, 300):
            m.tube("BlackMetal", (x, c, h + 120), (x, c, h + 620), 34, 30, 10)
            m.tube("BlackMetal", (x, c, h + 640), (x, c, h + 690), 60, 20, 10)
    em.roof(m, lx, ly, h, 440, 50, "Tar")
    return m


def hand_crane():
    m = Mesh(614)
    m.box("Stone", (0, 0, -20), (220, 220, 80))
    for s in (-1, 1):
        m.box("BlackMetal", (0, s * 34, 190), (30, 12, 340))
    m.tube("BlackMetal", (0, -60, 120), (0, 60, 120), 20, 20, 10)
    kit.ring(m, "Brass", (0, 66, 120), 46, 4, 16, "y")
    m.tube("Timber", (20, 0, 330), (420, 0, 470), 15, 12, 8)
    m.tube("Timber", (10, 0, 90), (300, 0, 420), 13, 11, 8)
    m.tube("BlackMetal", (0, 0, 350), (410, 0, 478), 4, 4, 5)
    m.tube("Steel", (412, 0, 465), (412, 0, 190), 2.5, 2.5, 5)
    m.tube("BlackMetal", (412, 0, 190), (412, 0, 160), 12, 16, 8)
    for s in (-1, 1):
        m.tube("BlackMetal", (412, 0, 165), (412 + s * 50, 0, 110), 6, 5, 5)
        m.tube("BlackMetal", (412 + s * 50, 0, 110), (412 + s * 22, 0, 70), 5, 2, 5)
    return m


def log_ramp():
    """Погрузочная рампа: настил с уклоном и штабель брёвен."""
    m = Mesh(615)
    for k in range(24):
        m.box("FreshWood" if k % 4 == 0 else "Timber", (-480 + k * 40, -90, 52 + k * 2.3), (37, 360, 10))
    for y in (-250, 70):
        for k in range(5):
            m.tube("Timber", (-470 + k * 225, y, DEEP), (-470 + k * 225, y, 46 + k * 13), 15, 14, 8)
        m.tube("Timber", (-490, y, 38), (470, y, 92), 13, 13, 8)
    for row in range(4):
        for k in range(6 - row):
            y, z = 130 + (k + row / 2.0) * 44, 22 + row * 38
            m.tube("Timber", (-400, y, z), (400, y, z), 23, 21, 9, "FreshWood")
    for x in (-300, 300):
        for y in (102, 380):
            m.tube("Timber", (x, y, DEEP), (x, y, 150), 11, 10, 7)
    return m


def spore_sieve():
    """Споровое сито: латунная сетка на рамах, под ней бачок и решётка для обуви. Лицо на +Y."""
    m = Mesh(616)
    for k in range(5):
        x = -400 + k * 200
        m.tube("Patina", (x, 0, DEEP), (x, 0, 330), 9, 8, 8)
        m.tube("Patina", (x, 0, 330), (x, 150, 400), 8, 6, 7)
        m.blob("Cap", (x, 0, 338), (26, 26, 14), 9, 5, 0.06)
    for z in (30, 180, 325):
        m.tube("Patina", (-400, 0, z), (400, 0, z), 6, 6, 6)
    for k in range(40):
        m.box("Brass", (-390 + k * 20, 0, 178), (1.8, 1.8, 290))
    for k in range(15):
        m.box("Brass", (0, 0, 40 + k * 20), (800, 1.8, 1.8))
    for k in range(20):
        m.box("Brass", (0, k * 7.5, 330 + k * 3.5), (800, 1.6, 1.6))
    m.tube("Brass", (300, 70, 0), (300, 70, 90), 34, 34, 14)
    m.tube("Brass", (300, 70, 90), (300, 70, 130), 34, 8, 14)
    m.tube("Brass", (300, 70, 128), (200, 60, 190), 4, 4, 6)
    for k in range(12):
        m.box("BlackMetal", (-160 + k * 22, 90, 6), (8, 130, 8))
    return m


def steam_tractor():
    """Паровой тягач экспедиции."""
    m = Mesh(617)
    m.tube("BlackMetal", (-60, 0, 150), (270, 0, 150), 52, 50, 16)
    for x in (0, 90, 180, 262):
        kit.ring(m, "Brass", (x, 0, 150), 53, 3.5, 18, "x")
    m.tube("BlackMetal", (235, 0, 195), (235, 0, 330), 17, 15, 12)
    m.tube("Brass", (235, 0, 330), (235, 0, 352), 18, 27, 12)
    m.tube("Brass", (110, 0, 198), (110, 0, 232), 20, 14, 12)
    m.box("BlackMetal", (-110, 0, 150), (110, 110, 130))
    m.box("Timber", (-215, 0, 96), (170, 160, 10))
    for s in (-1, 1):
        m.box("PaintGreen", (-215, s * 80, 130), (170, 8, 64))
        for x in (-290, -70, 60):
            m.box("BlackMetal", (x, s * 84, 230), (6, 6, 200))
        for x, r, w in ((-110, 96, 40), (225, 58, 26)):
            part = Mesh(7)
            kit.wheel(part, 0, s * 92, s * (92 + w), 0, r, 10)
            kit.merge(m, part, (x, 0, r))
    m.tube("BlackMetal", (-110, -100, 96), (-110, 100, 96), 8, 8, 8)
    m.tube("BlackMetal", (225, -92, 58), (225, 92, 58), 7, 7, 8)
    m.box("Canvas", (-115, 0, 335), (390, 190, 8))
    kit.ring(m, "Brass", (-190, 0, 210), 26, 3, 14, "x")
    for k in range(8):
        m.blob("Coal", (-250 + m.rng.uniform(-25, 25), m.rng.uniform(-50, 50), 110), (22, 22, 16), 6, 4, 0.3)
    kit.lantern(m, 290, 0, 215, 6)
    return m


def toll_booth():
    """Будка пошлины: окно с весами, полосатый столб, стяг барона."""
    m = Mesh(618)
    m.box("Stone", (0, 0, (DEEP + 90) / 2), (230, 270, 90 - DEEP))
    m.box("Tar", (0, 0, 200), (214, 254, 230))
    for s in (-1, 1):
        for q in (-1, 1):
            m.box("Timber", (s * 108, q * 128, 200), (18, 18, 236))
    m.box("Glow", (109, 0, 220), (6, 130, 92))
    for k in range(5):
        m.box("BlackMetal", (114, -52 + k * 26, 220), (4, 4, 92))
    m.box("FreshWood", (134, 0, 168), (56, 160, 8))
    m.tube("Brass", (136, 0, 172), (136, 0, 222), 3, 3, 6)
    m.box("Brass", (136, 0, 220), (4, 70, 4))
    for s in (-1, 1):
        m.tube("Brass", (136, s * 33, 188), (136, s * 33, 194), 5, 14, 10)
    m.tube("Tar", (0, 0, 316), (0, 0, 470), 220, 10, 4)
    for k in range(7):
        m.tube("PaintCream" if k % 2 else "RedCloth", (190, 190, DEEP if k == 0 else k * 42), (190, 190, (k + 1) * 42), 12, 12, 10)
    banner_x(m, 124, -190, 360)
    m.tube("Timber", (112, -190, DEEP), (112, -190, 380), 9, 8, 7)
    return m


def picto_board():
    """Доска для неграмотных: поезд, хлеб, лазарет, ночлег, Жила (docs/23 §4)."""
    m = Mesh(619)
    for y in (-150, 150):
        m.tube("Timber", (0, y, DEEP), (0, y, 270), 11, 10, 8)
    m.box("Tar", (0, 0, 175), (12, 330, 170))
    em.roof(m, 360, 70, 268, 34, 16, "Timber", yaw=90)
    for k in range(5):
        y, z = -124 + (k % 3) * 124 + (62 if k > 2 else 0), 215 - (k // 3) * 78
        m.box("Paper", (8, y, z), (5, 84, 64))
        if k == 0:
            m.box("Coal", (12, y, z - 4), (4, 56, 18))
            m.box("Coal", (12, y + 18, z + 12), (4, 10, 18))
        elif k == 1:
            m.blob("FurLight", (12, y, z), (4, 26, 15), 8, 5, 0.05)
        elif k == 2:
            m.blob("RedCloth", (12, y, z), (4, 14, 18), 8, 5, 0.05)
        elif k == 3:
            m.box("Coal", (12, y, z - 8), (4, 56, 8))
            m.box("Coal", (12, y - 24, z + 4), (4, 8, 26))
        else:
            m.tube("Vein", (12, y - 22, z - 20), (12, y + 18, z + 22), 5, 2, 5)
    return m


YARD = {"SM_West_WaterTowerWood": (lambda: water_tower("wood"), "complex"), "SM_West_WaterTowerStone": (lambda: water_tower("stone"), "complex"),
        "SM_West_WaterTowerWhite": (lambda: water_tower("white"), "complex"), "SM_West_SignalBox": (signal_box, "complex"), "SM_West_Turntable": (turntable, "complex"),
        "SM_West_EngineShed": (engine_shed, "complex"), "SM_West_HandCrane": (hand_crane, "complex"), "SM_West_LogRamp": (log_ramp, "complex"),
        "SM_West_SporeSieve": (spore_sieve, "complex"), "SM_West_SteamTractor": (steam_tractor, "complex"), "SM_West_TollBooth": (toll_booth, "complex"),
        "SM_West_PictoBoard": (picto_board, "complex")}


def name(style):
    return "".join(w.title() for w in style.split("_"))


KIT = {}
for _s in STYLES:
    KIT["SM_Kit_Platform" + name(_s)] = (lambda s=_s: platform(s), "none")
    KIT["SM_Kit_Canopy" + name(_s)] = (lambda s=_s: canopy(s), "none")
