"""Модели Веерной Тайги: цеха и уступы Стуженя, канатка, галереи дюн, сирена, «Краб», вал песка (docs/41 §6.9, ref-57...65). Запускается из build_west_settlements.py."""
import math

import build_kit_meshes as kit
import ember_meshes as em
import settlements as st
import west_meshes as wm

Mesh, DEEP, polar, pane, roof = em.Mesh, em.DEEP, em.polar, em.pane, em.roof
DECK = st.DECK * 100.0                      # настил галерей над песком
RING, HALF_ANGLE = st.GALLERY_R * 100.0, math.pi / st.GALLERIES
RISE, RUN = st.TERRACE_RISE * 100.0, st.TERRACE_RUN * 100.0

wm.SURFACES.update({
    "DuneSand": ("MI_West_DuneSand", (0.330, 0.135, 0.050), 0.92, 0, 0),
    "AshGlass": ("MI_West_AshGlass", (0.045, 0.050, 0.055), 0.12, 0, 0),
})


def guild_hall():
    """Корпус Гильдии 12 x 30 м, вход на +X: кирпич, два ряда высоких окон, трубы, латунные стояки."""
    m = Mesh(601)
    lx, ly, h = 1160.0, 2960.0, 900.0
    m.box("Stone", (0, 0, (DEEP + 70) / 2), (lx + 40, ly + 40, 70 - DEEP))
    m.box("Brick", (0, 0, 70 + h / 2), (lx, ly, h))
    for s in (-1, 1):
        for k in range(11):
            y = -ly / 2 + 40 + k * (ly - 80) / 10
            m.box("Brick", (s * lx / 2, y, 70 + h / 2), (50, 76, h))
            if k < 10:
                for z, up in ((300, 190), (710, 210)):
                    if not (s > 0 and k in (4, 5) and z == 300):
                        pane(m, s * (lx / 2 + 2), y + (ly - 80) / 20, z, "x", s, 110, up, True)
        for z in (500, 70 + h - 20):
            m.box("Stone", (0, 0, z), (lx + 60, ly + 60, 30)) if s > 0 else None
        for k in range(3):
            pane(m, -340 + 340 * k, s * (ly / 2 + 2), 710, "y", s, 110, 210, True)
    roof(m, ly, lx, 70 + h, 430, 50, "Steel", yaw=90)
    for k in range(4):                                  # трубы с латунными кольцами
        y = -1050 + 700 * k
        m.box("Brick", (-250, y, 1450), (150, 150, 1000))
        for z in (1620, 1880):
            m.box("Brass", (-250, y, z), (164, 164, 22))
        m.box("Stone", (-250, y, 1960), (176, 176, 26))
    m.box("Timber", (lx / 2 + 10, 0, 215), (16, 300, 290))
    m.box("Brass", (lx / 2 + 20, 0, 215), (6, 12, 290))
    m.box("Stone", (lx / 2 + 70, 0, 20), (140, 420, 70))
    m.box("Stone", (lx / 2 + 160, 0, 0), (60, 420, 50))
    for s in (-1, 1):
        m.tube("Brass", (lx / 2 + 60, s * 1180, 40), (lx / 2 + 60, s * 1180, 940), 17, 17, 8)
        m.tube("Brass", (lx / 2 + 60, s * 1180, 940), (0, s * 1180, 1330), 17, 17, 8)
        kit.lantern(m, lx / 2 + 60, s * 220, 400, 40)
    for a, b in (((lx / 2 + 34, 0, 540), (30, 70, 240)), ((lx / 2 + 34, 0, 540), (30, 240, 70))):     # крест Жестянщиков
        m.box("Brass", a, b)
    return m


def terrace_stair():
    """Каменная лестница между уступами, вверх по +X: 7 м подъёма на 12 м."""
    m = Mesh(602)
    n = 28
    for k in range(n):
        z = (k + 1) * RISE / n
        m.box("Stone", (-RUN / 2 + (k + 0.5) * RUN / n, 0, z - 130), (RUN / n + 2, 560, 260))
    for s in (-1, 1):
        for k in range(7):
            x = -RUN / 2 + (k + 0.5) * RUN / 7
            m.box("Stone", (x, s * 310, (k + 1) * RISE / 7 - 120), (RUN / 7 + 2, 70, 420))
    return m


