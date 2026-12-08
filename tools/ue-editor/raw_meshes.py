"""Точки добычи сырья провинций (AHoeHarvestPoint, docs/41 §6.10). Запускается из build_west_settlements.py.

У каждого сырья две модели с общим началом на земле: SM_Kit_Raw<Вид> стоит всегда, SM_Kit_Raw<Вид>Full видна, пока есть что брать.
"""
import math

import build_kit_meshes as kit
import dress_borpassazh_level as base
import west_meshes as wm

Mesh = base.Mesh


def polar(r, deg, z):
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a), z)


def basket(m, x, y, r=26, h=30, mat="Wattle"):
    m.tube(mat, (x, y, -2), (x, y, h), r * 0.8, r, 10)
    kit.ring(m, "FreshWood", (x, y, h), r, 2.6, 10)


def pick(m, x, y, deg, lean=20):
    """Кирка, прислонённая к породе."""
    top = (x + lean, y, 96)
    m.tube("FreshWood", (x, y, 0), top, 2.6, 2.4, 6)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    for k in (-1, 1):
        m.tube("Steel", top, (top[0] + k * 34 * c, top[1] + k * 34 * s, 86), 4, 1, 5)


def outcrop(m, size, stones, mat="Stone"):
    for x, y, s in stones:
        m.blob(mat, (x * size, y * size, s * size * 0.38), (s * size, s * size * 0.86, s * size * 0.8), 8, 5, 0.2)


ROCKS = ((0, 0, 1.0), (0.85, 0.35, 0.62), (-0.75, 0.5, 0.7), (-0.2, -0.85, 0.66), (0.7, -0.6, 0.45))


def studs(m, mat, size, n, r, long=1.6, seed=0):
    """Гнёзда породы на выходе: кристаллы или самородки."""
    for k in range(n):
        x, y, s = ROCKS[(k + seed) % len(ROCKS)]
        a, up = k * 137.5, 0.5 + 0.5 * ((k * 7) % 10) / 10.0
        d = s * size * 0.9
        p = (x * size + d * 0.7 * math.cos(math.radians(a)), y * size + d * 0.7 * math.sin(math.radians(a)), s * size * (0.35 + 0.55 * up))
        q = (p[0] + r * long * math.cos(math.radians(a)), p[1] + r * long * math.sin(math.radians(a)), p[2] + r * long * up)
        m.tube(mat, p, q, r, r * 0.35, 5)


# --- Пепельный бор и тайга ---------------------------------------------------
def resin():
    """Подсочная лиственница: снятая кора, усы надрезов, берестяной туес."""
    m = base.larch(901, 1750, 34, 11, 0.36, (420,))
    for z in (95, 120, 145, 170, 195):
        for s in (-1, 1):
            m.box("FreshWood", (34, s * 8.5, z + 4), (4, 18, 5), s * 14, 0)
    m.box("FreshWood", (33, 0, 140), (5, 5, 130))
    m.box("Steel", (40, 0, 72), (16, 12, 2))
    m.tube("Wattle", (46, 0, 44), (46, 0, 70), 11, 12, 10)
    return m


def resin_full():
    m = Mesh(902)
    m.tube("Glow", (46, 0, 66), (46, 0, 72), 10.5, 10.5, 10)
    for z, y in ((170, 3), (138, -4), (112, 2), (90, 0)):
        m.blob("Cap", (37, y, z), (4, 4.5, 8), 6, 4, 0.1)
    return m


def log_base(bark):
    m = Mesh(903)
    for x in (-150, 150):
        m.tube(bark, (x, -95, 12), (x, 95, 12), 14, 13, 7, "FreshWood")
    m.tube(bark, (215, 130, -20), (215, 130, 46), 38, 34, 9, "FreshWood")        # чурбан с колуном
    m.tube("FreshWood", (215, 130, 50), (170, 112, 112), 2.6, 2.4, 6)
    m.box("Steel", (214, 130, 54), (9, 24, 17), 20)
    return m


