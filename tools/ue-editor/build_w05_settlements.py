#!/usr/bin/env python3
"""Поселения Province_W05 по планировкам tools/world/w05_settlements.py (правило: docs/21 §5.4).

Запуск при закрытом редакторе:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_w05_settlements.py" -RenderOffscreen -SCCProvider=None -unattended

Порядок: выровнять землю и протоптать улицы, заполнить карту природы (лес обходит дворы), поставить дома.
Повторный запуск удаляет и ставит заново только акторы с тегом HoeSettlement. После него запустите build_w05_nature.py.
"""
import math
import os
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_kit_meshes as kit  # noqa: E402
import build_province_ashwood as prov  # noqa: E402
import build_w05_nature as nature  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import w05_settlements as ws  # noqa: E402
import w05_terrain as wt  # noqa: E402

TAG = "HoeSettlement"
Mesh, M = base.Mesh, 100.0
DEEP = -260.0               # фундамент уходит в землю, чтобы на склоне не было щели


def log(msg):
    unreal.log("[SETTLE] %s" % msg)


# ---------------------------------------------------------------------------
# Модели. Дверь у домов на +X. Крыши 45-55 градусов, модуль 4 м (docs/18).
# ---------------------------------------------------------------------------
def turn(m):
    """Повернуть модель на 90 градусов: конёк вдоль Y."""
    for pos, nrm, _, _ in m.parts.values():
        pos[:] = [(-p[1], p[0], p[2]) for p in pos]
        nrm[:] = [(-n[1], n[0], n[2]) for n in nrm]
    return m


def window(m, x, y, z, axis, out, w=74, h=92):
    size = (8, w, h) if axis == "x" else (w, 8, h)
    m.box("Glow", (x, y, z), size)
    e = 4 * out
    at = (x + e, y, z) if axis == "x" else (x, y + e, z)
    m.box("FreshWood", at, (8, 6, h + 8) if axis == "x" else (6, 8, h + 8))
    m.box("FreshWood", at, (8, w + 8, 6) if axis == "x" else (w + 8, 8, 6))


def framed(m, lx, ly, z0, z1, wall="PaintCream"):
    """Этаж фахверка: светлые панели, тёмные стойки, раскосы."""
    mid, h = (z0 + z1) / 2, z1 - z0
    m.box(wall, (0, 0, mid), (lx - 14, ly - 14, h))
    for axis, length, half in (("x", lx, ly / 2), ("y", ly, lx / 2)):
        n = max(2, round(length / 200))
        for s in (-1, 1):
            for k in range(n + 1):
                q = -length / 2 + k * length / n
                m.box("Timber", (q, s * half, mid) if axis == "x" else (s * half, q, mid), (20, 20, h))
                if k in (0, n - 1):
                    c = q + length / n / 2
                    deg = math.degrees(math.atan2(h - 20, length / n)) * (1 if k == 0 else -1)
                    at = (c, s * (half - 1), mid) if axis == "x" else (s * (half - 1), c, mid)
                    m.box("Timber", at, (math.hypot(h - 30, length / n - 10), 14, 14), 0 if axis == "x" else 90, deg)
            for z in (z0 + 9, z1 - 9):
                m.box("Timber", (0, s * half, z) if axis == "x" else (s * half, 0, z), (lx + 20, 22, 18) if axis == "x" else (22, ly + 20, 18))


def gables(m, lx, ly, top, rise):
    for s in (-1, 1):
        x = s * (lx / 2 - 4)
        m.face("PaintCream", [(x, -ly / 2, top - 4), (x, ly / 2, top - 4), (x, 0, top + rise - 8)], (0, 0, top))
        m.box("Timber", (s * lx / 2, 0, top + rise * 0.42), (16, ly * 0.56, 16))
        m.box("Timber", (s * lx / 2, 0, top + rise * 0.45), (16, 18, rise * 0.9))
        window(m, s * (lx / 2 + 2), ly * 0.11, top + rise * 0.2, "x", s, 50, 60)