def funicular():
    """Фуникулёр между уступами, вверх по +X: рельсы на шпалах и кабина на полпути."""
    m = Mesh(603)
    deg, ln = math.degrees(math.atan2(RISE, RUN)), math.hypot(RISE, RUN)
    for s in (-1, 1):
        m.box("Steel", (0, s * 90, RISE / 2 + 45), (ln + 300, 14, 18), 0, deg)
        m.box("Timber", (0, s * 90, RISE / 2 + 22), (ln + 300, 34, 26), 0, deg)
    for k in range(14):
        f = (k + 0.5) / 14
        m.box("Timber", (-RUN / 2 + RUN * f, 0, RISE * f + 10), (30, 300, 22))
    z = RISE / 2 + 60
    for k in range(3):                                  # кабина уступами
        x, up = -170 + 170 * k, (k - 1) * 170 * RISE / RUN
        m.box("PaintRust", (x, 0, z + up + 100), (168, 230, 120))
        m.box("PaintCream", (x, 0, z + up + 270), (150, 210, 20))
        for s in (-1, 1):
            m.box("Glow", (x, s * 108, z + up + 205), (120, 6, 80))
            for e in (-75, 75):
                m.box("Timber", (x + e, s * 108, z + up + 210), (10, 12, 110))
        m.box("Brass", (x, 0, z + up + 284), (174, 240, 12))
    m.box("BlackMetal", (0, 0, z + 12), (520, 200, 30), 0, deg)
    m.tube("Steel", (-RUN / 2, 0, 40), (RUN / 2 + 100, 0, RISE + 70), 3, 3, 4)
    return m


def sea_chain():
    """Секция бона через фьорд, 12 м вдоль X: брёвна-поплавки и кованая цепь."""
    m = Mesh(604)
    for x in (-300, 300):
        m.tube("Bark", (x - 230, 0, 10), (x + 230, 0, 10), 46, 42, 9, "FreshWood")
        m.box("BlackMetal", (x, 0, 18), (30, 104, 104))
    for k in range(15):
        x = -560 + k * 80
        m.box("BlackMetal", (x, 0, 70 - (20 if k % 5 == 2 else 0)), (74, 26 if k % 2 else 12, 12 if k % 2 else 26))
    return m


def cable_station():
    """Станция канатки, трос уходит на +X: каменный низ, зал с колесом, перрон. Кабина стоит на +X у перрона."""
    m = Mesh(605)
    m.box("Stone", (0, 0, (DEEP * 2 + 40) / 2), (1300, 900, 40 - DEEP * 2))
    for s in (-1, 1):
        m.box("Brick", (-250, s * 425, 250), (800, 50, 420))
        for k in range(3):
            pane(m, -500 + 250 * k, s * 452, 270, "y", s, 90, 150, True)
        for x in (200, 600):
            m.box("Timber", (x, s * 425, 250), (34, 34, 420))
        m.box("Timber", (400, s * 425, 440), (440, 26, 34))
        kit.lantern(m, 590, s * 380, 400, 40)
    m.box("Brick", (-635, 0, 250), (50, 900, 420))
    roof(m, 1300, 900, 460, 420, 60, "Steel")
    kit.ring(m, "BlackMetal", (-250, 0, 385), 190, 16, 24)          # лежачее колесо троса
    for k in range(6):
        a = math.pi * k / 6
        m.box("Steel", (-250, 0, 385), (370, 16, 12), math.degrees(a))
    m.tube("Steel", (-250, 0, 40), (-250, 0, 420), 26, 22, 10)
    m.box("Brass", (-480, 0, 130), (200, 320, 180))                 # паровая машина
    m.tube("Brass", (-480, -240, 60), (-480, -240, 400), 46, 46, 12)
    m.box("Brick", (-500, 330, 800), (110, 110, 900))
    for s in (-1, 1):
        m.tube("Steel", (-250, s * 190, 385), (660, s * 190, 385), 4, 4, 5)
    return m