def log_full(bark, bent):
    m = Mesh(904)
    for k, (y, z) in enumerate(((-50, 52), (4, 52), (56, 52), (-24, 98), (30, 98))):
        s = m.rng.uniform(-20, 20)
        if bent:
            m.tube(bark, (-230 + s, y, z), (20 + s, y, z + 6), 29, 26, 8, "FreshWood")
            m.tube(bark, (20 + s, y, z + 6), (215 + s, y + 10, z + 44), 26, 19, 8, "FreshWood")
        else:
            m.tube(bark, (-240 + s, y, z), (240 + s, y, z), 27, 24, 8, "FreshWood")
    return m


def live_ore():
    m = Mesh(905)
    outcrop(m, 95, ROCKS)
    for k in range(5):
        a = 72 * k + 20
        m.tube("Flesh", polar(165, a, -10), polar(88, a + 18, 34), 9, 12, 6)
        m.tube("Flesh", polar(88, a + 18, 34), polar(40, a + 40, 84), 12, 7, 6)
    pick(m, 128, -60, 70)
    return m


def live_ore_full():
    m = Mesh(906)
    studs(m, "Brass", 95, 10, 12)
    studs(m, "Vein", 95, 9, 6, 2.6, 2)
    return m


# --- Вода ---------------------------------------------------------------------
def fish():
    """Вешала с сетью, кадка и корзина."""
    m = Mesh(907)
    for s in (-1, 1):
        m.tube("GreyWood", (-190 * 1.0, s * 0 - 0, -30) if s < 0 else (190, 0, -30), (-190, 0, 205) if s < 0 else (190, 0, 205), 7, 6, 7)
    m.tube("GreyWood", (-205, 0, 198), (205, 0, 198), 5, 5, 6)
    for k in range(15):                                     # сеть: нити крест-накрест, провисает
        x = -182 + 26 * k
        m.tube("Wattle", (x, 0, 196), (x + 13 * (-1) ** k, 24 * math.sin(math.pi * (x + 190) / 380), 42), 1.1, 1.1, 3)
    for z in (74, 106, 138, 168):
        prev = None
        for k in range(9):
            x = -182 + 45.5 * k
            q = (x, 22 * math.sin(math.pi * (x + 190) / 380) * (196 - z) / 150.0, z - 10 * math.sin(math.pi * k / 8))
            if prev:
                m.tube("Wattle", prev, q, 1.1, 1.1, 3)
            prev = q
    for k in range(8):
        m.blob("FreshWood", (-160 + 46 * k, 20 * math.sin(math.pi * (k + 0.7) / 8.3), 40), (6, 6, 6), 6, 4, 0)
    m.tube("CabWood", (70, 72, -2), (70, 72, 50), 36, 40, 12, "Water")
    kit.ring(m, "Steel", (70, 72, 36), 39, 2, 12)
    basket(m, -50, 74, 32, 30)
    return m


def fish_full():
    m = Mesh(908)

    def one(x, y, z, deg, mat="Steel", up=0.0):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        a, b = (x - 16 * c, y - 16 * s, z - 16 * up), (x + 8 * c, y + 8 * s, z + 8 * up)
        m.tube(mat, a, (x, y, z), 2.2, 6.5, 6)
        m.tube(mat, (x, y, z), (b[0] + 10 * c, b[1] + 10 * s, b[2] + 10 * up), 6.5, 2.0, 6)
        m.tube(mat, (a[0] - 8 * c, a[1] - 8 * s, a[2] - 8 * up), a, 6, 1.5, 4)
    for k in range(9):
        one(-50 + 15 * math.cos(k * 2.4), 74 + 15 * math.sin(k * 2.4), 31 + 4 * (k % 3), 47 * k)
    for k in range(7):
        one(-150 + 48 * k, 14, 78 + 30 * (k % 3), 90, "Patina" if k % 3 == 0 else "Steel", -1.2)
    return m


# --- Лиловая Прибрежь -----------------------------------------------------------
def salt():
    """Соляной чек 4,4 м: доски, рассол, грабли."""
    m = Mesh(909)
    for s in (-1, 1):
        m.box("GreyWood", (0, s * 214, 4), (444, 12, 26))
        m.box("GreyWood", (s * 214, 0, 4), (12, 444, 26))
        for t in (-1, 0, 1):
            m.tube("GreyWood", (t * 205, s * 224, -30), (t * 205, s * 224, 30), 6, 5, 6)
    m.box("WetStone", (0, 0, -4), (420, 420, 12))
    m.box("Water", (0, 0, 3), (420, 420, 4))
    m.tube("FreshWood", (150, 232, 6), (40, 236, 150), 2.5, 2.5, 6)
    m.box("FreshWood", (38, 236, 152), (70, 7, 14), 20)
    return m


