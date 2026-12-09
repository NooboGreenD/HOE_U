"""Обстановка вагонов «Вечного Состава»: SM_Kit_TrainIn_00...11 (docs/41 §4.4, docs/21 §2-3, виды train-03...07 и ref-22).

Оси вагона как в AHoeTrainCar: +X к паровозу, +Y к бору, -Y к перрону. Мебель стоит вдоль бортов, посередине
проход. Крупные вещи непроходимы: их коробки собирает Car.solids. Собирает build_kit_meshes.py, а проверка
без редактора запускается вызовом check().
"""
import math

import build_kit_meshes as kit
import building_furniture as bf
from build_kit_meshes import CL, CW, D1, D2, Mesh

kit.GLYPHS.setdefault("Х", ("10001", "10001", "01010", "00100", "01010", "10001", "10001"))
kit.GLYPHS.setdefault("Ш", ("10101", "10101", "10101", "10101", "10101", "10101", "11111"))

IN_X, IN_Y = CL - 16, CW - 16                     # внутренние грани торцов и бортов
STREET = 106.0                                    # ось стены улицы жилого вагона
HALL = 78.0                                       # ось стены коридора второго этажа жилого вагона
STAIR = (-700.0, -250.0, 130.0, 244.0)            # лестница и проём над ней, как в AHoeTrainCar
LOW_WIN, UP_WIN = (-640, -430, 280, 470, 660), kit.UPPER_WINDOWS
# Комнаты жилого вагона (x0, x1, борт): границы попадают в простенки между окнами.
LOWER = ((-IN_X, -392, -1), (-392, 0, -1), (0, 392, -1), (392, IN_X, -1), (-110, 337, 1), (337, IN_X, 1))
UPPER = ((-IN_X, -392, -1), (-392, 0, -1), (0, 392, -1), (392, IN_X, -1), (-232, 200, 1), (200, IN_X, 1))


class Car:
    def __init__(self, role):
        self.role, self.m, self.solids, self.drapes = role, Mesh(700 + role), [], []

    def solid(self, name, x0, x1, y0, y1, z0, z1):
        self.solids.append((name, x0, x1, y0, y1, z0, z1))

    def put(self, fn, x, y, z, yaw=0, solid=True, back=None):
        """Вещь fn (имя из building_furniture или функция). back: X спинки в осях вещи встаёт ровно в точку (x, y)."""
        part = Mesh(self.m.rng.randrange(10 ** 6))
        (getattr(bf, "f_" + fn) if isinstance(fn, str) else fn)(part)
        pts = [p for mat in part.parts.values() for p in mat[0]]
        c, s = round(math.cos(math.radians(yaw)), 6), round(math.sin(math.radians(yaw)), 6)
        if back is not None:
            off = back - min(p[0] for p in pts)
            x, y = x + off * c, y + off * s
        kit.merge(self.m, part, (x, y, z), yaw)
        if solid:
            xs = [x + p[0] * c - p[1] * s for p in pts]
            ys = [y + p[0] * s + p[1] * c for p in pts]
            self.solid(fn if isinstance(fn, str) else fn.__name__, min(xs), max(xs), min(ys), max(ys), z, z + max(p[2] for p in pts))

    def wall(self, fn, side, at, z, solid=True, gap=1.0):
        """Спинкой к стене: P перрон, F бор, R задний торец, N передний. at: место вдоль стены."""
        x, y, yaw = {"P": (at, -IN_Y, 90), "F": (at, IN_Y, -90), "R": (-IN_X, at, 0), "N": (IN_X, at, 180)}[side]
        self.put(fn, x, y, z, yaw, solid, gap)


# ---------------------------------------------------------------------------
# Вещи. Оси как в building_furniture: X от стены, Y вдоль стены, пол Z=0
# ---------------------------------------------------------------------------
def booth(m):
    """Кабинка таверны: стол торцом к стене, по сторонам лавки со спинками."""
    m.box("FreshWood", (60, 0, 76), (118, 58, 6))
    m.box("Timber", (104, 0, 37), (8, 40, 74))
    for s in (-1, 1):
        m.box("CabWood", (58, s * 66, 45), (112, 36, 6))
        m.box("CabWood", (58, s * 86, 66), (116, 6, 130))
        m.box("Brass", (58, s * 86, 132), (118, 9, 4))
        for x in (10, 106):
            m.box("Timber", (x, s * 66, 22), (8, 30, 42))
    for _ in range(3):
        mug(m, m.rng.uniform(16, 106), m.rng.uniform(-20, 20), 79)
    for k in range(5):
        m.box("Paper", (70 + m.rng.uniform(-14, 14), m.rng.uniform(-16, 16), 79.6), (7, 10, 0.8), m.rng.uniform(0, 180))
    bf.candle(m, 30, 0, 79)


def mug(m, x, y, z):
    m.tube(m.rng.choice(("Patina", "Brick", "Steel")), (x, y, z), (x, y, z + 12), 5, 5.5, 8)