def cable_tower():
    """Опора канатки: решётчатая вышка 16 м, вершина в нуле, трос вдоль X, ноги уходят вниз на 39 м."""
    m = Mesh(606)
    low = -3900.0

    def half(z):
        return 70 - z * 0.10
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube("BlackMetal", (sx * half(low), sy * half(low), low), (sx * 70, sy * 70, 0), 16, 11, 6)
    for k in range(13):
        z0, z1 = -300.0 * k, -300.0 * (k + 1)
        a, b = half(z0), half(z1)
        for s in (-1, 1):
            m.tube("Steel", (-a, s * a, z0), (b, s * b, z1), 6, 6, 4)
            m.tube("Steel", (s * a, a, z0), (s * b, -b, z1), 6, 6, 4)
            m.box("Steel", (0, s * a, z0), (2 * a, 10, 12))
            m.box("Steel", (s * a, 0, z0), (10, 2 * a, 12))
    m.box("Timber", (0, 0, 20), (60, 560, 40))
    for s in (-1, 1):
        m.tube("Brass", (0, s * 190 - 12, 62), (0, s * 190 + 12, 62), 34, 34, 14)
        m.tube("Timber", (0, s * 250, 20), (0, s * 80, -160), 10, 10, 5)
    kit.lantern(m, 0, 0, -20, 30)
    return m


def cable_line():
    """Метр двух тросов вдоль X: при сборке растягивается на пролёт."""
    m = Mesh(607)
    for s in (-1, 1):
        m.box("BlackMetal", (50, s * 190, 0), (100, 7, 7))
    return m


def gallery(house):
    """Клин кольца галерей: настил на сваях, X наружу от карьера. house: сверху плоский дом у внешнего края."""
    def build():
        m = Mesh(608 + house)
        r0, r1, t = RING - 600, RING + 600, math.tan(HALF_ANGLE)

        def width(x):
            return (RING + x) * t
        for k in range(24):
            x = -575 + k * 50
            m.box("FreshWood" if k % 6 == 2 else "Timber", (x, 0, DECK - 6), (47, 2 * width(x) + 4, 12))
        for x in (-520, 0, 520):
            w = width(x)
            m.box("Timber", (x, 0, DECK - 32), (26, 2 * w, 40))
            for s in (-1, 1):
                m.tube("Timber", (x, s * (w - 60), -500), (x, s * (w - 60), DECK - 40), 20, 17, 8)
                m.tube("Timber", (x, s * (w - 60), DECK - 260), (x, s * (w - 200), DECK - 50), 9, 9, 5)
        for s in (-1, 1):
            m.tube("Timber", (-520, s * (width(-520) - 60), 60), (0, s * (width(0) - 60), DECK - 60), 9, 9, 5)
        w = width(-590)                                 # перила у карьера
        for y in (-w + 20, 0, w - 20):
            m.box("Timber", (-590, y, DECK + 50), (12, 12, 104))
        for z in (56, 100):
            m.box("Timber", (-590, 0, DECK + z), (8, 2 * w, 10))
        if house:
            x0, x1, hw = -120.0, 590.0, width(-120) - 50
            m.box("PaintCream", ((x0 + x1) / 2, 0, DECK + 150), (x1 - x0, 2 * hw, 300))
            m.box("Timber", ((x0 + x1) / 2, 0, DECK + 312), (x1 - x0 + 90, 2 * hw + 80, 24))
            m.box("DuneSand", ((x0 + x1) / 2, 0, DECK + 328), (x1 - x0 + 40, 2 * hw + 30, 12))
            for k in range(6):
                m.tube("Timber", (x0 - 60, -hw + 40 + k * (2 * hw - 80) / 5, DECK + 292), (x0 + 60, -hw + 40 + k * (2 * hw - 80) / 5, DECK + 292), 10, 10, 6)
            m.box("Timber", (x0 - 5, 0, DECK + 108), (12, 104, 212))
            for s in (-1, 1):
                pane(m, x0 - 4, s * hw * 0.62, DECK + 165, "x", -1, 70, 80)
                pane(m, x1 + 4, s * hw * 0.5, DECK + 165, "x", 1, 70, 80)
            m.tube("Brass", (x1 - 120, hw - 90, DECK + 320), (x1 - 120, hw - 90, DECK + 470), 15, 13, 8)
            m.box("RedCloth", (x0 - 64, -hw * 0.6, DECK + 258), (110, 130, 4), 0, 14)
        else:
            w = width(590)
            for y in (-w + 20, -130, 130, w - 20):
                m.box("Timber", (590, y, DECK + 50), (12, 12, 104))
            for s in (-1, 1):
                for z in (56, 100):
                    m.box("Timber", (590, s * (w + 130) / 2, DECK + z), (8, w - 130, 10))
        return m
    return build