def salt_full():
    m = Mesh(910)
    for x, y, r in ((-110, -110, 62), (40, -120, 54), (130, 20, 60), (-20, 30, 66), (-140, 90, 52), (60, 140, 48)):
        m.tube("Lime", (x, y, 2), (x, y, r * 0.62), r, r * 0.16, 11)
    for k in range(26):
        m.blob("Lime", (m.rng.uniform(-195, 195), m.rng.uniform(-195, 195), 5), (m.rng.uniform(8, 22), m.rng.uniform(8, 20), 3), 6, 3, 0.3)
    return m


def hive():
    """Колода на ножках под берестяной крышей, у летка вереск."""
    m = Mesh(911)
    for x in (-24, 24):
        for y in (-24, 24):
            m.tube("GreyWood", (x, y, -25), (x * 0.9, y * 0.9, 34), 5, 5, 6)
    m.box("GreyWood", (0, 0, 35), (72, 72, 6))
    m.tube("OakBark", (0, 0, 38), (0, 0, 128), 34, 31, 12)
    kit.ring(m, "Brass", (0, 0, 60), 34, 2, 14)
    kit.ring(m, "Brass", (0, 0, 108), 33, 2, 14)
    m.tube("Wattle", (0, 0, 126), (0, 0, 164), 52, 6, 14)
    m.box("Coal", (33, 0, 72), (4, 22, 6))
    m.box("FreshWood", (40, 0, 64), (18, 30, 3))
    for k in range(5):
        kit.merge(m, wm.heather(912 + k, 16, 1), polar(66 + 8 * (k % 2), 70 * k + 60, 0))
    return m


def hive_full():
    m = Mesh(913)
    m.box("FreshWood", (46, 24, 36), (40, 30, 5))
    for k in range(3):                                      # рамки с сотами у колоды
        m.box("FreshWood", (36 + 10 * k, 24, 56), (4, 30, 36))
        m.box("Glow" if k == 2 else "Cap", (36.5 + 10 * k, 24, 56), (5, 24, 28))
    for k in range(12):
        m.blob("Coal", (42 + m.rng.uniform(0, 46), m.rng.uniform(-32, 24), m.rng.uniform(58, 130)), (1.6, 1.2, 1.2), 4, 3, 0)
    return m


def spore():
    """Споровик: грибница по камням и ножки."""
    m = Mesh(914)
    outcrop(m, 46, ROCKS, "WetStone")
    for k, (r, a, h) in enumerate(((0, 0, 150), (58, 40, 100), (62, 165, 118), (54, 285, 84))):
        x, y, _ = polar(r, a, 0)
        m.tube("Gill", (x, y, -10), (x, y, h), h * 0.12, h * 0.08, 8)
        wm.cap(m, x, y, h * 0.94, h * 0.48, h * 0.26, 11)
    return m


def spore_full():
    m = Mesh(915)
    for r, a, h in ((0, 0, 150), (58, 40, 100), (62, 165, 118), (54, 285, 84)):
        x, y, _ = polar(r, a, 0)
        for k in range(3):
            px, py, _ = polar(h * 0.26, 120 * k + a, 0)
            m.tube("Gill", (x + px, y + py, h * 0.96), (x + px, y + py, h * 0.74), 1.2, 1.2, 4)
            m.blob("Glow" if k else "Vein", (x + px, y + py, h * 0.68), (h * 0.07, h * 0.07, h * 0.085), 8, 5, 0.06)
    return m