def chimney(m, x, y, z0, z1):
    m.box("Brick", (x, y, (z0 + z1) / 2), (84, 84, z1 - z0))
    m.box("Stone", (x, y, z1 + 6), (104, 104, 16))
    m.tube("Brass", (x, y, z1), (x, y, z1 + 60), 20, 17, 10)
    kit.ring(m, "BlackMetal", (x, y, z1 + 50), 21, 4, 12)


def house(seed=81, lx=780.0, ly=620.0):
    """Фахверковый дом ремесленника: каменный цоколь, паровая труба с латунью."""
    m = Mesh(seed)
    m.box("Stone", (0, 0, (DEEP + 60) / 2), (lx + 30, ly + 30, 60 - DEEP))
    framed(m, lx, ly, 60, 330)
    gables(m, lx, ly, 330, ly / 2 * 1.2)
    base.gable_roof(m, lx, ly, 330, ly / 2 * 1.2, 60)
    chimney(m, -190, 120, 330, 830)
    fx = lx / 2
    m.box("Timber", (fx + 10, 0, 160), (14, 104, 205))
    m.box("Brass", (fx + 19, 34, 155), (6, 10, 22))
    m.box("Stone", (fx + 60, 0, 10), (110, 170, 80))
    m.box("Stone", (fx + 130, 0, -12), (60, 170, 60))
    for y in (-200, 200):
        window(m, fx + 8, y, 205, "x", 1)
    for s in (-1, 1):
        for x in (-200, 160):
            window(m, x, s * (ly / 2 + 8), 205, "y", s)
    m.tube("Brass", (fx - 40, ly / 2 + 24, 70), (fx - 40, ly / 2 + 24, 330), 9, 9, 8)    # паровой стояк
    m.tube("Brass", (fx - 40, ly / 2 + 24, 330), (fx - 170, ly / 2 + 24, 345), 9, 9, 8)
    return m


def public_house(seed, lx, ly, floors, cloth, sign):
    """Общественный дом вдоль улицы: крыльцо под навесом, цветной стяг и знак над дверью. Длинная сторона по Y."""
    m = Mesh(seed)                                  # строится с коньком по X, дверь на -Y, потом поворот
    top = 60.0 + 290 * floors
    m.box("Stone", (0, 0, (DEEP + 60) / 2), (lx + 30, ly + 30, 60 - DEEP))
    for f in range(floors):
        grow = 36.0 * f
        framed(m, lx + grow, ly + grow, 60 + 290 * f, 60 + 290 * (f + 1))
        for x in range(int(-lx / 2 + 130), int(lx / 2 - 60), 200):
            for s in (-1, 1):
                if s > 0 or f or abs(x) > 130:
                    window(m, x, s * ((ly + grow) / 2 + 8), 215 + 290 * f, "y", s)
    rise = ly / 2 * 1.15
    gables(m, lx, ly, top, rise)
    base.gable_roof(m, lx, ly, top, rise, 70)
    chimney(m, lx * 0.28, 90, top, top + rise + 150)
    fy = -ly / 2
    m.box("Timber", (0, fy - 10, 170), (150, 14, 220))
    m.box("Brass", (0, fy - 18, 170), (6, 6, 214))
    m.box("Stone", (0, fy - 70, 12), (320, 130, 76))
    m.box("Stone", (0, fy - 150, -10), (320, 50, 60))
    for s in (-1, 1):
        m.box("Timber", (s * 150, fy - 125, 190), (20, 20, 300))
        kit.lantern(m, s * 118, fy - 125, 290, 34)
        m.box(cloth, (s * 230, fy - 26 - 18 * (floors - 1), 330 + 100 * (floors - 1)), (74, 5, 230))
        m.box("Brass", (s * 230, fy - 26 - 18 * (floors - 1), 448 + 100 * (floors - 1)), (90, 8, 8))
    m.face("Timber", [(-190, fy, 400), (190, fy, 400), (190, fy - 170, 330), (-190, fy - 170, 330)], (0, fy, 100), 0.8)
    m.face("Timber", [(-190, fy, 392), (190, fy, 392), (190, fy - 170, 322), (-190, fy - 170, 322)], (0, fy, 900), 0.5)
    sign(m, fy - 182, 350)
    return turn(m)