def gallery_stair():
    """Лестница на галерею: верх у x = 0 на настиле, спуск по +X до песка."""
    m = Mesh(612)
    n, run = 22, DECK * 1.5
    for k in range(n):
        z = DECK * (1 - (k + 0.5) / n)
        m.box("FreshWood" if k % 5 == 1 else "Timber", ((k + 0.5) * run / n, 0, z), (run / n + 6, 240, 12))
    deg = -math.degrees(math.atan2(DECK, run))
    for s in (-1, 1):
        m.box("Timber", (run / 2, s * 124, DECK / 2 - 14), (math.hypot(run, DECK), 14, 34), 0, deg)
        m.box("Timber", (run / 2, s * 124, DECK / 2 + 92), (math.hypot(run, DECK), 9, 10), 0, deg)
        for k in range(5):
            m.box("Timber", (k * run / 4, s * 124, DECK * (1 - k / 4) + 40), (10, 10, 110))
    return m


def siren():
    """Приливная сирена: вышка 18 м, латунные рупоры на четыре стороны, красный огонь."""
    m = Mesh(613)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube("BlackMetal", (sx * 190, sy * 190, -300), (sx * 60, sy * 60, 1560), 14, 10, 6)
    for k in range(6):
        a, b, z = 170 - 19 * k, 151 - 19 * k, 260.0 * k
        for s in (-1, 1):
            m.tube("Steel", (-a, s * a, z), (b, s * b, z + 260), 6, 6, 4)
            m.tube("Steel", (s * a, a, z), (s * b, -b, z + 260), 6, 6, 4)
    m.box("Timber", (0, 0, 1570), (260, 260, 20))
    m.tube("Brass", (0, 0, 1580), (0, 0, 1800), 46, 40, 12)
    for k in range(4):
        a = math.pi * k / 2
        m.tube("Brass", polar(40, a, 1700), polar(230, a, 1720), 18, 84, 14, "Coal")
    m.tube("Glow", (0, 0, 1800), (0, 0, 1850), 26, 22, 10)
    m.blob("Brass", (0, 0, 1860), (30, 30, 16), 10, 4, 0)
    return m


def crab():
    """«Краб»: полуподземная машина над карьером, клешни-краны (docs/17 §2.4 A). Ноль на уровне песка, тело ниже."""
    m = Mesh(614)
    m.blob("Steel", (0, 0, -330), (760, 560, 420), 16, 8, 0.03)
    for k in range(5):
        x = -460 + 230 * k
        r = 560 * math.sqrt(max(0.1, 1 - (x / 800.0) ** 2))
        for i in range(10):
            a, b = math.pi * i / 10, math.pi * (i + 1) / 10
            m.tube("Brass", (x, r * 1.01 * math.cos(a), -330 + 430 * math.sin(a) * r / 560), (x, r * 1.01 * math.cos(b), -330 + 430 * math.sin(b) * r / 560), 13, 13, 5)
    for s in (-1, 1):
        for k in range(3):                              # ноги упираются в борт карьера
            x = -420 + 420 * k
            m.tube("BlackMetal", (x, s * 430, -260), (x * 1.3, s * 1000, 120), 50, 40, 8)
            m.tube("BlackMetal", (x * 1.3, s * 1000, 120), (x * 1.5, s * 1500, -120), 40, 26, 8)
            m.blob("Brass", (x * 1.3, s * 1000, 120), (62, 62, 62), 10, 6, 0)
        m.tube("Steel", (520, s * 300, -100), (1050, s * 620, 520), 56, 44, 8)          # клешня-кран
        m.tube("Steel", (1050, s * 620, 520), (1500, s * 330, 380), 42, 34, 8)
        m.blob("Brass", (1050, s * 620, 520), (74, 74, 74), 10, 6, 0)
        for d in (-1, 1):
            m.tube("BlackMetal", (1500, s * 330, 380), (1620, s * 330 + d * 90, 260), 26, 22, 6)
            m.tube("BlackMetal", (1620, s * 330 + d * 90, 260), (1660, s * 330 + d * 20, 120), 22, 6, 6)
        m.tube("Glow", (690, s * 130, -190), (730, s * 130, -190), 52, 46, 14)
        kit.ring(m, "Brass", (728, s * 130, -190), 54, 9, 16, "x")
    for x, y in ((-300, 160), (-420, -120)):
        m.tube("BlackMetal", (x, y, -40), (x, y, 620), 62, 48, 12)
        kit.ring(m, "Brass", (x, y, 590), 52, 9, 14)
    return m