# --- Засевье, Угольный Край ---------------------------------------------------------
def wool():
    """Козлы стригаля, ножницы, корзина."""
    m = Mesh(916)
    for x in (-110, 110):
        for s in (-1, 1):
            m.tube("GreyWood", (x, s * 44, -10), (x, s * 4, 104), 5, 4.5, 6)
    m.tube("GreyWood", (-135, 0, 103), (135, 0, 103), 6.5, 6.5, 8)
    m.tube("GreyWood", (-112, 0, 46), (112, 0, 46), 4, 4, 6)
    basket(m, 60, 66, 36, 38)
    m.tube("OakBark", (-90, 78, -10), (-90, 78, 40), 24, 22, 9, "FreshWood")
    for s in (-1, 1):
        m.box("Steel", (-84, 78 + s * 4, 43), (30, 4, 2), s * 9)
    kit.ring(m, "Steel", (-104, 78, 43), 6, 1.6, 8)
    return m


def wool_full():
    m = Mesh(917)
    for k in range(4):
        x = -90 + 60 * k
        for s in (-1, 1):
            m.blob("Lime", (x, s * 13, 86), (29, 9, 34), 8, 5, 0.22)
        m.blob("Lime", (x, 0, 110), (29, 16, 9), 8, 4, 0.2)
    for k in range(6):
        m.blob("Lime", (60 + 18 * math.cos(k * 1.1), 66 + 18 * math.sin(k * 1.1), 42), (17, 16, 13), 7, 4, 0.25)
    return m


def hay():
    """Острога с жердями для сушки, вилы."""
    m = Mesh(918)
    m.tube("GreyWood", (0, 0, -40), (0, 0, 290), 7, 5, 7)
    for k in range(4):
        m.tube("GreyWood", polar(120, 90 * k + 45, -5), (0, 0, 215), 5, 4, 6)
    for a in (45, 135):
        m.tube("GreyWood", polar(78, a, 76), polar(78, a + 180, 76), 3.5, 3.5, 6)
    m.tube("FreshWood", (126, 24, -4), (96, 10, 130), 2.5, 2.5, 6)
    for s in (-1, 0, 1):
        m.tube("Steel", (96, 10 + s * 7, 130), (90, 8 + s * 8, 162), 1.4, 0.7, 4)
    for k in range(20):
        x, y, _ = polar(m.rng.uniform(70, 150), m.rng.uniform(0, 360), 0)
        m.box("Meadow", (x, y, 1.5), (m.rng.uniform(16, 40), 2.2, 1.4), m.rng.uniform(0, 180))
    return m


def hay_full():
    m = Mesh(919)
    for z, r, h in ((50, 108, 56), (112, 92, 52), (166, 70, 48), (212, 44, 42)):
        m.blob("Felt", (0, 0, z), (r, r, h), 12, 5, 0.12)
    for k in range(90):
        a, f = m.rng.uniform(0, 360), m.rng.random()
        r, z = 112 - 72 * f, 24 + 200 * f
        p = polar(r, a, z)
        m.tube("Grass" if k % 2 else "FreshWood", p, polar(r + 14, a + m.rng.uniform(-9, 9), z - 22), 1.3, 0.6, 3)
    return m


# --- Горы и дюны ----------------------------------------------------------------------
def seam(rock, seed):
    """Забой: уступ породы, крепь, кирка и лоток."""
    m = Mesh(seed)
    for k in range(7):
        m.blob(rock, (-70 + m.rng.uniform(-20, 20), -135 + 45 * k, 62 + 16 * math.sin(k * 1.7)), (72, 40, 84 + 14 * (k % 3)), 8, 5, 0.18)
    for y in (-118, 118):
        m.tube("Timber", (2, y, -20), (-6, y, 168), 10, 9, 7, "FreshWood")
    m.tube("Timber", (-4, -140, 172), (-4, 140, 172), 10, 10, 7, "FreshWood")
    pick(m, 62, 76, 80, -30)
    m.box("GreyWood", (74, -50, 14), (62, 96, 5))
    for s in (-1, 1):
        m.box("GreyWood", (74 + s * 31, -50, 22), (5, 96, 20))
        m.box("GreyWood", (74, -50 + s * 48, 22), (62, 5, 20))
    return m


