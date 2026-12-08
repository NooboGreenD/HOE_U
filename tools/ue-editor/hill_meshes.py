"""Модели Мостовых Гор: туннель-Жила, пульс-сани, мост-Жила, копёр, мельница, ворота тракта (docs/41 §6.8, ref-66...74). Запускается из build_west_settlements.py."""
import math

import build_kit_meshes as kit
import ember_meshes as em
import shard_meshes as sm
import west_meshes as wm

Mesh, DEEP, polar, pane, roof = em.Mesh, em.DEEP, em.polar, em.pane, em.roof
TUBE = 4000.0               # длина звена туннеля
BORE = 420.0                # радиус туннеля, пол срезан на нуле
SPAN = 7200.0               # мост-Жила от края до края


def bore(k, n=20, r=BORE, up=250.0):
    """Точка сечения туннеля: круг, срезанный полом."""
    a = -math.pi / 2 + 2 * math.pi * k / n
    return r * math.cos(a), max(0.0, up + r * math.sin(a))


def bore_skin(m, x0, x1, n=20):
    """Стенка туннеля видна изнутри."""
    for k in range(n):
        (y0, z0), (y1, z1) = bore(k), bore(k + 1)
        if z0 + z1 > 0 or abs(y0 - y1) > 1:
            xm = (x0 + x1) / 2
            m.face("Flesh", [(x0, y0, z0), (x0, y1, z1), (x1, y1, z1), (x1, y0, z0)], (xm, y0 * 3, (z0 - 250) * 3 + 250), 0.7 + 0.2 * (k % 2))


def rib(m, x, thick, mat="Flesh"):
    pts = [(x, 0.97 * bore(k)[0], 250 + 0.97 * (bore(k)[1] - 250)) for k in range(3, 18)]
    for a, b in zip(pts, pts[1:]):
        m.tube(mat, a, b, thick, thick, 6)