def ash_glass():
    """Стеклянный наплыв пепла."""
    m = Mesh(615)
    for _ in range(7):
        m.blob("AshGlass", (m.rng.uniform(-420, 420), m.rng.uniform(-420, 420), -30), (m.rng.uniform(170, 330), m.rng.uniform(150, 280), m.rng.uniform(50, 85)), 12, 6, 0.12)
    return m


def cable_cabin():
    """Кабина канатки: пол в нуле, подвес к тросу на 3,2 м выше и 1,9 м вбок."""
    m = Mesh(616)
    m.box("Timber", (0, 0, -6), (260, 190, 12))
    for s in (-1, 1):
        m.box("PaintRust", (0, s * 92, 42), (256, 8, 84))
        m.box("PaintRust", (s * 126, 0, 42), (8, 186, 84))
        m.box("Brass", (0, s * 92, 90), (264, 14, 10))
        m.box("Brass", (s * 126, 0, 90), (14, 196, 10))
        for e in (-1, 1):
            m.box("Timber", (s * 124, e * 90, 110), (12, 12, 230))
    m.box("PaintCream", (0, 0, 230), (290, 220, 14))
    m.tube("BlackMetal", (0, 0, 236), (0, 0, 306), 9, 9, 6)
    m.box("BlackMetal", (0, 0, 312), (120, 16, 16))
    for x in (-46, 46):
        m.tube("Brass", (x, -8, 334), (x, 8, 334), 20, 20, 12)
    kit.lantern(m, 0, 60, 214, 12)
    return m


def sand_wave():
    """Секция вала песка, 20 м вдоль Y: пологий затылок, крутой лоб на +X, пыльный гребень."""
    m = Mesh(617)
    prof = [(-2600, -60), (-1500, 170), (-700, 420), (-150, 600), (60, 640), (230, 560), (330, 330), (420, 120), (640, -60)]
    n = 8
    grid = [[(x + 70 * math.sin(j * 0.785 + i), -1000 + 2000 * j / n, z * (1 + 0.12 * math.sin(j * 1.571 + i * 0.6))) for j in range(n + 1)] for i, (x, z) in enumerate(prof)]
    for a, b in zip(grid, grid[1:]):
        for j in range(n):
            m.face("DuneSand", [a[j], a[j + 1], b[j + 1]], (0, 0, -3000))
            m.face("DuneSand", [a[j], b[j + 1], b[j]], (0, 0, -3000))
    for k in range(26):                                 # клубы пыли
        m.blob("DuneSand", (m.rng.uniform(-350, 420), m.rng.uniform(-960, 960), m.rng.uniform(420, 900)), [m.rng.uniform(40, 130)] * 2 + [m.rng.uniform(30, 90)], 7, 4, 0.3)
    return m


NORTH = {
    "SM_West_GuildHall": (guild_hall, "complex"), "SM_West_TerraceStair": (terrace_stair, "complex"), "SM_West_Funicular": (funicular, "complex"), "SM_West_SeaChain": (sea_chain, "box"),
    "SM_West_CableStation": (cable_station, "complex"), "SM_West_CableTower": (cable_tower, "complex"), "SM_West_CableLine": (cable_line, "none"),
    "SM_West_GalleryHouse": (gallery(1), "complex"), "SM_West_GalleryOpen": (gallery(0), "complex"), "SM_West_GalleryStair": (gallery_stair, "complex"),
    "SM_West_Siren": (siren, "complex"), "SM_West_Crab": (crab, "complex"), "SM_West_AshGlass": (ash_glass, "complex"),
}
KIT = {"SM_Kit_CableCabin": (cable_cabin, "none"), "SM_Kit_SandWave": (sand_wave, "none")}