def mug(m, y, z):
    m.tube("Brass", (0, y, z), (0, y, z + 56), 24, 27, 12)
    m.tube("Paper", (0, y, z + 56), (0, y, z + 68), 29, 24, 12)
    kit.ring(m, "Brass", (32, y, z + 30), 17, 4, 12, "y")


def scales(m, y, z):
    m.tube("Brass", (0, y, z), (0, y, z + 76), 5, 4, 6)
    m.box("Brass", (0, y, z + 70), (120, 6, 6))
    for s in (-1, 1):
        m.tube("Steel", (s * 56, y, z + 70), (s * 56, y, z + 28), 1.5, 1.5, 4)
        m.tube("Brass", (s * 56, y, z + 18), (s * 56, y, z + 28), 10, 26, 10)


def flask(m, y, z):
    m.blob("Vein", (0, y, z + 24), (26, 16, 24), 10, 6, 0.02)
    m.tube("Brass", (0, y, z + 44), (0, y, z + 74), 9, 9, 8)
    m.tube("Brass", (0, y, z + 72), (0, y, z + 80), 14, 14, 8)


def barn():
    m = Mesh(86)
    lx, ly, wall = 1180.0, 820.0, 360.0
    m.box("Stone", (0, 0, (DEEP + 40) / 2), (lx + 20, ly + 20, 40 - DEEP))
    m.box("Timber", (0, 0, 40 + wall / 2), (lx - 12, ly - 12, wall))
    for k in range(int(lx // 34)):
        for s in (-1, 1):
            m.box("Timber", (-lx / 2 + 17 + k * 34, s * ly / 2, 40 + wall / 2), (31, 8, wall))
    for k in range(int(ly // 34)):
        for s in (-1, 1):
            m.box("Timber", (s * lx / 2, -ly / 2 + 20 + k * 34, 40 + wall / 2), (8, 31, wall))
    top, rise = 40 + wall, ly / 2 * 1.05
    for s in (-1, 1):
        m.face("Timber", [(s * lx / 2, -ly / 2, top - 4), (s * lx / 2, ly / 2, top - 4), (s * lx / 2, 0, top + rise - 6)], (0, 0, top))
    base.gable_roof(m, lx, ly, top, rise, 60)
    for s in (-1, 1):
        m.box("FreshWood", (lx / 2 + 8, s * 96, 190), (10, 186, 300))
        m.box("Timber", (lx / 2 + 15, s * 96, 190), (6, 250, 18), 90, 0)
        m.box("Steel", (lx / 2 + 16, s * 170, 280), (5, 50, 8))
    m.box("Wattle", (lx / 2 + 6, 0, top + rise * 0.35), (10, 130, 130))
    return m


def palisade():
    m = Mesh(87)
    for k in range(10):
        x, h, r = -180 + k * 40, m.rng.uniform(330, 375), m.rng.uniform(18, 21)
        m.tube("Timber", (x, 0, -200), (x + m.rng.uniform(-4, 4), m.rng.uniform(-4, 4), h), r, r * 0.9, 7)
        m.tube("FreshWood", (x, 0, h), (x, 0, h + 46), r * 0.9, 1.5, 7)
    for z in (110, 260):
        m.box("Timber", (0, 24, z), (404, 12, 20))
    return m


def gate():
    """Ворота: проезд вдоль X, створки открыты наружу."""
    m = Mesh(88)
    for s in (-1, 1):
        for x in (-110, 110):
            m.tube("Timber", (x, s * 330, -200), (x, s * 330, 560), 24, 20, 8)
        m.box("Stone", (0, s * 330, 20), (310, 90, 110))
        m.box("Timber", (0, s * 330, 250), (200, 30, 420))
        kit.lantern(m, 150, s * 300, 330, 40)
        for k in range(6):
            m.box("FreshWood" if k % 3 == 0 else "Timber", (150 + k * 46, s * 310, 180), (43, 14, 330))
        for z in (80, 280):
            m.box("BlackMetal", (265, s * 300, z), (280, 8, 14))
    for x in (-110, 110):
        m.box("Timber", (x, 0, 520), (26, 760, 30))
    for k in range(7):
        m.box("Timber", (-120 + k * 40, 0, 545), (37, 740, 10))
    for s in (-1, 1):
        m.box("Timber", (0, s * 360, 600), (260, 10, 80))
        m.box("Timber", (s * 130, 0, 600), (10, 730, 80))
    for y in (-140, 0, 140):                        # латунное солнце станции над проездом
        m.box("RedCloth", (124, y, 455), (4, 80, 100))
    kit.ring(m, "Brass", (140, 0, 610), 44, 7, 18, "x")
    return m


def well():
    """Колодец с журавлём: вертикаль двора."""
    m = Mesh(89)
    m.tube("Stone", (0, 0, -80), (0, 0, 85), 108, 100, 12)
    m.tube("Water", (0, 0, 84), (0, 0, 87), 76, 76, 12)
    for k in range(4):
        m.box("Timber", (95 * math.cos(k * math.pi / 2), 95 * math.sin(k * math.pi / 2), 92), (40, 200, 14), 90 * k)
    m.tube("Timber", (-230, 0, -80), (-230, 0, 420), 17, 13, 8)
    m.tube("FreshWood", (-520, 0, 210), (30, 0, 640), 12, 7, 7)
    m.box("Stone", (-505, 0, 200), (70, 60, 60))
    m.tube("Steel", (30, 0, 640), (30, 0, 190), 1.8, 1.8, 4)
    m.tube("FreshWood", (30, 0, 150), (30, 0, 190), 17, 21, 10)
    kit.ring(m, "Brass", (30, 0, 184), 21, 2, 10)
    m.box("Brass", (-230, 0, 420), (36, 36, 12))
    return m


def beds():
    m = Mesh(90)
    for row in range(3):
        y = -160 + row * 160
        m.box("Soil", (0, y, 4), (600, 100, 40))
        for s in (-1, 1):
            m.box("Wattle", (0, y + s * 53, 6), (610, 7, 50))
            m.box("Wattle", (s * 303, y, 6), (7, 110, 50))
        for k in range(11):
            x = -265 + k * 53
            if row == 1:
                m.blob("PaintGreen", (x, y + m.rng.uniform(-8, 8), 36), (20, 20, 15), 6, 4, 0.2)
            else:
                for _ in range(3):
                    a, b = m.rng.uniform(-14, 14), m.rng.uniform(-14, 14)
                    m.tube("Grass", (x, y, 20), (x + a, y + b, m.rng.uniform(52, 84)), 4, 1, 3)
    return m


def rack():
    """Сушилка: козлы, жерди, вяленая рыба и пучки трав."""
    m = Mesh(91)
    for x in (-200, 200):
        for s in (-1, 1):
            m.tube("Timber", (x, s * 70, -40), (x, -s * 8, 230), 7, 6, 6)
    for y, z in ((0, 212), (-34, 130), (34, 130)):
        m.tube("FreshWood", (-230, y, z), (230, y, z), 5, 5, 6)
    for k in range(13):
        x = -180 + k * 30
        m.tube("FurLight" if k % 3 else "Grass", (x, 0, 208), (x + 3, 0, 208 - m.rng.uniform(40, 62)), 2, 7, 5)
        m.tube("Grass", (x, 34, 127), (x, 36, 92), 2, 8, 5)
    return m


def raft():
    m = Mesh(92)
    for k in range(9):
        m.tube("Bark", (-390 + m.rng.uniform(-30, 30), -152 + k * 38, 2), (390 + m.rng.uniform(-30, 30), -152 + k * 38, 2), 20, 17, 8, "FreshWood")
    for x in (-270, 0, 270):
        m.box("Timber", (x, 0, 26), (20, 340, 10))
    m.tube("FreshWood", (-240, 90, 34), (-520, 130, 10), 6, 5, 6)
    m.box("Timber", (-240, 90, 40), (14, 14, 60))
    return m


def jetty():
    """Причал: X к воде."""
    m = Mesh(93)
    for k in range(46):
        m.box("FreshWood" if k % 7 == 0 else "Timber", (-900 + k * 36, 0, 6), (33, 240, 8))
    for k in range(6):
        for s in (-1, 1):
            m.tube("Timber", (-860 + k * 310, s * 112, -620), (-860 + k * 310, s * 112, 70 if k % 2 else 4), 13, 12, 7)
    for s in (-1, 1):
        m.box("Timber", (-90, s * 100, -8), (1640, 16, 20))
    m.box("Timber", (740, 0, -30), (12, 220, 60))
    m.tube("Steel", (690, 0, 10), (690, 0, 48), 12, 16, 8)
    return m


def bridge():
    """Секция моста 6 м вдоль X."""
    m = Mesh(94)
    for k in range(17):
        m.box("FreshWood" if k % 6 == 0 else "Timber", (-288 + k * 36, 0, 2), (33.5, 360, 10))
    for s in (-1, 1):
        m.box("Timber", (0, s * 140, -22), (604, 26, 36))
        m.box("Timber", (0, s * 172, 104), (604, 12, 14))
        m.box("Timber", (0, s * 172, 58), (604, 8, 10))
        for x in (-290, 0):
            m.box("Timber", (x, s * 172, 50), (16, 16, 116))
        m.tube("Timber", (-290, s * 230, -900), (-290, s * 130, -30), 18, 15, 8)
    m.box("Timber", (-290, 0, -46), (26, 400, 26))
    m.box("Timber", (-290, 0, -260), (16, 370, 16), 0)
    return m


def log_slide():
    """Спуск брёвен: X к воде, верх на уровне берега."""
    m = Mesh(95)
    deg = -math.degrees(math.atan2(330, 1400))
    for s in (-1, 0, 1):
        m.box("Timber", (150, s * 190, -95), (1440, 26, 26), 0, deg)
    for k in range(8):
        x = -500 + k * 185
        m.box("Timber", (x, 0, 45 - (x + 550) * 330 / 1400), (22, 460, 18))
    for k, x in enumerate((-470, -200, 180, 560)):
        m.tube("Bark", (x, -300, 92 - (x + 550) * 330 / 1400), (x, 300, 92 - (x + 550) * 330 / 1400), 30, 25, 9, "FreshWood")
    for s in (-1, 1):
        m.tube("Timber", (-560, s * 260, -80), (-560, s * 260, 190), 15, 13, 7)
    return m


MESHES = {
    "SM_W05_House": (house, "complex"),
    "SM_W05_Tavern": (lambda: public_house(83, 1500, 900, 2, "PaintRust", mug), "complex"),
    "SM_W05_Store": (lambda: public_house(84, 1100, 800, 1, "PaintGreen", scales), "complex"),
    "SM_W05_Infirmary": (lambda: public_house(85, 740, 780, 1, "PaintTeal", flask), "complex"),
    "SM_W05_Barn": (barn, "complex"), "SM_W05_Palisade": (palisade, "box"), "SM_W05_Gate": (gate, "complex"), "SM_W05_Well": (well, "complex"),
    "SM_W05_Beds": (beds, "none"), "SM_W05_Rack": (rack, "box"), "SM_W05_Raft": (raft, "box"), "SM_W05_Jetty": (jetty, "complex"),
    "SM_W05_Bridge": (bridge, "complex"), "SM_W05_LogSlide": (log_slide, "complex"),
}
A, L, K = base.MESH_DIR + "/SM_Ashwood_", prov.MESH_DIR + "/SM_Landmark_", prov.KIT + "SM_Kit_"
PATHS = {k[7:]: nature.w.MESH_DIR + "/" + k for k in MESHES}
PATHS.update({k: A + k for k in ("Cabin", "OpenShed", "SawBench", "LogPile", "PlankStack", "TarBarrel", "LampPost", "Cart", "Stump")})
PATHS.update(Fence=A + "WattleFence", Chapel=L + "Chapel", Lookout=L + "Lookout", Kiln=L + "ClayKiln", Still=L + "Still", ShardEgg=L + "ShardEgg",
             VeinRoots=L + "VeinRootsCalm", Brazier=L + "Brazier", WaterCrane=L + "WaterCrane", StationHouse=K + "StationHouse")
MANY = ("Fence", "Palisade", "LampPost", "Stump", "Beds", "LogPile", "PlankStack", "TarBarrel", "Brazier", "Rack", "Raft", "Cart")
ACTORS = {"Contracts": unreal.HoeContractBoard, "Shrine": unreal.HoeSynodShrine, "Workbench": unreal.HoeCraftingBench}
# Прилавок у крыльца общественного дома: класс, отступ вперёд от двери и вбок, м.
SERVICE = {"Tavern": (unreal.HoeTavernCounter, 6.6, 3.6), "Store": (unreal.HoeAuctionKiosk, 5.6, 3.4), "Infirmary": (unreal.HoeInfirmaryTable, 5.8, 3.0)}


# ---------------------------------------------------------------------------
# Сборка
# ---------------------------------------------------------------------------
def shape_ground(world, plan):
    carves = []
    for (pts, half, slope), z in zip(plan.pads, plan.levels):
        line = [plan.to_ue(*q) for q in pts]
        if len(line) == 1:
            line.append((line[0][0] + 10, line[0][1]))
        c = unreal.HoeCarveLine()
        nature.put(c, points=[unreal.Vector(x, y, z) for x, y in line], half_width_cm=half * M, slope_cm=slope * M)
        carves.append(c)
    strokes = [nature.stroke([plan.to_ue(*q) for q in pts], half * M, 0.95) for pts, half in plan.streets]
    if not unreal.HoeWorldBuilderLibrary.shape_landscape(world, base.MAT_DIR + "/LI_Track", nature.grid(), carves, strokes):
        raise RuntimeError("%s: земля не выровнена" % plan.code)


def mark(a, folder):
    a.set_editor_property("tags", [TAG])
    a.set_folder_path("Settlements/" + folder)
    return a


def settle(a, z):
    """Поставить низом на землю: у игровых предметов опорная точка в середине."""
    origin, ext = a.get_actor_bounds(True)
    a.add_actor_world_offset(unreal.Vector(0, 0, z - (origin.z - ext.z)), False, True)


def light(plan, label, x, y, dz, color, candelas, radius, ground):
    a = mark(base.spawn(unreal.PointLight, label, "", (x, y, ground(x, y) + dz)), plan.code)
    c = a.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity_units(unreal.LightUnits.CANDELAS)
    c.set_intensity(candelas)
    c.set_light_color(unreal.LinearColor(*color, 1))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(False)
    c.set_editor_property("max_draw_distance", 14000.0)
    c.set_editor_property("max_distance_fade_range", 3000.0)


def smoke(plan, label, x, y, z, power):
    a = mark(prov.actor(unreal.HoeSmokeSource, label, "", (x, y, z)), plan.code)
    a.set_editor_property("power", power)


AMBER, CYAN = (1.0, 0.52, 0.18), (0.10, 0.90, 0.95)


def build_plan(plan, meshes, ground):
    many, count = {}, {}
    for kind, u, v, yaw in plan.items:
        x, y = plan.to_ue(u, v)
        yaw, z = plan.yaw(yaw), ground(x, y)
        n = count[kind] = count.get(kind, 0) + 1
        label = "%s_%s_%02d" % (plan.code, kind, n)
        if kind in MANY and kind != "Raft":
            many.setdefault(kind, []).append((x, y, yaw, 1.0))
            continue
        if kind in ACTORS:
            settle(mark(prov.actor(ACTORS[kind], label, "", (x, y, z), yaw), plan.code), z)
            continue
        pitch = 0.0
        if kind == "Raft":
            z = plan.water + 6
        elif kind in ("Jetty", "LogSlide"):
            z = plan.levels[0] + 12
        elif kind == "Bridge":                      # от берега до берега с ровным уклоном
            a, b = plan.levels[3] + 25, plan.levels[0] + 25
            z, pitch = a + (b - a) * (v + 30) / 54.0, math.degrees(math.atan2(b - a, 5400))
        elif kind == "StationHouse":
            z = plan.levels[0] + 70
        a = mark(base.place_mesh(meshes[kind], label, "", (x, y, z), yaw), plan.code)
        if pitch:
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), True)
        if kind in SERVICE:
            cls, ahead, side = SERVICE[kind]
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            sx, sy = x + M * (ahead * c - side * s), y + M * (ahead * s + side * c)
            settle(mark(prov.actor(cls, label + "_Counter", "", (sx, sy, z), yaw), plan.code), ground(sx, sy))
            light(plan, label + "_Light", x + M * (ahead + 0.5) * c, y + M * (ahead + 0.5) * s, 300, AMBER, 20, 1100, ground)
        if kind == "Kiln":
            smoke(plan, label + "_Smoke", x, y, z + 470, (0.7, 0.45, 0.6)[n % 3])
            light(plan, label + "_Fire", *plan.to_ue(u, v + 4.0), 90, (1.0, 0.45, 0.12), 14, 900, ground)
        elif kind in ("Tavern", "Infirmary"):
            h = {"Tavern": 1310.0, "Infirmary": 1000.0}[kind]
            smoke(plan, label + "_Smoke", x, y, z + h, 0.25)
        elif kind == "ShardEgg":
            light(plan, label + "_Glow", *plan.to_ue(u + 3.5, v), 260, CYAN, 26, 1500, ground)
    for kind, items in sorted(many.items()):
        solid = kind not in ("Beds", "Stump")
        a = base.place_instances(meshes[kind], "%s_%s" % (plan.code, kind), "", items, solid, 0 if kind in ("Palisade", "LampPost") else 26000)
        mark(a, plan.code)
    for k, (u, v, z) in enumerate(plan.lamps):
        light(plan, "%s_Lamp_%02d" % (plan.code, k), *plan.to_ue(u, v), z * M, AMBER, 12, 900, ground)
    log("%s «%s»: предметов %d" % (plan.code, plan.title, len(plan.items)))


def clean():
    """Прежние дома по спирали и прошлая сборка."""
    codes = tuple(s[0] + "_Cabin_" for s in ws.w05.SETTLEMENTS)
    old = [a for a in base.actors.get_all_level_actors() if a.actor_has_tag(TAG) or a.get_actor_label().startswith(codes)]
    for a in old:
        base.actors.destroy_actor(a)
    log("убрано акторов: %d" % len(old))


def build():
    materials = {s: base.eal.load_asset("%s/%s" % (base.MAT_DIR, v[0])) for s, v in base.SURFACES.items()}
    materials.update({s: base.eal.load_asset("%s/Materials/%s" % (kit.KIT, v[0])) for s, v in kit.SURFACES.items()})
    nature.build_meshes(MESHES, materials)
    meshes = {k: base.eal.load_asset(p) for k, p in PATHS.items()}
    lost = [k for k, v in meshes.items() if v is None]
    if lost:
        raise RuntimeError("нет моделей: " + ", ".join(lost))
    t = wt.Terrain()
    plans = ws.build(t)
    bad = ws.check(t, plans)
    if bad:
        raise RuntimeError("правило поселений нарушено: " + "; ".join(bad))
    world = nature.open_map()
    clean()
    for p in plans:
        shape_ground(world, p)
    log("земля выровнена")
    biome = nature.fill_map(world, t, plans)
    ground = base.height = biome.get_ground_z
    for p in plans:
        build_plan(p, meshes, ground)
        sign = base.by_label("Place_Settlement_" + p.code) if p.code.startswith("S") else None
        if sign:
            sign.set_actor_location(unreal.Vector(*p.origin, ground(*p.origin)), False, True)
    nature.save()


if __name__ == "__main__":
    build()