def rails(m, x0, x1, z=8):
    for s in (-1, 1):
        m.box("Brass", ((x0 + x1) / 2, s * 52, z + 8), (x1 - x0, 9, 14))
    for k in range(int((x1 - x0) // 130)):
        m.box("Timber", (x0 + 65 + k * 130, 0, z - 2), (26, 170, 12))


def vein_tube():
    """Звено туннеля 40 м вдоль X: рёбра, светящиеся желобки, латунная колея саней."""
    m = Mesh(501)
    half = TUBE / 2 + 30
    for k in range(8):
        bore_skin(m, -half + k * half / 4, -half + (k + 1) * half / 4)
    for k in range(14):
        x = -half + 140 + k * (2 * half - 160) / 14
        rib(m, x, 26 if k % 2 else 38)
    for g, r in ((4, 11), (7, 15), (13, 15), (16, 11)):
        prev = None
        for i in range(17):
            y, z = bore(g)
            q = (-half + i * half / 8, y * 0.955, 250 + (z - 250) * 0.955 + 16 * math.sin(i * 0.785 + g))
            if prev:
                m.tube("Vein", prev, q, r, r, 5)
            prev = q
    rails(m, -half, half)
    return m


def vein_portal():
    """Устье: проезд вдоль X, наружу +X. Бревенчатый портал, скала по бокам и сверху, живая завеса в глубине."""
    m = Mesh(502)
    for k in range(6):
        bore_skin(m, -2400 + k * 400, -2000 + k * 400)
    for k in range(9):
        rib(m, -2300 + k * 270, 40)
    rails(m, -2400, 1500)
    rng = m.rng
    for k in range(46):                                 # скала вокруг проезда
        a, x = math.pi * (k % 12) / 11, -120 - 540 * (k // 12) - rng.uniform(0, 260)
        r = 830 + 60 * (k // 12)
        m.blob("Stone", (x, r * math.cos(a), 130 + r * 0.86 * math.sin(a)), (430, 330, 330), 8, 5, 0.22)
    for s in (-1, 1):
        for k in range(4):
            m.blob("Stone", (-260 - 300 * k, s * (1150 + 130 * k), 60 + 90 * k), (420, 360, 320), 8, 5, 0.25)
    m.box("Coal", (-1500, 0, 320), (20, 900, 760))      # за завесой темно: там кончается вырез в склоне
    for k in range(13):
        y = -360 + k * 60
        top = 250 + math.sqrt(max(0.0, 400.0 ** 2 - y * y))
        m.tube("Vein" if k % 4 == 2 else "Flesh", (-1440, y, top), (-1430 + rng.uniform(-20, 20), y + rng.uniform(-24, 24), rng.uniform(0, 120)), 22, 10, 6)
    for x in (40, 300):                                 # бревенчатый портал
        for s in (-1, 1):
            m.tube("Timber", (x, s * 470, -120), (x, s * 430, 760), 34, 28, 8)
        m.tube("Timber", (x, -600, 775), (x, 600, 775), 32, 32, 8)
    for k in range(9):
        m.box("FreshWood" if k % 4 == 1 else "Timber", (170, -520 + 130 * k, 818), (420, 122, 16))
    for s in (-1, 1):
        kit.lantern(m, 350, s * 380, 650, 60)
        m.box("RedCloth", (338, s * 300, 690), (4, 90, 120))
        sm.vein_strand(m, [(-200, s * 520, 700), (120, s * 560, 560), (380, s * 620, 260), (620, s * 700, 40), (980, s * 800, -20)], 46, True)
    em.seal_disc(m, (345, 0, 800), 60)
    return m


def vein_bridge():
    """Мост-Жила 72 м вдоль X: две сросшиеся Жилы дугой, поверху дощатый настил с перилами (ref-74)."""
    m = Mesh(503)

    def arc(x):
        return 260 * (1 - (2 * x / SPAN) ** 2)
    n = 36
    for k in range(5):
        y, r, f = (-170, 170, 0, -90, 110)[k], (150, 160, 190, 90, 80)[k], k * 1.3
        pts = []
        for i in range(n + 1):
            x = -SPAN / 2 - 500 + i * (SPAN + 1000) / n
            drop = 60 if abs(x) < SPAN / 2 else 60 + (abs(x) - SPAN / 2) * 1.2
            pts.append((x, y + 60 * math.sin(f + i * 0.5), arc(x) - drop - r * 0.95 + 25 * math.sin(f + i * 0.7)))
        sm.vein_strand(m, pts, r, False)
    for k in range(3):
        prev = None
        for i in range(n + 1):
            x = -SPAN / 2 + i * SPAN / n
            q = (x, (-330, 330, 0)[k] + 24 * math.sin(i * 0.6 + k), arc(x) - (190, 190, 420)[k])
            if prev:
                m.tube("Vein", prev, q, 14, 14, 5)
            prev = q
    for k in range(int(SPAN // 45)):
        x = -SPAN / 2 + 22 + k * 45
        slope = math.degrees(math.atan2(arc(x + 20) - arc(x - 20), 40))
        m.box("FreshWood" if k % 7 == 0 else "Timber", (x, 0, arc(x) + 2), (42, 400, 12), 0, slope)
    for s in (-1, 1):
        for k in range(25):
            x = -SPAN / 2 + k * SPAN / 24
            m.box("Timber", (x, s * 190, arc(x) + 50), (14, 14, 120))
            if k:
                p = x - SPAN / 24
                for z in (62, 106):
                    m.tube("Timber", (p, s * 190, arc(p) + z), (x, s * 190, arc(x) + z), 6, 6, 5)
            if k % 6 == 3:
                kit.lantern(m, x, s * 178, arc(x) + 190, 30)
                m.box("Timber", (x, s * 190, arc(x) + 130), (12, 12, 180))
    return m


def headframe():
    """Копёр штольни: бревенчатая башня с колесом, навес над стволом, машина с трубой."""
    m = Mesh(504)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube("Timber", (sx * 260, sy * 260, -200), (sx * 110, sy * 110, 1150), 22, 17, 7)
    for z in (240, 540, 840):
        h = 260 - 150 * (z + 200) / 1350
        for s in (-1, 1):
            m.box("Timber", (0, s * h, z), (2 * h + 40, 20, 24))
            m.box("Timber", (s * h, 0, z), (20, 2 * h + 40, 24))
            for d in (-1, 1):
                m.tube("Timber", (-d * h, s * h, z), (d * (h - 33), s * (h - 33), z + 296), 9, 9, 5)
    m.box("Timber", (0, 0, 1155), (320, 320, 22))
    for k in range(8):                                  # колесо копра
        a = math.pi * k / 8
        m.tube("Steel", (118 * math.cos(a), 0, 1300 + 118 * math.sin(a)), (-118 * math.cos(a), 0, 1300 - 118 * math.sin(a)), 4, 4, 4)
    kit.ring(m, "BlackMetal", (0, 0, 1300), 122, 10, 20, "y")
    for s in (-1, 1):
        m.box("Timber", (0, s * 40, 1235), (200, 14, 150))
    m.tube("Steel", (118, 0, 1300), (118, 0, 60), 2.4, 2.4, 4)
    m.tube("Steel", (-90, 0, 1380), (-640, 0, 170), 2.4, 2.4, 4)
    m.box("Stone", (0, 0, -60), (460, 460, 200))
    m.box("Coal", (0, 0, 42), (240, 240, 6))
    m.box("Stone", (-760, 0, (DEEP + 60) / 2), (440, 560, 60 - DEEP))     # машина
    m.box("Timber", (-760, 0, 190), (400, 520, 270))
    roof(m, 400, 520, 325, 210, 40, "Timber", (-760, 0, 0))
    m.box("Brick", (-860, 170, 420), (96, 96, 620))
    m.tube("Brass", (-552, 0, 150), (-540, 0, 150), 90, 90, 16)
    pane(m, -760, 264, 200, "y", 1, 70, 80)
    return m


def ore_cart():
    """Вагонетка с рудой на куске колеи, X вдоль."""
    m = Mesh(505)
    rails(m, -300, 300)
    for s in (-1, 1):
        m.box("BlackMetal", (0, s * 62, 100), (190, 8, 90))
        m.box("BlackMetal", (s * 95, 0, 100), (8, 124, 90))
        for x in (-56, 56):
            m.tube("Steel", (x, s * 45, 46), (x, s * 60, 46), 24, 24, 12)
    m.box("Steel", (0, 0, 62), (190, 124, 10))
    for k in range(9):
        m.blob("Stone" if k % 3 else "Vein", (-62 + 31 * (k % 5), -30 + 60 * (k // 5), 142), (30, 28, 24), 6, 4, 0.3)
    return m


def water_mill():
    """Водяная мельница: каменный низ, фахверковый верх, колесо на +Y к воде, дверь на +X."""
    m = Mesh(506)
    lx, ly = 820.0, 640.0
    m.box("Stone", (0, 0, (DEEP * 2 + 290) / 2), (lx, ly, 290 - DEEP * 2))
    for s in (-1, 1):
        wm.masonry(m, -lx / 2, lx / 2, s * (ly / 2 + 2), -60, 285, s, "Stone", 62, 110)
    em.frame_floor(m, lx + 50, ly + 50, 290, 560, 4, 3)
    roof(m, lx + 50, ly + 50, 560, 420, 55, "PaintRust")
    for s in (-1, 1):
        pane(m, lx / 2 + 6, s * 210, 160, "x", 1, 60, 80)
    m.box("Timber", (lx / 2 + 8, 0, 110), (14, 120, 220))
    m.box("Stone", (lx / 2 + 60, 0, -8), (110, 190, 40))
    y, r = ly / 2 + 130, 290.0
    for side in (-60, 60):
        kit.ring(m, "Timber", (-60, y + side, 60), r, 14, 20, "y")
    for k in range(16):
        a = 2 * math.pi * k / 16
        c, s = math.cos(a), math.sin(a)
        m.box("FreshWood", (-60 + r * c, y, 60 + r * s), (70, 130, 10), 0, math.degrees(a))
        if k % 2 == 0:
            m.tube("Timber", (-60, y, 60), (-60 + r * c, y, 60 + r * s), 9, 7, 5)
    m.tube("Timber", (-60, ly / 2 - 20, 60), (-60, y + 90, 60), 22, 22, 10)
    m.box("Timber", (-60, y + 100, -120), (40, 24, 400))
    m.box("Timber", (-420, y, 372), (760, 120, 14))     # лоток
    for s in (-1, 1):
        m.box("Timber", (-420, y + 60 * s, 396), (760, 10, 46))
        m.box("Timber", (-740, y + 60 * s, 60), (22, 22, 620))
    m.box("Water", (-420, y, 388), (756, 108, 6))
    return m


def pilgrim_arch():
    """Каменные ворота тракта: проезд 6 м вдоль X, латунный диск Синода над аркой (ref-72)."""
    m = Mesh(507)
    for s in (-1, 1):
        m.box("Stone", (0, s * 450, 190), (300, 300, 900))
        for out in (-1, 1):
            for r in range(7):
                for k in range(2):
                    m.box("Stone", (out * 152, s * (378 + 146 * k), 40 + r * 88), (18, 136 - 12 * (r % 2), 80))
        m.box("Stone", (0, s * 450, 660), (360, 360, 40))
        kit.lantern(m, 190, s * 320, 420, 40)
        kit.lantern(m, -190, s * 320, 420, 40)
    n = 11
    for k in range(n):
        a = math.pi * (k + 0.5) / n
        m.box("Stone", (0, 355 * math.cos(a), 420 + 355 * math.sin(a)), (310, 120, 112), 0, 0)
    m.box("Stone", (0, 0, 850), (300, 1150, 130))
    roof(m, 300, 1200, 915, 170, 40, "PaintRust")
    for x in (165, -165):
        em.seal_disc(m, (x, 0, 850), 56)
    return m


def pulse_sled():
    """Пульс-сани: дощатая платформа на полозьях, латунные крюки к стенке, поручень. Нос на +X."""
    m = Mesh(508)
    for s in (-1, 1):
        m.box("Steel", (0, s * 52, 14), (250, 12, 12))
        m.tube("Steel", (122, s * 52, 14), (160, s * 52, 46), 6, 5, 6)
        m.box("Timber", (0, s * 46, 25), (220, 12, 14))
        for x in (-70, 60):                             # крюки
            pts = [(x, s * 60, 34), (x + 8, s * 120, 70), (x + 16, s * 165, 130), (x + 40, s * 178, 150)]
            for a, b in zip(pts, pts[1:]):
                m.tube("Brass", a, b, 6, 5, 6)
        m.tube("Brass", (90, s * 48, 32), (90, s * 48, 118), 4, 4, 6)
    for k in range(6):
        m.box("FreshWood" if k % 3 == 1 else "Timber", (-92 + 37 * k, 0, 33), (34, 120, 6))
    m.tube("Brass", (90, -52, 118), (90, 52, 118), 5, 5, 8)
    kit.lantern(m, 112, 0, 112, 10)
    m.box("Canvas", (-92, 0, 48), (40, 90, 26))
    return m


def pulse_ring():
    """Волна пульса: светлое кольцо по стенке туннеля."""
    m = Mesh(509)
    for x, r in ((-60, 8), (0, 22), (50, 10)):
        pts = [(x, 0.93 * bore(k)[0], 250 + 0.93 * (bore(k)[1] - 250)) for k in range(3, 18)]
        for a, b in zip(pts, pts[1:]):
            m.tube("Vein", a, b, r, r, 6)
    return m


HILL = {
    "SM_West_VeinTube": (vein_tube, "complex"), "SM_West_VeinPortal": (vein_portal, "complex"), "SM_West_VeinBridge": (vein_bridge, "complex"),
    "SM_West_Headframe": (headframe, "complex"), "SM_West_OreCart": (ore_cart, "box"), "SM_West_WaterMill": (water_mill, "complex"), "SM_West_PilgrimArch": (pilgrim_arch, "complex"),
}
KIT = {"SM_Kit_PulseSled": (pulse_sled, "none"), "SM_Kit_PulseRing": (pulse_ring, "none")}