def seam_full(mat, spark, seed):
    m = Mesh(seed)
    for k in range(22):
        y, z = -120 + 11.4 * k, 30 + (k * 53) % 104
        m.blob(mat, (-12 + m.rng.uniform(-9, 7), y, z), (m.rng.uniform(13, 22), m.rng.uniform(13, 22), m.rng.uniform(10, 17)), 6, 4, 0.3)
        if spark and k % 2:
            m.blob(spark, (2 + m.rng.uniform(-3, 5), y + 5, z + 3), (7, 8, 6), 5, 3, 0.3)
    for k in range(14):
        m.blob(mat, (74 + m.rng.uniform(-22, 22), -50 + m.rng.uniform(-38, 38), 24 + 5 * (k % 3)), (13, 12, 10), 6, 4, 0.3)
    return m


def dead_ore():
    """Пласт тлен-металла в песке: ржавые плиты торчат веером."""
    m = Mesh(924)
    outcrop(m, 70, ROCKS, "Felt")
    for k in range(7):
        a = -60 + 20 * k
        m.box("PaintRust", polar(34 + 7 * (k % 3), a, 44 + 14 * (k % 2)), (14, 62, 130 + 22 * (k % 3)), a, 14)
    pick(m, 116, 40, 60, -24)
    return m


def dead_ore_full():
    m = Mesh(925)
    for k in range(9):
        a = -70 + 17 * k
        p, q = polar(52, a, 56 + 17 * (k % 3)), polar(84, a + 6, 92 + 24 * (k % 3))
        m.tube("BlackMetal", p, q, 13, 4, 5)
    for k in range(8):
        m.blob("BlackMetal", polar(96 + 9 * (k % 3), 24 + 15 * k, 8), (13, 11, 10), 5, 4, 0.3)
    return m


def craft_post():
    """Столб промысла: знак артели виден с дороги."""
    m = Mesh(926)
    m.tube("Stone", (0, 0, -60), (0, 0, 26), 40, 32, 9)
    m.tube("Timber", (0, 0, 10), (0, 0, 560), 13, 10, 8)
    m.tube("Timber", (0, -8, 500), (0, 128, 500), 6, 5, 6)
    m.tube("Timber", (0, 4, 420), (0, 84, 494), 4, 4, 6)
    m.tube("Brass", (-4, 78, 430), (4, 78, 430), 46, 46, 20)
    for s in (-1, 1):
        kit.ring(m, "Patina", (s * 5, 78, 430), 42, 3.5, 20, "x")
        for k in range(6):                                  # колесо Державы
            a = math.pi * k / 6
            m.box("Coal", (s * 5, 78 + 0, 430), (2, 5, 70), 0, 0) if k == 0 else m.tube(
                "Coal", (s * 5, 78 - 34 * math.sin(a), 430 - 34 * math.cos(a)), (s * 5, 78 + 34 * math.sin(a), 430 + 34 * math.cos(a)), 2, 2, 4)
    for y in (54, 102):
        m.tube("BlackMetal", (0, y, 500), (0, y, 466), 1.6, 1.6, 4)
    m.box("RedCloth", (0, -32, 440), (2, 44, 150))
    m.tube("Timber", (0, -58, 516), (0, 0, 516), 4, 4, 6)
    kit.lantern(m, 0, 118, 496, 22)
    return m


PAIRS = {
    "LarchResin": (resin, resin_full),
    "LarchLog": (lambda: log_base("Bark"), lambda: log_full("Bark", False)),
    "LiveOre": (live_ore, live_ore_full),
    "Fish": (fish, fish_full),
    "SeaSalt": (salt, salt_full),
    "HeatherHoney": (hive, hive_full),
    "YardOak": (lambda: log_base("OakBark"), lambda: log_full("OakBark", True)),
    "SporeCore": (spore, spore_full),
    "Wool": (wool, wool_full),
    "PitCoal": (lambda: seam("Stone", 920), lambda: seam_full("Coal", None, 921)),
    "AditOre": (lambda: seam("WetStone", 922), lambda: seam_full("PaintRust", "Steel", 923)),
    "MeadowHay": (hay, hay_full),
    "DeadOre": (dead_ore, dead_ore_full),
}
KIT = {}
for _k, (_a, _b) in PAIRS.items():
    KIT["SM_Kit_Raw" + _k] = (_a, "none")
    KIT["SM_Kit_Raw%sFull" % _k] = (_b, "none")
WEST = {"SM_West_CraftPost": (craft_post, "box")}