def potbelly(m):
    """Чугунная печка на кирпичах: дверца с огнём, труба в потолок, дрова."""
    m.box("Brick", (38, 0, 5), (76, 78, 10))
    m.tube("BlackMetal", (38, 0, 18), (38, 0, 52), 22, 29, 12)
    m.tube("BlackMetal", (38, 0, 52), (38, 0, 90), 29, 20, 12)
    for z in (18, 52, 90):
        m.tube("Brass", (38, 0, z - 2), (38, 0, z + 2), 30, 30, 12)
    m.box("Fire", (66, 0, 50), (4, 24, 20))
    for k in range(4):
        m.box("BlackMetal", (69, -9 + k * 6, 50), (3, 2, 24))
    m.tube("BlackMetal", (38, 0, 92), (38, 0, 292), 8, 8, 10)
    m.tube("Brass", (38, 0, 90), (38, 0, 93), 24, 24, 12)
    m.tube("Brass", (38, 0, 93), (38, 0, 112), 11, 8, 10)
    for k in range(5):
        m.tube("Bark", (14 + k % 3 * 15, 34, 16 + k // 3 * 13), (14 + k % 3 * 15, 74, 16 + k // 3 * 13), 7, 6.5, 7, "FreshWood")


def cells(m):
    """Почтовые ячейки во всю стену: письма, свитки, латунные бирки."""
    m.box("Timber", (3, 0, 104), (6, 250, 208))
    for k in range(9):
        m.box("CabWood", (20, -124 + k * 31, 104), (36, 4, 208))
    for r in range(8):
        m.box("CabWood", (20, 0, 4 + r * 29), (36, 250, 4))
    for r in range(7):
        for k in range(8):
            y, z, what = -108 + k * 31, 6 + r * 29, m.rng.random()
            if what < 0.45:
                m.box("Paper", (20, y, z + 5), (26, 20, m.rng.uniform(4, 16)), m.rng.uniform(-8, 8))
            elif what < 0.75:
                for d in (-6, 6):
                    m.tube("Paper", (8, y + d, z + 5), (42, y + d, z + 5), 4.5, 4.5, 7)
            elif what < 0.85:
                m.box("RedCloth", (20, y, z + 7), (24, 18, 12))
            m.box("Brass", (39, y, z - 2), (1.5, 10, 4))


def books(m):
    """Стеллаж библиотеки ветров: тома, связки листов, свитки."""
    for s in (-1, 1):
        m.box("CabWood", (19, s * 80, 112), (38, 5, 224))
    m.box("Timber", (2, 0, 112), (4, 160, 224))
    for z in (6, 50, 94, 138, 182, 222):
        m.box("CabWood", (19, 0, z), (38, 160, 4))
        y = -75.0
        while y < 49 and z < 200:
            what = m.rng.random()
            if what < 0.62:
                w = m.rng.uniform(4, 9)
                h = m.rng.uniform(24, 35)
                m.box(m.rng.choice(("Leather", "PaintGreen", "PaintRust", "PaintTeal", "Canvas", "RedCloth")), (18, y + w / 2, z + 2 + h / 2), (24, w - 0.8, h))
                y += w
            elif what < 0.85:
                m.box("Paper", (18, y + 13, z + 9), (26, 24, 14), m.rng.uniform(-5, 5))
                m.box("RedCloth", (18, y + 13, z + 9), (27, 2, 15))
                y += 28
            else:
                for d in (5, 15, 10):
                    m.tube("Paper", (4, y + d, z + (15 if d == 10 else 7)), (36, y + d, z + (15 if d == 10 else 7)), 4.6, 4.6, 7)
                y += 22


def ladder(m):
    for s in (-1, 1):
        m.tube("FreshWood", (52, s * 18, 0), (12, s * 16, 236), 3, 3, 6)
    for k in range(7):
        m.tube("Timber", (48 - k * 5.4, -18, 24 + k * 32), (48 - k * 5.4, 18, 24 + k * 32), 2, 2, 6)


def limbs(m):
    """Протезы на крючьях: латунь, кожа, сталь."""
    m.box("CabWood", (2, 0, 172), (4, 170, 12))
    for k in range(6):
        y = -70 + k * 28
        m.box("Brass", (6, y, 172), (10, 3, 3))
        bone = "Brass" if k % 2 else "Steel"
        if k % 3 == 2:                              # нога
            m.tube("Leather", (9, y, 166), (9, y, 146), 8, 7, 8)
            m.tube(bone, (9, y, 146), (9, y, 118), 4, 4, 8)
            m.tube("Brass", (9, y - 5, 118), (9, y + 5, 118), 5.5, 5.5, 8)
            m.tube(bone, (9, y, 118), (9, y, 88), 5, 3.4, 8)
            m.box("Leather", (15, y, 85), (24, 9, 6))
        else:                                       # рука
            m.tube("Leather", (9, y, 166), (9, y, 150), 6.5, 5.5, 8)
            m.tube(bone, (9, y, 150), (9, y, 130), 3.6, 3.6, 8)
            m.tube("Brass", (9, y - 4, 130), (9, y + 4, 130), 4.6, 4.6, 8)
            m.tube(bone, (9, y, 130), (9, y, 110), 4, 2.8, 8)
            for f in range(4):
                m.tube("Brass", (9, y - 4.5 + f * 3, 110), (11, y - 5 + f * 3.4, 98), 1.1, 0.9, 5)


def lockers(m):
    """Латунные ячейки пассажиров, три на четыре."""
    m.box("Brass", (24, 0, 100), (46, 170, 200))
    for r in range(4):
        for k in range(3):
            y, z = -56 + k * 56, 27 + r * 48.5
            m.box("Patina" if (r + k) % 4 == 0 else "Brass", (48, y, z), (3, 50, 44))
            for d in (6, 10, 14):
                m.box("Coal", (50, y, z + d), (1, 24, 1.6))
            m.box("Coal", (50, y + 16, z - 8), (2, 4, 9))
            m.box("Paper", (50, y - 8, z - 8), (1, 14, 8))


def ingots(m):
    for r, n in enumerate((4, 3, 2)):
        for k in range(n):
            m.box("Brass", (30, -33 + r * 11 + k * 22, 18 + r * 11), (44, 19, 10))
    m.box("Timber", (30, 0, 6), (64, 104, 12))


def ring_altar(m):
    """Алтарь Отца Меди: латунный стол, на нём кольца снятых обетов."""
    m.tube("Brass", (46, 0, 0), (46, 0, 10), 34, 30, 16)
    m.tube("Brass", (46, 0, 10), (46, 0, 78), 10, 14, 12)
    m.tube("Brass", (46, 0, 78), (46, 0, 86), 44, 44, 22)
    m.tube("RedCloth", (46, 0, 86), (46, 0, 87), 34, 34, 18)
    for k in range(9):
        a = 2 * math.pi * k / 9
        kit.ring(m, "Brass" if k % 3 else "Steel", (46 + 24 * math.cos(a), 24 * math.sin(a), 88), 5, 1.1, 10)
    for k in range(5):
        kit.ring(m, "Brass", (46, 0, 88 + k * 2.4), 8 - k, 1.3, 10)
    for y in (-36, 36):
        bf.candle(m, 46, y, 87)


def hammock(m):
    """Гамак вдоль стены между двумя крюками."""
    n, pts = 9, []
    for k in range(n + 1):
        t = k / n
        pts.append((-100 + 200 * t, 128 - 58 * (1 - (2 * t - 1) ** 2), 6 + 26 * (1 - (2 * t - 1) ** 2)))
    for (y0, z0, w0), (y1, z1, w1) in zip(pts, pts[1:]):
        for s in (-1, 1):                           # полотно провисает и по длине, и поперёк
            q = [(44, y0, z0), (44, y1, z1), (44 + s * w1, y1, z1 + w1 * 0.4), (44 + s * w0, y0, z0 + w0 * 0.4)]
            m.face("Canvas", q, (44, 0, 400))
            m.face("Canvas", [(x, y, z + 1.5) for x, y, z in q], (44, 0, -400))
    for s in (-1, 1):
        m.tube("Wattle", (44, s * 98, 126), (44, s * 124, 168), 1.4, 1.4, 5)
    m.box(m.rng.choice(("PaintRust", "PaintTeal", "RedCloth")), (44, -8, 78), (42, 64, 9))
    m.box("Paper", (44, 52, 92), (34, 24, 9))


def tub(m):
    """Прачечная: лохань, доска, котёл."""
    m.tube("FreshWood", (38, -40, 24), (38, -40, 64), 30, 36, 14)
    m.tube("Brass", (38, -40, 30), (38, -40, 34), 33, 33, 14)
    m.tube("Brass", (38, -40, 54), (38, -40, 58), 36, 36, 14)
    m.tube("Water", (38, -40, 64), (38, -40, 65), 33, 33, 14)
    for k in range(7):
        m.blob("Paper", (38 + m.rng.uniform(-20, 20), -40 + m.rng.uniform(-20, 20), 66), (8, 8, 5), 6, 4, 0.1)
    bf.legs(m, 22, 22, 24, 6)
    m.box("Steel", (30, -24, 74), (4, 28, 46), 0, 20)
    m.tube("BlackMetal", (38, 44, 0), (38, 44, 46), 30, 30, 12)
    m.box("Fire", (67, 44, 20), (3, 22, 14))
    m.tube("Brass", (38, 44, 46), (38, 44, 84), 28, 30, 14)
    m.tube("BlackMetal", (14, 60, 46), (14, 60, 285), 6, 6, 8)


def cobbler(m):
    m.box("FreshWood", (30, 0, 62), (54, 120, 6))
    for s in (-1, 1):
        m.box("Timber", (30, s * 52, 30), (46, 8, 60))
    for k in range(5):
        boot(m, 24 + k % 2 * 14, -48 + k * 22, 65)
    m.tube("Steel", (46, 40, 65), (46, 40, 92), 2, 2, 6)
    m.box("Steel", (50, 40, 94), (22, 8, 4))
    for z in (130, 168):
        m.box("Timber", (12, 0, z), (24, 170, 4))
        for k in range(7):
            boot(m, 10, -70 + k * 23, z + 2)
    m.box("Leather", (3, 0, 200), (4, 120, 50))


def boot(m, x, y, z):
    mat = m.rng.choice(("Leather", "CabWood", "Coal"))
    m.tube(mat, (x - 6, y, z + 4), (x - 6, y, z + 24), 5, 6, 7)
    m.box(mat, (x + 2, y, z + 4), (24, 9, 7))


def sewing(m):
    """Швея: машинка на чугунной станине, рулоны ткани, манекен."""
    m.box("FreshWood", (34, -22, 76), (52, 104, 5))
    for s in (-1, 1):
        m.box("BlackMetal", (34, -22 + s * 42, 37), (44, 4, 74))
    m.tube("BlackMetal", (50, -66, 40), (50, 20, 40), 2, 2, 6)
    m.box("Coal", (34, -18, 82), (18, 44, 7))
    m.box("Coal", (34, 0, 96), (10, 10, 26))
    m.box("Coal", (34, -16, 108), (10, 42, 9))
    m.tube("Brass", (34, 6, 100), (34, 10, 100), 11, 11, 12)
    m.box("RedCloth", (40, -46, 81), (44, 40, 3), 10)
    for k in range(6):
        m.tube(("PaintTeal", "RedCloth", "Canvas", "PaintGreen", "Paper", "PaintRust")[k], (14, -72 + k % 3 * 2, 136 + k * 13), (14, 40, 136 + k * 13), 6, 6, 9)
    m.tube("Timber", (36, 74, 0), (36, 74, 82), 3, 3, 6)
    m.tube("Timber", (36, 74, 0), (36, 74, 4), 18, 14, 10)
    m.tube("Canvas", (36, 74, 80), (36, 74, 106), 18, 14, 10)
    m.tube("Canvas", (36, 74, 106), (36, 74, 138), 14, 20, 10)
    m.tube("Canvas", (36, 74, 138), (36, 74, 152), 20, 6, 10)
    m.box("PaintRust", (36, 74, 120), (34, 42, 6))


def pans(m):
    """Сковороды и половники на рейке, связки лука."""
    m.tube("Brass", (6, -90, 196), (6, 90, 196), 2, 2, 6)
    for k in range(6):
        y, r = -78 + k * 31, 9 + (k * 5) % 8
        if k % 3 == 2:
            for j in range(5):
                m.blob("FurLight", (8, y + (j % 2) * 5, 188 - j * 8), (5, 5, 5), 6, 4, 0.1)
        else:
            m.tube("BlackMetal", (7, y, 192), (7, y, 166), 1.4, 1.4, 5)
            m.tube("BlackMetal" if k % 2 else "Brass", (4, y, 166 - r), (9, y, 166 - r), r, r, 12)


def bread(m):
    """Полки пекаря: караваи и мешки."""
    for s in (-1, 1):
        m.box("Timber", (18, s * 76, 95), (34, 5, 190))
    for z in (60, 98, 136, 174):
        m.box("FreshWood", (18, 0, z), (34, 152, 4))
        for k in range(6 if z < 170 else 4):
            m.blob("FurLight", (18, -62 + k * 25, z + 9), (13, 11, 8), 8, 5, 0.06)
    for y in (-40, 10, 52):
        m.blob("Canvas", (24, y, 22), (22, 21, 24), 8, 5, 0.1)


def telescope(m):
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.tube("FreshWood", (34 + 26 * math.cos(a), 26 * math.sin(a), 0), (34, 0, 104), 2.6, 2.2, 6)
    m.tube("Brass", (54, 0, 98), (4, 0, 132), 5, 8, 12)
    m.tube("Coal", (4, 0, 132), (2, 0, 133.4), 8.4, 8.4, 12)


def trophies(m):
    m.box("CabWood", (14, 0, 150), (28, 130, 5))
    for s in (-1, 1):
        m.box("Brass", (8, s * 52, 140), (14, 4, 16))
    m.blob("FurLight", (14, -44, 161), (9, 10, 9), 7, 5, 0.2)
    for s in (-1, 1):
        m.tube("FurLight", (14, -44 + s * 6, 168), (10, -44 + s * 22, 190), 2.2, 0.8, 5)
    m.tube("Vein", (14, -8, 152), (14, -8, 170), 5, 2, 6)
    m.tube("Brass", (14, 20, 152), (14, 20, 160), 9, 9, 12)
    m.box("Leather", (14, 46, 160), (18, 14, 16))


def ropes(m):
    """Снасти путника на стене: бухты, блоки, парусина."""
    m.box("Timber", (3, 0, 180), (6, 150, 8))
    for k in range(4):
        y = -56 + k * 37
        if k % 2:
            m.box("Canvas", (7, y, 140), (6, 30, 74), m.rng.uniform(-3, 3))
        else:
            for j in range(3):
                kit.ring(m, "Wattle", (8 + j * 3, y, 156), 17 - j, 2.6, 12, "x")
    m.tube("Wattle", (10, -74, 178), (10, 74, 120), 1.4, 1.4, 5)


def firewood(m):
    for r in range(4):
        for k in range(5 - r % 2):
            m.tube("Bark", (4, -36 + k * 18 + (r % 2) * 9, 10 + r * 15), (46, -36 + k * 18 + (r % 2) * 9, 10 + r * 15), 8.5, 8, 7, "FreshWood")


# ---------------------------------------------------------------------------
# Отделка бортов и потолка
# ---------------------------------------------------------------------------
def papers(m, x0, x1, side, z0, z1, n):
    """Листки на борту: объявления, карты, письма."""
    for _ in range(n):
        w, h = m.rng.uniform(16, 34), m.rng.uniform(20, 40)
        x, z = m.rng.uniform(x0 + w / 2, x1 - w / 2), m.rng.uniform(z0 + h / 2, z1 - h / 2)
        d = m.rng.uniform(1, 3)
        m.box("Paper" if m.rng.random() < 0.8 else "Canvas", (x, side * (IN_Y - d), z), (w, 0.8, h), 0, m.rng.uniform(-4, 4))
        m.box("RedCloth" if m.rng.random() < 0.4 else "Brass", (x, side * (IN_Y - d - 1), z + h / 2 - 4), (4, 1, 4))


def end_papers(m, e, y0, y1, z0, z1, n):
    for _ in range(n):
        w, h = m.rng.uniform(16, 30), m.rng.uniform(20, 36)
        y, z, d = m.rng.uniform(y0 + w / 2, y1 - w / 2), m.rng.uniform(z0 + h / 2, z1 - h / 2), m.rng.uniform(1, 3)
        m.box("Paper", (e * (IN_X - d), y, z), (0.8, w, h))
        m.box("RedCloth" if m.rng.random() < 0.4 else "Brass", (e * (IN_X - d - 1), y, z + h / 2 - 4), (1, 4, 4))


def big_map(m, x, side, z, w, h):
    """Лист карты в рейках: берег, реки, красная нитка пути."""
    y = side * (IN_Y - 2)
    m.box("Paper", (x, y, z), (w, 1, h))
    for s in (-1, 1):
        m.tube("CabWood", (x - w / 2 - 5, y, z + s * h / 2), (x + w / 2 + 5, y, z + s * h / 2), 2.4, 2.4, 6)
    for _ in range(7):
        m.box(m.rng.choice(("PaintTeal", "PaintGreen", "FurLight")), (x + m.rng.uniform(-0.3, 0.3) * w, y - side, z + m.rng.uniform(-0.3, 0.3) * h),
              (m.rng.uniform(0.1, 0.3) * w, 0.6, m.rng.uniform(0.08, 0.25) * h), 0, m.rng.uniform(-30, 30))
    p = (x - w * 0.4, z - h * 0.2)
    for k in range(5):
        q = (p[0] + w * 0.16, z + m.rng.uniform(-0.3, 0.3) * h)
        m.tube("RedCloth", (p[0], y - side * 2, p[1]), (q[0], y - side * 2, q[1]), 0.8, 0.8, 4)
        p = q


def panelling(m, z, side, x0, x1, gaps=(), mat="CabWood", h=82.0):
    """Филёнка вдоль борта с латунным кантом."""
    cuts = sorted(gaps) + [(x1, x1)]
    a = x0
    for g0, g1 in cuts:
        if g0 - a > 20:
            c, w = (a + g0) / 2, g0 - a
            m.box(mat, (c, side * (IN_Y - 2), z + h / 2), (w, 4, h))
            m.box("Brass", (c, side * (IN_Y - 3.5), z + h + 2), (w, 7, 4))
            n = max(1, int(w // 62))
            for k in range(n):
                m.box("Timber", (a + (k + 0.5) * w / n, side * (IN_Y - 4.5), z + h / 2), (w / n - 14, 2, h - 22))
        a = max(a, g1)


def curtains(m, xs, side, z, w, h, mat):
    """Занавески на латунной штанге по сторонам окна."""
    y = side * (IN_Y - 10)
    for x in xs:
        m.tube("Brass", (x - w / 2 - 22, y, z + h / 2 + 10), (x + w / 2 + 22, y, z + h / 2 + 10), 1.8, 1.8, 6)
        for s in (-1, 1):
            for k in range(4):
                d = s * (w / 2 + 14 - k * 8)
                m.tube(mat, (x + d, y, z + h / 2 + 10), (x + d + s * 3 * k, y, z - h / 2 - 8), 4.2, 5.2, 6)
            m.box("Brass", (x + s * (w / 2 + 6), y - side * 5, z - 14), (30, 2, 4))


def rack(m, x0, x1, side, z, loaded=True):
    """Багажная полка под потолком: латунные скобы, узлы и чемоданы."""
    y = side * (IN_Y - 20)
    for d in (-14, 0, 14):
        m.box("Timber", ((x0 + x1) / 2, y + d, z), (x1 - x0, 5, 3))
    n = max(2, int((x1 - x0) // 130) + 1)
    for k in range(n):
        x = x0 + 8 + k * (x1 - x0 - 16) / (n - 1)
        m.tube("Brass", (x, side * IN_Y, z - 24), (x, y - side * 16, z - 2), 1.8, 1.8, 6)
        m.tube("Brass", (x, y - side * 18, z - 2), (x, y - side * 18, z + 10), 1.8, 1.8, 6)
    m.tube("Brass", (x0, y - side * 18, z + 10), (x1, y - side * 18, z + 10), 1.6, 1.6, 6)
    x = x0 + 24.0
    while loaded and x < x1 - 34:
        w = m.rng.uniform(34, 62)
        if m.rng.random() < 0.6:
            h = m.rng.uniform(16, 26)
            m.box(m.rng.choice(("Leather", "CabWood", "PaintTeal", "PaintRust", "Canvas")), (x + w / 2 - 17, y, z + 2 + h / 2), (w - 4, 30, h), m.rng.uniform(-4, 4))
            m.box("Coal", (x + w / 2 - 17, y - side * 16, z + h * 0.6), (12, 4, 3))
        else:
            m.blob(m.rng.choice(("Canvas", "PaintGreen", "RedCloth", "Wattle")), (x + w / 2 - 17, y, z + 14), (w / 2 - 4, 16, 14), 8, 5, 0.12)
        x += w + m.rng.uniform(4, 40)


def sconce(m, x, side, z):
    y = side * IN_Y
    m.box("Brass", (x, y - side * 2, z), (12, 4, 20))
    m.tube("Brass", (x, y - side * 4, z - 4), (x, y - side * 14, z - 2), 1.8, 1.8, 6)
    m.tube("Brass", (x, y - side * 14, z - 4), (x, y - side * 14, z + 2), 6, 7, 8)
    m.tube("Glow", (x, y - side * 14, z + 2), (x, y - side * 14, z + 18), 5, 3.4, 8)


def runner(m, x0, x1, z, w, mat, y=0.0):
    """Дорожка вдоль прохода с узором."""
    m.box(mat, ((x0 + x1) / 2, y, z + 0.8), (x1 - x0, w, 1.2))
    for s in (-1, 1):
        m.box("FurLight", ((x0 + x1) / 2, y + s * (w / 2 - 9), z + 1.2), (x1 - x0 - 10, 4, 1.2))
    n = int((x1 - x0) // 74)
    for k in range(n):
        m.box("FurLight" if k % 2 else "PaintTeal", (x0 + (k + 0.5) * (x1 - x0) / n, y, z + 1.2), (30, 30, 1.2), 45)


def vein(m, pts, r, glow=0.5):
    """Жила по точкам: тёмная плоть, внутри бирюзовый свет, по сторонам отростки."""
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        f = 1 - 0.6 * k / len(pts)
        m.tube("Flesh", p, q, r * f, r * f * 0.94, 7)
        mid = [(a + b) / 2 for a, b in zip(p, q)]
        ln = math.dist(p, q)
        d = [(b - a) / ln for a, b in zip(p, q)]
        out = (0, 0, 1) if abs(d[2]) < 0.6 else (0, -1 if p[1] > 0 else 1, 0)
        lift = [r * f * glow * 1.3 * o for o in out]
        m.tube("Vein", tuple(a + b for a, b in zip(p, lift)), tuple(a + b for a, b in zip(q, lift)), r * f * 0.42, r * f * 0.38, 5)
        side = (d[1], -d[0], 0) if abs(d[2]) < 0.6 else (1, 0, 0.3)
        s = -1 if k % 2 else 1
        tip = tuple(a + s * b * m.rng.uniform(16, 34) for a, b in zip(mid, side))
        m.tube("Flesh", tuple(mid), tip, r * f * 0.5, 0.6, 5)


def paper_lanterns(m, x0, x1, y, z, n):
    """Гирлянда красных фонарей с провисом."""
    prev = None
    for k in range(n + 1):
        t = k / n
        p = (x0 + (x1 - x0) * t, y, z - 14 * (1 - (2 * t - 1) ** 2))
        if prev:
            m.tube("Coal", prev, p, 0.8, 0.8, 4)
            c = ((prev[0] + p[0]) / 2, y, (prev[2] + p[2]) / 2 - 13)
            m.blob("RedGlow", c, (10, 10, 9), 10, 6, 0.0)
            for d in (-9, 9):
                m.tube("Coal", (c[0], y, c[2] + d - 1), (c[0], y, c[2] + d + 1), 4, 4, 8)
        prev = p


def barometer(m, y, z, r):
    """Большой барометр Резонанса на переднем торце: три цветные доли и стрелка (train-03)."""
    x = IN_X
    m.tube("Brass", (x, y, z), (x - 12, y, z), r, r, 28)
    m.tube("Paper", (x - 12, y, z), (x - 13, y, z), r * 0.86, r * 0.86, 28)
    for k in range(18):
        a0, a1 = [math.radians(-120 + 240 * (k + d) / 18.0) for d in (0.06, 0.94)]
        mat = ("PaintTeal", "FurLight", "RedCloth")[k // 6]
        pts = [(x - 14, y - rr * math.sin(a), z + rr * math.cos(a)) for a, rr in ((a0, r * 0.8), (a1, r * 0.8), (a1, r * 0.58), (a0, r * 0.58))]
        m.face(mat, pts, (x + 50, y, z))
    m.tube("Coal", (x - 16, y, z), (x - 16, y + r * 0.42, z + r * 0.56), 2, 0.6, 5)
    m.tube("Brass", (x - 12, y, z), (x - 18, y, z), 5, 5, 10)
    m.tube("Brass", (x - 5, y, z - r), (x - 5, y, D1 + 4), 3, 3, 8)
    for s in (-1, 1):
        m.tube("Brass", (x - 5, y + s * 9, z - r * 0.9), (x - 5, y + s * 9, D1 + 4), 1.8, 1.8, 6)


def ceiling_lamps(m, xs, z, y=0.0, drop=26):
    for x in xs:
        kit.lantern(m, x, y, z, drop)


# ---------------------------------------------------------------------------
# Рабочие вагоны
# ---------------------------------------------------------------------------
def service_shell(c, cloth, wood="CabWood"):
    """Общее для вагонов 1-4: филёнка, занавески, бра, полки, дорожка."""
    m = c.m
    for side in (-1, 1):
        low = [x for x in LOW_WIN if side < 0 or x > 0]
        if side < 0:
            panelling(m, D1, side, -IN_X, IN_X, [(-146, 146)], wood)
        else:
            panelling(m, D1, side, 146, IN_X, [], wood)
        panelling(m, D2, side, -IN_X, IN_X, [(-702, -244)] if side > 0 else [], wood)
        c.drapes += [(x, side, 260, 100, cloth) for x in low if c.role or side > 0 or not 300 < x < 640]     # там карта маршрута
        if c.role < 3 or side > 0:
            c.drapes += [(x, side, 585, 84, cloth) for x in UP_WIN if side < 0 or x > -200]
        for x in (180, 375, 565) + ((-180, -535) if side < 0 else ()):
            sconce(m, x, side, D1 + 150)
    runner(m, -600, -150, D1, 110, {0: "PaintGreen", 1: "RedCloth", 2: "PaintRust", 3: "Canvas"}[c.role])
    runner(m, 150, 600, D1, 110, {0: "PaintGreen", 1: "RedCloth", 2: "PaintRust", 3: "Canvas"}[c.role])
    for x in (-500, 400):
        kit.lantern(m, x, -20 if x < 0 else 0, D1 + 245, 24)


def car_kassa(c):
    """Вагон 1: касса Компании и зал ожидания; наверху карточная Дара Межевого."""
    m = c.m
    service_shell(c, "PaintGreen")
    barometer(m, -167, D1 + 172, 62)
    c.wall("ticket", "P", -320, D1)
    c.wall("pew", "P", -520, D1)
    c.wall("pew", "P", -676, D1)
    c.wall("pew", "P", 232, D1)
    c.wall("luggage", "P", 690, D1)
    c.wall("bench", "F", 238, D1)
    c.put("luggage", -640, 190, D1, -90, False)
    rack(m, 150, 330, -1, D1 + 218)
    rack(m, -770, -450, -1, D1 + 218)
    papers(m, 500, 600, 1, D1 + 92, D1 + 200, 7)
    end_papers(m, 1, 110, 236, D1 + 90, D1 + 230, 12)
    end_papers(m, -1, -236, -104, D1 + 96, D1 + 230, 10)
    vein(m, [(-110, 60, D1 + 1), (-40, 30, D1 + 1), (40, 44, D1 + 1), (110, 8, D1 + 1), (190, -30, D1 + 1)], 3.2)
    # Карточная: стол с картой, чертёжный стол, телеграф, почтовые ячейки, листы на бортах.
    z = D2
    c.put("maptable", 400, -112, z)
    c.wall(cells, "P", -230, z)
    c.wall(cells, "P", -490, z)
    c.wall("telegraph", "P", 20, z)
    c.wall("shelf", "F", 290, z)
    c.wall("desk", "F", 520, z)
    c.wall("chest", "F", 110, z)
    c.wall("desk", "F", -110, z)
    c.wall("shelf", "N", -150, z)
    c.wall("coats", "N", 60, z, False)
    c.wall("luggage", "R", -130, z)
    big_map(m, 392, -1, z + 150, 116, 96)
    big_map(m, 588, -1, z + 150, 84, 110)
    big_map(m, 30, 1, z + 180, 130, 80)
    papers(m, 590, 780, 1, z + 90, z + 260, 14)
    papers(m, -770, -700, 1, z + 90, z + 240, 6)
    end_papers(m, -1, 0, 230, z + 100, z + 260, 16)
    for k in range(7):                              # листы под потолком
        m.box("Paper", (-560 + k * 190, m.rng.uniform(-110, 60), z + 280), (110, 78, 1), m.rng.uniform(-12, 12))
    runner(m, -230, 240, z, 130, "PaintGreen", 10)
    ceiling_lamps(m, (-480, 400), z + 235, -40)


def car_tavern(c):
    """Вагон 2: таверна по ref-22; наверху библиотека ветров."""
    m = c.m
    service_shell(c, "PaintGreen")
    for x in (256, 462, 668):
        c.wall(booth, "P", x, D1)
    c.wall(potbelly, "P", -216, D1)
    c.wall("desk", "P", -640, D1)
    c.wall("buffet", "F", 664, D1)
    c.wall("barrels", "F", 224, D1)
    c.put("barrels", -650, 188, D1, -90, False)
    for side, x0, x1 in ((-1, 160, 770), (-1, -770, -300), (1, 160, 340), (1, 560, 770)):
        rack(m, x0, x1, side, D1 + 222)
    for k in range(9):                              # кружки на крюках над стойкой
        mug(m, 366 + k * 21, IN_Y - 14, D1 + 204)
    m.box("CabWood", (450, IN_Y - 14, D1 + 202), (200, 24, 4))
    end_papers(m, 1, -238, -104, D1 + 90, D1 + 235, 14)
    end_papers(m, 1, 104, 238, D1 + 120, D1 + 235, 10)
    for y in (-76, 76):
        paper_lanterns(m, 160, 770, y, D1 + 268, 7)
        paper_lanterns(m, -770, -170, y, D1 + 268, 6)
    # Жила проломила пол и ушла по борту под потолок, латунный хомут и колокольчик.
    vein(m, [(-560, -150, D1 + 1), (-566, -200, D1 + 2), (-560, -236, D1 + 20), (-546, -238, D1 + 92), (-556, -238, D1 + 168), (-540, -236, D1 + 240), (-500, -190, D1 + 276), (-430, -120, D1 + 282)], 7)
    m.box("Brass", (-550, -237, D1 + 92), (34, 12, 9))
    m.tube("Brass", (-520, -226, D1 + 170), (-520, -226, D1 + 182), 9, 4, 10)
    m.tube("Brass", (-520, -226, D1 + 182), (-520, -240, D1 + 196), 1.2, 1.2, 5)
    for k in range(7):
        a = m.rng.uniform(0, 6.28)
        m.box("Timber", (-560 + 30 * math.cos(a), -166 + 26 * math.sin(a), D1 + 3), (34, 9, 3), math.degrees(a), 10)
    # Библиотека ветров
    z = D2
    for x in range(-696, 700, 172):
        c.wall(books, "P", x, z)
    for x in (30, 290, 540):
        c.wall(books, "F", x, z)
    c.put(ladder, 190, -202, z, 90, False)
    c.put("table", 330, 20, z, 90)
    c.wall("desk", "N", 60, z)
    c.wall("pew", "F", -130, z)
    c.wall("crates", "R", -70, z)
    for x, y, yaw in ((-60, -40, 12), (-200, -60, -20), (600, -90, 6)):
        m.box("FreshWood", (x, y, z + 15), (52, 40, 30), yaw)
        m.box("Paper", (x, y, z + 32), (40, 30, 10), yaw + 6)
        c.solid("papers", x - 30, x + 30, y - 24, y + 24, z, z + 36)
    runner(m, 440, 700, z, 130, "RedCloth", 60)
    vein(m, [(-720, 20, z + 284), (-600, -20, z + 280), (-470, 10, z + 284), (-330, -40, z + 280), (-210, -10, z + 284)], 6)
    ceiling_lamps(m, (-500, 330), z + 235, -10)


def car_infirmary(c):
    """Вагон 3: лазарет Жестянщицы Агры и цех; наверху склад и молельня Отца Меди."""
    m = c.m
    service_shell(c, "Paper", "PaintCream")
    for x in (290, 470):
        c.put(limbs, x + 85, IN_Y, D1 + 10, -90, False, 1)
    m.tube("Brass", (450, 150, D1 + 292), (450, 150, D1 + 222), 2, 2, 6)            # красная лампа над столом
    m.tube("Brass", (450, 150, D1 + 222), (450, 150, D1 + 204), 8, 24, 14)
    m.tube("RedGlow", (450, 150, D1 + 204), (450, 150, D1 + 196), 18, 12, 12)
    c.wall("cupboard", "F", 216, D1)
    c.wall("washstand", "F", 620, D1)
    c.wall("jars", "P", 240, D1)
    c.wall("worktable", "P", 420, D1)
    c.put("wardbed", 640, -190, D1, 180)
    c.wall("tools", "P", -450, D1 + 14, False)
    c.wall("worktable", "P", -250, D1)
    c.wall("crates", "P", -690, D1)
    c.put("barrels", -650, 188, D1, -90, False)
    for x in (560, 720):                            # ширма у койки
        m.tube("Brass", (x, -128, D1), (x, -128, D1 + 170), 1.8, 1.8, 6)
    m.box("Paper", (640, -128, D1 + 98), (156, 1.5, 136))
    m.box("RedCloth", (640, -126.8, D1 + 98), (40, 1, 12))
    m.box("RedCloth", (640, -126.8, D1 + 98), (12, 1, 40))
    rack(m, 160, 770, -1, D1 + 222)
    end_papers(m, 1, 110, 236, D1 + 110, D1 + 230, 7)
    # Склад протезов впереди, молельня сзади.
    z = D2
    c.wall("jars", "P", 690, z)
    c.wall("jars", "P", 510, z)
    c.wall(limbs, "P", 392, z + 10, False)
    c.wall("worktable", "P", 300, z)
    c.wall("jars", "F", 290, z)
    c.wall("cupboard", "F", 450, z)
    c.wall("crates", "F", 620, z)
    c.wall(limbs, "N", 60, z + 10, False)
    c.wall("chest", "N", 60, z)
    for side in (-1, 1):                            # арка молельни
        m.box("PaintCream", (-60, side * 190, z + 140), (14, 106, 280))
        c.solid("arch", -67, -53, min(side * 137, side * 243), max(side * 137, side * 243), z, z + 280)
        m.box("Brass", (-60, side * 138, z + 140), (18, 5, 280))
    for k in range(8):
        a0, a1 = math.pi * k / 8, math.pi * (k + 1) / 8
        m.tube("Brass", (-60, 136 * math.cos(a0), z + 196 + 76 * math.sin(a0)), (-60, 136 * math.cos(a1), z + 196 + 76 * math.sin(a1)), 5, 5, 6)
    m.box("PaintCream", (-IN_X + 3, -60, z + 145), (6, 360, 290))
    bf.seal(m, (-IN_X + 14, -60, z + 178), 66, 90)
    c.put(ring_altar, -IN_X + 26, -60, z, 0, True, 0)
    for x in (-500, -380):
        c.put("pew", x, -170, z, 180)
    for y in (-200, 80):
        m.tube("Brass", (-700, y, z), (-700, y, z + 96), 4, 3, 8)
        bf.candle(m, -700, y, z + 96)
    runner(m, -640, -90, z, 90, "RedCloth", -20)
    c.wall("pew", "F", -150, z)
    ceiling_lamps(m, (-420, 420), z + 235, -60)


def car_vws(c):
    """Вагон 4: камера хранения, цеховая наковальня, Жила под решёткой; наверху четыре купе."""
    m = c.m
    service_shell(c, "Canvas")
    c.wall(lockers, "P", 250, D1)
    c.wall(lockers, "P", 424, D1)
    c.wall("luggage", "P", 660, D1)
    c.wall("luggage", "F", 230, D1)
    c.wall("crates", "F", 680, D1)
    c.wall("tools", "P", -450, D1 + 14, False)
    c.wall(ingots, "P", -250, D1)
    c.wall("barrels", "P", -650, D1)
    c.put("crates", -640, 190, D1, -90, False)
    rack(m, 540, 770, -1, D1 + 222)
    rack(m, 560, 770, 1, D1 + 222)
    end_papers(m, 1, 110, 236, D1 + 110, D1 + 230, 6)
    # Решётка вровень с полом, под ней живая Жила.
    m.box("Coal", (0, 0, D1 + 0.6), (236, 150, 0.8))
    for k in range(9):
        a = m.rng.uniform(-0.5, 0.5)
        x, y = m.rng.uniform(-90, 90), m.rng.uniform(-50, 50)
        m.tube("Vein", (x - 34 * math.cos(a), y - 34 * math.sin(a), D1 + 1.1), (x + 34 * math.cos(a), y + 34 * math.sin(a), D1 + 1.1), 1.6, 0.6, 5)
    for k in range(13):
        m.box("Brass", (-114 + k * 19, 0, D1 + 2), (4, 156, 2))
    for k in range(5):
        m.box("Brass", (0, -76 + k * 38, D1 + 2), (236, 4, 2))
    for s in (-1, 1):
        vein(m, [(s * 124, 30 * s, D1 + 1), (s * 180, 52 * s, D1 + 1), (s * 250, 40 * s, D1 + 1), (s * 300, 70 * s, D1 + 1)], 3)
    # Четыре купе вдоль бортов перрона: смолёная сосна, латунь, парусина, ниша с телескопом.
    z, wy, w = D2, -12.0, 2 * IN_X / 4
    for k, (skin, trim, cloth) in enumerate((("Timber", "FreshWood", "PaintGreen"), ("PaintCream", "Brass", "PaintRust"),
                                            ("Canvas", "Timber", "PaintTeal"), ("CabWood", "Coal", "RedCloth"))):
        x0, x1 = -IN_X + k * w, -IN_X + (k + 1) * w
        door = x1 - 70
        room_wall(c, skin, x0, x1, wy, z, 290, [(door - 46, door + 46, 0, 210)], trim)
        if k:
            m.box(skin, (x0, (wy - IN_Y) / 2, z + 145), (8, IN_Y + wy, 290))
            c.solid("partition", x0 - 4, x0 + 4, -IN_Y, wy, z, z + 290)
        leaf(m, door + 46, wy - 4, z, "CabWood" if k != 1 else "Brass", -1, -78)
        c.put("bed", x0 + 120, -IN_Y + 58, z, 0)
        c.put("chest", x0 + 10, wy - 66, z, 0, True, 0)
        c.put(trophies, x0 + 190, wy - 7, z, -90, False, 0)
        c.put("washstand", x1 - 44, -IN_Y, z, 90, True, 1)
        m.box(cloth, (x0 + 180, -90, z + 0.8), (190, 100, 1.2))
        c.drapes += [(x, -1, 585, 84, cloth) for x in UP_WIN if x0 < x < x1]
        kit.lantern(m, (x0 + x1) / 2, -120, z + 232, 34)
        if k == 1:
            bf.seal(m, (x0 + 12, -120, z + 190), 30, 90)
        elif k == 2:
            c.put(ropes, x0 + 4, -120, z + 20, 0, False, 1)
        elif k == 3:
            c.put(telescope, x1 - 130, -IN_Y + 8, z, 90, True, 0)
            papers(m, x1 - 190, x1 - 20, -1, z + 220, z + 284, 6)
        m.box("Brass", (door, wy + 8, z + 226), (30, 3, 14))
        for n in range(k + 1):
            m.box("Coal", (door - 3 * k + 6 * n, wy + 10, z + 226), (2.4, 1, 9))
        m.tube("Brass", (x0 + 60, wy + 6, z + 160), (x0 + 60, wy + 18, z + 162), 2, 2, 6)
        m.tube("Glow", (x0 + 60, wy + 18, z + 162), (x0 + 60, wy + 18, z + 178), 5, 3.4, 8)
    runner(m, -230, 760, z, 90, "RedCloth", 60)
    c.wall("pew", "F", -130, z)
    c.wall("luggage", "F", 40, z)
    c.wall("desk", "F", 290, z)
    c.wall("coats", "F", 540, z, False)
    c.wall("bench", "F", 540, z)
    c.wall("chest", "F", 700, z)


# ---------------------------------------------------------------------------
# Жилые вагоны
# ---------------------------------------------------------------------------
def room_wall(c, mat, x0, x1, y, z, h, holes, trim="Timber", solid=True):
    """Стена вдоль X с проёмами (x0, x1, низ, верх) от пола этажа. В низкий проём (низ > 0) войти нельзя."""
    m = c.m
    kit.slab_wall(m, mat, x0, x1, y, z, z + h, [(a, b, z + lo, z + hi) for a, b, lo, hi in holes], 12.0)
    for a, b, lo, hi in holes:
        for x in (a, b):
            m.box(trim, (x, y, z + (lo + hi) / 2), (10, 18, hi - lo + 8))
        m.box(trim, ((a + b) / 2, y, z + hi + 4), (b - a + 20, 18, 10))
    if not solid:
        return
    a = x0
    for d0, d1 in sorted((h0, h1) for h0, h1, lo, _ in holes if lo <= 0) + [(x1, x1)]:
        if d0 - a > 1:
            c.solid("wall", a, d0, y - 6, y + 6, z, z + h)
        a = d1
    for d0, d1, lo, hi in holes:
        if lo <= 0:
            c.solid("lintel", d0, d1, y - 6, y + 6, z + hi, z + h)


def leaf(m, x, y, z, mat, side, yaw):
    """Открытая створка: петля в (x, y), внутрь комнаты (side) на угол yaw."""
    part = Mesh(5)
    part.box(mat, (-43, 0, 103), (86, 5, 204))
    for dz in (58, 150):
        part.box("Timber", (-43, 0, dz), (62, 7, 70))
    part.box("Brass", (-78, 0, 100), (6, 12, 10))
    kit.merge(m, part, (x, y, z), -side * yaw)


TRADES = {
    "cobbler": ("САПОГИ", (cobbler,)), "sewing": ("ШВЕЯ", (sewing,)), "kitchen": ("КУХНЯ", ("range", pans)),
    "bread": ("ХЛЕБ", (bread, "worktable")), "tea": ("ЧАЙ", ("buffet",)), "laundry": ("БЕЛЬЕ", (tub,)),
    "tinker": ("ЖЕСТЬ", ("worktable", "tools")), "store": ("ЛАВКА", ("shelf", "barrels")),
}
OPEN = ("bunks", "family", "washroom", "storage", "workshop", "bunks")


def ends(c, x0, x1, y, back, z, solid=True):
    """Поперечные перегородки комнаты. У торца вагона стена уже есть."""
    for x in (x0, x1):
        if abs(x) < IN_X:
            c.m.box("Timber", (x, (y + back) / 2, z + 145), (8, abs(back - y), 290))
            if solid:
                c.solid("partition", x - 4, x + 4, min(y, back), max(y, back), z, z + 290)


def lower_room(c, x0, x1, side, what, colour):
    """Комната вдоль улицы: x0...x1, от стены улицы до борта (глубина 130 см)."""
    m, z, back = c.m, D1, side * IN_Y
    yaw = -90 * side
    y = side * STREET
    if what in TRADES:                              # прилавок на улицу, внутрь не войти
        title, goods = TRADES[what]
        ends(c, x0, x1, y, back, z, False)
        mid = (x0 + x1) / 2
        hole = (mid - 96, mid + 96, 94, 206)
        room_wall(c, "PaintCream", x0, x1, y, z, 290, [hole], solid=False)
        c.solid("shop", x0, x1, min(side * 100, back), max(side * 100, back), z, z + 290)
        m.box("FreshWood", (mid, y - side * 4, z + 94), (206, 34, 6))
        for k in range(3):
            m.box("Timber", (mid - 70 + k * 70, y - side * 8, z + 50), (60, 4, 70))
        m.box(colour, (mid, y - side * 20, z + 214), (214, 34, 4), 0, 0)
        for k in range(8):
            m.box(colour if k % 2 else "Paper", (mid - 93 + k * 26.6, y - side * 36, z + 206), (25, 2, 14))
        m.box("Coal", (mid, y - side * 8, z + 246), (len(title) * 17 + 24, 4, 30))
        kit.sign(m, title, (mid, y - side * 10, z + 246), 20, -side)
        off = 0.0
        for n, g in enumerate(goods):
            hung = g in (pans, "tools")
            at = mid if hung or len(goods) == 1 or goods[1] in (pans, "tools") else mid + (-76 if n == 0 else 84)
            c.put(g, at + off, back, z, yaw, False, 1)
        kit.lantern(m, mid + 60, side * 170, z + 226, 40)
        for k in range(4):
            mug(m, mid - 80 + k * 14 + m.rng.uniform(-3, 3), y - side * 2, z + 97)
        return
    flip = m.rng.random() < 0.5                     # дверь у одного края, вещи у другого
    door = x0 + 64 if flip else x1 - 64
    far = (door + 58, x1 - 6) if flip else (x0 + 6, door - 58)
    mid = (far[0] + far[1]) / 2
    room_wall(c, "PaintCream", x0, x1, y, z, 290, [(door - 45, door + 45, 0, 208), (mid - 40, mid + 40, 118, 186)])
    ends(c, x0, x1, y, back, z)
    for d in (-40, 0, 40):
        m.box("Timber", (mid + d, y, z + 152), (5, 14, 70))
    leaf(m, door + 45, y - side * 9, z, colour, -side, 176)
    if what == "bunks":
        c.put("bunk", mid, back - side * 54, z, 0)
        m.box("Canvas", (door, side * 175, z + 0.8), (80, 100, 1.2))
    elif what == "family":
        c.put("bed", mid, back - side * 58, z, 0)
        c.put(trophies, mid, back, z + 40, yaw, False, 1)
    elif what == "washroom":
        c.put("washstand", mid - 88, back, z, yaw, True, 1)
        c.put(tub, mid + 36, back, z, yaw, True, 1)
    elif what == "storage":
        c.put("crates", mid - 46, back, z, yaw, True, 1)
        c.put(firewood, mid + 84, back, z, yaw, True, 1)
    else:
        c.put("worktable", mid, back, z, yaw, True, 1)
        c.put("tools", mid, back, z + 14, yaw, False, 1)
    c.put("coats", door, back, z, yaw, False, 1)
    kit.lantern(m, (x0 + x1) / 2, side * 170, z + 232, 34)


def cabin(c, x0, x1, side, n):
    """Семейная каюта второго этажа: гамак, сундук, своё добро. Каждая третья заперта."""
    m, z, back, y = c.m, D2, side * IN_Y, side * HALL
    yaw, colour = -90 * side, ("PaintRust", "PaintTeal", "PaintGreen", "FreshWood")[(n + c.role) % 4]
    ends(c, x0, x1, y, back, z)
    door = x1 - 66
    if (n + c.role) % 3 == 2:
        room_wall(c, "FreshWood", x0, x1, y, z, 290, [])
        m.box(colour, (door, y - side * 8, z + 104), (88, 6, 206))
        for d in (-48, 48):
            m.box("Timber", (door + d, y - side * 8, z + 106), (9, 10, 214))
        m.box("Timber", (door, y - side * 8, z + 214), (104, 10, 10))
        m.box("Brass", (door - 32, y - side * 13, z + 100), (6, 5, 12))
        boot(m, door + 66, y - side * 18, z)
        boot(m, door + 66, y - side * 30, z)
        return
    room_wall(c, "FreshWood", x0, x1, y, z, 290, [(door - 45, door + 45, 0, 208)])
    for k in range(5):                              # занавеска вместо двери отодвинута
        m.tube(colour, (door - 42 + k * 6, y - side * 10, z + 204), (door - 40 + k * 5, y - side * 10, z + 12), 4, 5, 6)
    m.tube("Brass", (door - 50, y - side * 10, z + 205), (door + 50, y - side * 10, z + 205), 1.6, 1.6, 6)
    kind = (n * 2 + c.role) % 4
    if kind % 2:
        c.put("bunk", x0 + 114, back - side * 54, z, 0)
    else:
        c.put(hammock, x0 + 134, back, z, yaw, False, 1)
        c.put("chest", x0 + 80, back, z, yaw, True, 1)
    c.put(("washstand", "chest", "washstand", firewood)[kind], x1 - 60, back, z, yaw, True, 1)
    if kind == 1:
        bf.seal(m, (x1 - 10, side * 190, z + 170), 18, 90)
    m.box(("RedCloth", "PaintTeal", "Canvas", "PaintRust")[kind], ((x0 + x1) / 2, side * 120, z + 0.8), (170, 62, 1.2))
    kit.lantern(m, (x0 + x1) / 2, side * 150, z + 232, 34)


def car_homes(c):
    """Вагоны 5-12: улица с лавками и жильём, лестница, наверху коридор семейных кают (train-07)."""
    m, role = c.m, c.role
    colours = ("PaintRust", "PaintTeal", "PaintGreen", "RedCloth")
    trades = list(TRADES)
    shop = open_ = role * 3
    for n, (a, b, side) in enumerate(LOWER):
        if n in (1, 3, 4):                          # лавки между жилыми комнатами
            what, shop = trades[shop % len(trades)], shop + 1
        else:
            what, open_ = OPEN[open_ % len(OPEN)], open_ + 1
        lower_room(c, a, b, side, what, colours[(n + role) % 4])
    # Двор у лестницы: дрова и ящики под маршем, бельё поперёк улицы.
    c.put(firewood, -640, 238, D1, -90, False, 0)
    c.put("sacks", -560, 196, D1, -90, False)
    for x in (-430, 60, 470):
        m.tube("Wattle", (x, -98, D1 + 262), (x, 98, D1 + 262), 1.2, 1.2, 5)
        for k in range(4):
            h = m.rng.uniform(26, 42)
            m.box(m.rng.choice(("Paper", "Canvas", "RedCloth", "PaintTeal")), (x, -66 + k * 44, D1 + 261 - h / 2), (1.6, 30, h))
    for x in (-700, -180, 240, 700):
        kit.lantern(m, x, 0, D1 + 245, 24)
    for k in range(6):
        m.box("Timber", (-700 + k * 280, -20 if k < 2 else 0, D2 - 28), (16, 200, 14))
    vein(m, [(-780, 40, D1 + 1), (-690, 62, D1 + 1), (-600, 50, D1 + 1), (-500, 72, D1 + 1), (-420, 60, D1 + 1)], 3)
    # Второй этаж
    for n, (a, b, side) in enumerate(UPPER):
        cabin(c, a, b, side, n)
    runner(m, -700, 700, D2, 70, colours[role % 4], 0)
    for x in (-560, -80, 320, 680):
        kit.lantern(m, x, 0, D2 + 235, 24)
    c.drapes += [(x, s, 585, 84, colours[(i + role) % 4]) for s in (-1, 1) for i, x in enumerate(UP_WIN) if s < 0 or x > -200]


BUILD = {0: car_kassa, 1: car_tavern, 2: car_infirmary, 3: car_vws}


def make(role):
    c = Car(role)
    BUILD.get(role, car_homes)(c)
    for x, side, z, w, cloth in c.drapes:           # окна за шкафами остаются без занавесок
        if not any(x0 < x + w / 2 + 24 and x1 > x - w / 2 - 24 and max(side * y0, side * y1) > IN_Y - 6 and z0 < z + 40 and z1 > z - 50
                   for name, x0, x1, y0, y1, z0, z1 in c.solids if name not in ("partition", "wall", "lintel")):
            curtains(c.m, [x], side, z, w, 110, cloth)
    return c


# ---------------------------------------------------------------------------
# Проверка: проходы, двери, место у интерактивов
# ---------------------------------------------------------------------------
BODY = {0: [("рычаг", 590, 650, 140, 200), ("доска", 334, 466, 160, 226), ("карта", 338, 602, -244, -232)],
        1: [("стойка", 361, 539, 136, 226), ("летопись", -516, -384, -222, -160)],
        2: [("стол", 379, 521, 140, 220), ("верстак", -512, -388, -240, -140)],
        3: [("полка купе", 340, 545, 135, 244), ("наковальня", -520, -380, -240, -140)]}
FREE = {0: [(330, 660, 60, 130), (350, 590, -220, -60)], 1: [(360, 540, 60, 130), (-520, -380, -150, -60)],
        2: [(380, 520, 60, 130), (-520, -380, -130, -60)], 3: [(340, 545, 60, 130), (-520, -380, -130, -60)]}


def check(c):
    """Список ошибок расстановки."""
    bad, service = [], c.role < 4
    half = 60 if service else 92
    free = [("проход", -784, 784, -half, half, D1), ("задний проём", -784, -604, -90, 90, D1), ("передний проём", 604, 784, -90, 90, D1),
            ("низ лестницы", -250, -130, 130, 244, D1), ("верх лестницы", -784, -700, 130, 244, D2), ("марш", -700, -250, 130, 244, D2)]
    if service:
        free.append(("боковая дверь", -130, 130, -244, 244, D1))
        free += [("место интерактива",) + f + (D1,) for f in FREE[c.role]]
        free += [("интерактив " + n, a, b, d, e, D1) for n, a, b, d, e in BODY[c.role]]
    else:
        free.append(("коридор", -784, 784, -70, 70, D2))
    for name, x0, x1, y0, y1, z0, z1 in c.solids:
        if x0 < -785 or x1 > 785 or y0 < -245 or y1 > 245:
            bad.append("%s выходит за борт: x %.0f..%.0f y %.0f..%.0f" % (name, x0, x1, y0, y1))
        for what, a, b, d, e, z in free:
            if name != "lintel" and z - 5 < z0 < z + 200 and x0 < b - 1 and x1 > a + 1 and y0 < e - 1 and y1 > d + 1:
                bad.append("%s мешает: %s (x %.0f..%.0f y %.0f..%.0f)" % (name, what, x0, x1, y0, y1))
    for i, p in enumerate(c.solids):
        for q in c.solids[i + 1:]:
            if {p[0], q[0]} <= {"wall", "lintel", "partition", "shop"}:
                continue
            if min(p[2], q[2]) - max(p[1], q[1]) > 3 and min(p[4], q[4]) - max(p[3], q[3]) > 3 and min(p[6], q[6]) - max(p[5], q[5]) > 3:
                bad.append("%s и %s пересекаются у x %.0f y %.0f z %.0f" % (p[0], q[0], max(p[1], q[1]), max(p[3], q[3]), max(p[5], q[5])))
    if not walkable(c):
        bad.append("второй этаж: от лестницы нельзя дойти до переднего торца")
    return bad


def walkable(c, r=36, step=10):
    """Можно ли капсулой r дойти от верха лестницы до переднего торца второго этажа."""
    boxes = [(x0 - r, x1 + r, y0 - r, y1 + r) for _, x0, x1, y0, y1, z0, z1 in c.solids if D2 - 5 < z0 < D2 + 190]
    boxes += [(-700 - r, -242 + r, 122 - r, 244 + r)]
    ok = {(x, y) for x in range(-740, 741, step) for y in range(-200, 201, step)
          if not any(a < x < b and d < y < e for a, b, d, e in boxes)}
    todo, seen = [p for p in ok if p[0] < -735], set()
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        todo += [q for q in ((p[0] + step, p[1]), (p[0] - step, p[1]), (p[0], p[1] + step), (p[0], p[1] - step)) if q in ok and q not in seen]
    return any(p[0] > 600 for p in seen)
