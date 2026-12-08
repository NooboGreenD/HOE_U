#!/usr/bin/env python3
"""Поселения, гавань, заставы, Осколки и шпиль Капища на Province_West по планировкам tools/world/west_settlements.py (правило: docs/41 §5.4, §6.3).

Запуск при закрытом редакторе:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_west_settlements.py" -RenderOffscreen -SCCProvider=None -unattended

Порядок: выровнять землю и протоптать улицы, заполнить карту природы (лес обходит дворы), поставить дома.
Повторный запуск удаляет и ставит заново только акторы с тегом HoeSettlement. После него запустите build_west_nature.py.
Готовые модели домов не пересобираются; HOE_REBUILD_MESHES=1 собирает их заново, HOE_MESHES="Vokzal,Canopy" только часть.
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
import build_west_nature as nature  # noqa: E402
import building_meshes as bm  # noqa: E402
import buildings as bp  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import ember_meshes as em  # noqa: E402
import hill_meshes as hm  # noqa: E402
import north_meshes as nm  # noqa: E402
import shard_meshes as sm  # noqa: E402
import raw_meshes as rm  # noqa: E402
import station_meshes as stm  # noqa: E402
import west_meshes as wm  # noqa: E402
import west_settlements as ws  # noqa: E402
import west_terrain as wt  # noqa: E402

TAG = "HoeSettlement"
Mesh, M = base.Mesh, 100.0
DEEP = -260.0               # фундамент уходит в землю, чтобы на склоне не было щели


def log(msg):
    unreal.log("[SETTLE] %s" % msg)


# ---------------------------------------------------------------------------
# Модели. Дверь у домов на +X. Крыши 45-55 градусов, модуль 4 м (docs/18). Здания с интерьером собирает building_meshes.py.
# ---------------------------------------------------------------------------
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
    "SM_W05_Barn": (barn, "complex"), "SM_W05_Palisade": (palisade, "box"), "SM_W05_Gate": (gate, "complex"), "SM_W05_Well": (well, "complex"),
    "SM_W05_Beds": (beds, "none"), "SM_W05_Rack": (rack, "box"), "SM_W05_Raft": (raft, "box"), "SM_W05_Jetty": (jetty, "complex"),
    "SM_W05_Bridge": (bridge, "complex"), "SM_W05_LogSlide": (log_slide, "complex"),
}
HOUSE = bp.load()                                  # здания с интерьером: оболочка и нутро
for _k, _b in HOUSE.items():
    MESHES["SM_W05_" + _k] = (lambda b=_b: bm.shell(b), "complex")
    MESHES["SM_W05_%s_In" % _k] = (lambda b=_b: bm.inside(b), "complex")
MESHES["SM_W05_IzbaShut"] = (lambda: bm.shell(HOUSE["Izba"], True), "complex")
MESHES["SM_W05_BrickShut"] = (lambda: bm.shell(HOUSE["BrickHome"], True), "complex")
A, L, K = base.MESH_DIR + "/SM_Ashwood_", prov.MESH_DIR + "/SM_Landmark_", prov.KIT + "SM_Kit_"
PATHS = {k[7:]: nature.w.MESH_DIR + "/" + k for k in MESHES}
PATHS.update({k: A + k for k in ("Cabin", "OpenShed", "SawBench", "LogPile", "PlankStack", "TarBarrel", "LampPost", "Cart", "Stump", "LarchDead")})
PATHS.update({k[8:]: wm.MESH_DIR + "/" + k for k in list(wm.TOWN) + list(em.EMBER) + list(sm.SHARD) + list(hm.HILL) + list(nm.NORTH) + list(stm.YARD) + list(rm.WEST)})
PATHS.update(Fence=A + "WattleFence", Lookout=L + "Lookout", Kiln=L + "ClayKiln", Still=L + "Still", ShardEgg=L + "ShardEgg",
             VeinRoots=L + "VeinRootsCalm", Brazier=L + "Brazier", WaterCrane=L + "WaterCrane", StationHouse=K + "StationHouse")
MANY = ("Fence", "Palisade", "LampPost", "Stump", "Beds", "LogPile", "PlankStack", "TarBarrel", "Brazier", "Rack", "Raft", "Cart", "Quay", "Mole", "NetRack", "Stall",
        "WhiteWall", "TentCone", "TentRidge", "Campfire", "Banner", "Revetment", "Stakes", "Haystack", "Reeds", "CandleStall",
        "StoneWall", "VeinRun", "BrassFence", "RuinHouse", "Debris", "Tripod", "VeinCrates", "DryWall", "OreCart", "AshGlass", "SeaChain",
        "BrickWall", "Boardwalk", "CanalHouseA", "CanalHouseB", "PeatStack")
NO_WALK = ("Beds", "Stump", "Campfire", "Banner", "Reeds", "VeinRun", "Debris")       # сквозь эти предметы проходят
FAR = {"Palisade": 0, "LampPost": 0, "Quay": 0, "Mole": 0, "WhiteWall": 0, "TentCone": 60000, "TentRidge": 60000, "CandleStall": 60000, "Banner": 60000,
       "StoneWall": 0, "VeinRun": 70000, "RuinHouse": 90000, "Debris": 90000, "BrassFence": 40000, "DryWall": 60000, "BrickWall": 0, "Boardwalk": 0, "CanalHouseA": 0, "CanalHouseB": 0}     # откуда видно, см; 0 всегда
SEA_LEVEL = {"Quay": 330.0, "Mole": 330.0, "Lighthouse": 330.0, "Pier": 280.0, "Boat": 0.0, "Ship": 0.0, "SeaChain": 0.0, "Ferry": 0.0, "CanalBridge": 330.0, "Boardwalk": 190.0, "StiltHouse": 190.0}      # высота над морем, см
ACTORS = {"Contracts": unreal.HoeContractBoard, "CandleShop": unreal.HoeCandleStall, "VeinCut": unreal.HoeVeinCut, "LicenceDesk": unreal.HoeLicenceDesk,
          "ForgerDesk": unreal.HoeLicenceDesk, "PulseStop": unreal.HoePulseSledStop, "TideCentre": unreal.HoeSandTide,
          "DeckTavern": unreal.HoeTavernCounter, "DeckStore": unreal.HoeAuctionKiosk, "DeckContracts": unreal.HoeContractBoard, "DeckBench": unreal.HoeCraftingBench,
          "DeckInfirmary": unreal.HoeInfirmaryTable, "Shrine": unreal.HoeSynodShrine, "BrassNode": unreal.HoeResourceNode}
# Игровые предметы внутри зданий: класс и поворот, после которого предмет смотрит лицом туда, куда велит план.
INSIDE = {"@Tavern": (unreal.HoeTavernCounter, 90), "@Contracts": (unreal.HoeContractBoard, 90), "@Store": (unreal.HoeAuctionKiosk, 0),
          "@Workbench": (unreal.HoeCraftingBench, 0), "@Infirmary": (unreal.HoeInfirmaryTable, 0), "@Shrine": (unreal.HoeSynodShrine, 0)}
INSIDE_FAR = 6000.0         # дальше этого нутро здания не рисуется: снаружи видны только светящиеся окна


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
        zs = z if isinstance(z, list) else [z] * len(line)
        nature.put(c, points=[unreal.Vector(x, y, up) for (x, y), up in zip(line, zs)], half_width_cm=half * M, slope_cm=slope * M)
        carves.append(c)
    strokes = [nature.stroke([plan.to_ue(*q) for q in pts], half * M, 0.95) for pts, half in plan.streets]
    strokes += [nature.stroke(line, 320, 0.95) for line in plan.links]
    if not unreal.HoeWorldBuilderLibrary.shape_landscape(world, base.MAT_DIR + "/LI_Track", nature.grid(), carves, strokes):
        raise RuntimeError("%s: земля не выровнена" % plan.code)


def mark(a, folder):
    a.set_editor_property("tags", [TAG])
    a.set_folder_path("Settlements/" + folder)
    return a


def settle(a, z):
    """Поставить низом на землю: у игровых предметов опорная точка в середине."""
    origin, ext = a.get_actor_bounds(True)
    if ext.z < 1:                   # у верстака и алтаря коллизии нет, а начало уже внизу
        a.set_actor_location(unreal.Vector(a.get_actor_location().x, a.get_actor_location().y, z), False, True)
        return
    a.add_actor_world_offset(unreal.Vector(0, 0, z - (origin.z - ext.z)), False, True)


def light(plan, label, x, y, dz, color, candelas, radius, ground):
    glow(plan, label, (x, y, ground(x, y) + dz), color, candelas, radius, 14000.0)


def glow(plan, label, at, color, candelas, radius, far):
    a = mark(base.spawn(unreal.PointLight, label, "", at), plan.code)
    c = a.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity_units(unreal.LightUnits.CANDELAS)
    c.set_intensity(candelas)
    c.set_light_color(unreal.LinearColor(*color, 1))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(False)
    c.set_editor_property("max_draw_distance", far)
    c.set_editor_property("max_distance_fade_range", far * 0.2)


def smoke(plan, label, x, y, z, power):
    a = mark(prov.actor(unreal.HoeSmokeSource, label, "", (x, y, z)), plan.code)
    a.set_editor_property("power", power)


AMBER, CYAN = (1.0, 0.52, 0.18), (0.10, 0.90, 0.95)


def floor_level(kind, x, y, yaw, ground):
    """Здание стоит по самому высокому углу: земля не выходит сквозь пол."""
    hx, hy = ws.st.SIZE[kind]
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return max(ground(x + M * (i * hx * c - j * hy * s), y + M * (i * hx * s + j * hy * c)) for i in (-1, 0, 1) for j in (-1, 0, 1))


def furnish(plan, kind, label, meshes, x, y, z, yaw):
    """Нутро здания: мебель одной моделью, игровые предметы, свет в комнатах, фонарь у входа."""
    b = HOUSE[kind]
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def at(px, py, up):
        lx, ly = b.local(px, py)
        return x + lx * c - ly * s, y + lx * s + ly * c, z + up
    body = mark(base.place_mesh(meshes[kind + "_In"], label + "_In", "", (x, y, z), yaw), plan.code).static_mesh_component
    body.set_editor_property("ld_max_draw_distance", INSIDE_FAR)
    body.set_cast_shadow(False)
    for what, px, py, turn, n in b.items:
        if what in INSIDE:
            cls, face = INSIDE[what]
            spot = at(px, py, bm.FLOOR + b.floors[n].z)
            settle(mark(prov.actor(cls, label + "_" + what[1:], "", spot, yaw + b.turn() + turn + face), plan.code), spot[2])
    for k, (px, py, up, radius, room) in enumerate(b.lights):
        glow(plan, "%s_Room_%02d" % (label, k), at(px, py, bm.FLOOR + up - 30), CYAN if room == "vein" else AMBER, radius / 42, radius * 1.15, 4500.0)
    ex, ey = b.local(*b.entry[:2])
    glow(plan, label + "_Door", (x + (ex + 190) * c - ey * s, y + (ex + 190) * s + ey * c, z + 260), AMBER, 12, 900, 14000.0)


def build_plan(plan, meshes, ground):
    many, count = {}, {}
    for kind, u, v, yaw in plan.items:
        x, y = plan.to_ue(u, v)
        yaw, z = plan.yaw(yaw), ground(x, y)
        n = count[kind] = count.get(kind, 0) + 1
        label = "%s_%s_%02d" % (plan.code, kind, n)
        if kind in MANY and kind != "Raft":
            tilt = 0.0
            if kind == "VeinRun":                   # Жила ложится по склону
                dx, dy = 350 * math.cos(math.radians(yaw)), 350 * math.sin(math.radians(yaw))
                tilt = math.degrees(math.atan2(ground(x + dx, y + dy) - ground(x - dx, y - dy), 700))
            many.setdefault(kind, []).append((x, y, yaw, 1.0, tilt))
            continue
        if kind == "Shard":                         # Осколок ставят ориентиры
            continue
        if kind.startswith("Raw"):                  # точка добычи: начало на земле
            mark(prov.actor(unreal.HoeHarvestPoint, label, "", (x, y, z), yaw), plan.code).set_editor_property("raw_id", kind[3:])
            continue
        if kind == "Foe":
            foe = mark(prov.actor(unreal.HoeEnemySpawnPoint, label, "", (x, y, z)), plan.code)
            nature.put(foe, active_in_calm=False, max_alive=2, spawn_radius_cm=700.0, min_player_distance_cm=2500.0)
            continue
        if kind in ACTORS:
            a = mark(prov.actor(ACTORS[kind], label, "", (x, y, z), yaw), plan.code)
            if kind == "ForgerDesk":
                a.set_editor_property("forger", True)
            if kind.startswith("Deck"):                             # на галерее
                settle(a, wt.SEA + SEA_LEVEL["Boardwalk"] if plan.kind == "stilts" else plan.levels[0] + ws.st.DECK * M)
            elif kind not in ("VeinCut", "LicenceDesk", "ForgerDesk", "PulseStop", "TideCentre"):        # у этих начало уже на земле
                settle(a, z)
            continue
        pitch = 0.0
        if kind == "Raft":
            z = plan.water + 6
        elif kind in ("Jetty", "LogSlide"):
            z = plan.levels[0] + 12
        elif kind == "Bridge":                      # от берега до берега с ровным уклоном
            a, b = plan.levels[-1] + 25, plan.levels[0] + 25
            z, pitch = a + (b - a) * (v + 30) / 54.0, math.degrees(math.atan2(b - a, 5400))
        elif kind.startswith("Gallery") or kind == "Crab":
            z = plan.levels[0]
        elif kind in ("TerraceStair", "Funicular"):
            z = plan.levels[int((v - 14.0) // ws.st.TERRACE_STEP)]
        elif kind == "VeinBridge":
            z = plan.levels[0] + 14
        elif kind == "VeinPortal":
            z = plan.levels[1]
        elif kind == "StationHouse":
            z = plan.levels[0] + 70
        elif kind == "Boat" and plan.kind in ("fishers", "river"):
            z = plan.water
        elif kind in SEA_LEVEL and (kind != "Lighthouse" or plan.kind in ("harbour", "port")):
            z = wt.SEA + SEA_LEVEL[kind]
        elif kind in ws.st.BUILT:
            z = floor_level(kind, x, y, yaw, ground)
        a = mark(base.place_mesh(meshes[kind], label, "", (x, y, z), yaw), plan.code)
        if pitch:
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), True)
        if kind in HOUSE:
            furnish(plan, kind, label, meshes, x, y, z, yaw)
            if HOUSE[kind].smoke:
                (sx, sy, sz), c, s = HOUSE[kind].smoke, math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                smoke(plan, label + "_Smoke", x + sx * c - sy * s, y + sx * s + sy * c, z + sz, 0.5 if kind == "Forge" else 0.25)
        if kind == "Kiln":
            smoke(plan, label + "_Smoke", x, y, z + 470, (0.7, 0.45, 0.6)[n % 3])
            light(plan, label + "_Fire", *plan.to_ue(u, v + 4.0), 90, (1.0, 0.45, 0.12), 14, 900, ground)
        elif kind == "Lighthouse":
            glow(plan, label + "_Fire", (x, y, z + 1820), AMBER, 900, 9000, 400000.0)
            smoke(plan, label + "_Smoke", x, y, z + 1900, 0.5)
        elif kind == "StiltHouse":
            glow(plan, label + "_Door", (x + 400 * math.cos(math.radians(yaw)), y + 400 * math.sin(math.radians(yaw)), z + 230), AMBER, 14, 1100, 20000.0)
        elif kind == "PumpHouse":
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            smoke(plan, label + "_Smoke", x - 710 * c - 260 * s, y - 710 * s + 260 * c, z + 1940, 0.6)
        elif kind == "SealTower":
            glow(plan, label + "_Seal", (x + 900 * math.cos(math.radians(yaw)), y + 900 * math.sin(math.radians(yaw)), z + 4500), AMBER, 260, 3500, 300000.0)
        elif kind == "Siren":
            glow(plan, label + "_Fire", (x, y, z + 1830), (1.0, 0.12, 0.05), 60, 2500, 120000.0)
        elif kind == "Crab":
            glow(plan, label + "_Eyes", (*plan.to_ue(9, 3), z - 150), AMBER, 40, 1800, 40000.0)
            smoke(plan, label + "_Smoke", *plan.to_ue(-3, 1), z + 640, 0.8)
        elif kind == "GuildHall":
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for dy in (-1050, 350):
                smoke(plan, "%s_Smoke_%d" % (label, dy), x - 250 * c - dy * s, y - 250 * s + dy * c, z + 1980, 0.5)
            glow(plan, label + "_Door", (x + 950 * c, y + 950 * s, z + 380), AMBER, 20, 1300, 20000.0)
        elif kind == "VeinPortal":
            glow(plan, label + "_Glow", (*plan.to_ue(-11, 0), z + 300), CYAN, 60, 2200, 40000.0)
        elif kind == "VeinBridge":
            for side in (-14, 14):
                glow(plan, "%s_Glow_%d" % (label, side), (*plan.to_ue(side, 0), z - 900), CYAN, 90, 3000, 40000.0)
        elif kind == "ShardEgg":
            light(plan, label + "_Glow", *plan.to_ue(u + 3.5, v), 260, CYAN, 26, 1500, ground)
    for kind, items in sorted(many.items()):
        solid = kind not in NO_WALK
        if kind in SEA_LEVEL:
            base.height = lambda x, y, up=wt.SEA + SEA_LEVEL[kind]: up
        a = base.place_instances(meshes[kind], "%s_%s" % (plan.code, kind), "", items, solid, FAR.get(kind, 26000))
        base.height = ground
        mark(a, plan.code)
    if plan.deck_line:
        build_causeway(plan, meshes, ground)
    if plan.kind == "sprout":                       # у пятна всегда неспокойно
        for k in range(3):
            x, y = plan.to_ue(82 * math.cos(1.6 + 1.5 * k), 82 * math.sin(1.6 + 1.5 * k))
            foe = mark(prov.actor(unreal.HoeEnemySpawnPoint, "%s_Foe_%d" % (plan.code, k), "", (x, y, ground(x, y))), plan.code)
            nature.put(foe, active_in_calm=k == 0, max_alive=2, spawn_radius_cm=900.0, min_player_distance_cm=2500.0)
    if plan.kind == "ostrog":
        x, y = plan.to_ue(0, -60)
        mark(prov.actor(unreal.HoeFrontierZone, plan.code + "_Frontier", "", (x, y, ground(x, y))), plan.code)
    for k, (u, v, z) in enumerate(plan.lamps):
        light(plan, "%s_Lamp_%02d" % (plan.code, k), *plan.to_ue(u, v), z * M, AMBER, 12, 900, ground)
    log("%s «%s»: предметов %d" % (plan.code, plan.title, len(plan.items)))


def build_causeway(plan, meshes, ground):
    """Гать к шпилю и мостки через пролив: настил на 1,9 м над водой, у берегов поднимается до земли. На каждой девятой секции огни."""
    up, runs, last = plan.water + 190.0, [], None
    for x, y, yaw in plan.deck_line:
        if last is None or math.dist(last, (x, y)) > 900:
            runs.append([])
        runs[-1].append((x, y, yaw))
        last = (x, y)
    for n, run in enumerate(runs):
        ramp = min(8, max(1, len(run) // 2))
        hold = getattr(plan, "level_ends", ())          # здесь мостки встречают другой настил и не спускаются
        ends = [up if any(math.dist(q[:2], h) < 900 for h in hold) else max(ground(*q[:2]) + 8, plan.water + 60) for q in (run[0], run[-1])]

        def deck(k):
            a, b = max(0.0, 1 - k / ramp), max(0.0, 1 - (len(run) - 1 - k) / ramp)
            return up + (ends[0] - up) * a + (ends[1] - up) * b
        fires = []
        for k, (x, y, yaw) in enumerate(run):
            lo, hi = max(0, k - 0.5), min(len(run) - 1, k + 0.5)
            s = mark(base.place_mesh(meshes["Causeway"], "%s_Causeway_%d_%03d" % (plan.code, n, k), "", (x, y, deck(k)), yaw), plan.code)
            s.set_actor_rotation(unreal.Rotator(roll=0, pitch=math.degrees(math.atan2(deck(hi) - deck(lo), 600 * max(hi - lo, 0.5))), yaw=yaw), True)
            if k % 9 == 4:
                fires.append((x, y, yaw, 1.0))
                glow(plan, "%s_CausewayLight_%d_%03d" % (plan.code, n, k), (x, y, deck(k) + 330), AMBER, 22, 1500, 20000.0)
        base.height = lambda x, y: up
        a = base.place_instances(meshes["CausewayFire"], "%s_CausewayFire_%d" % (plan.code, n), "", fires, True, 0)
        base.height = ground
        if a:
            mark(a, plan.code)
    log("%s: мостки, секций %d" % (plan.code, len(plan.deck_line)))


def build_tunnel(t, a, b, meshes):
    """Туннель-Жила под хребтом: звенья по 40 м от портала до портала, у каждого устья стоянка пульс-саней со своим маршрутом."""
    axis = ws.tunnel(t, a, b)
    run = [0.0]
    for p, q in zip(axis, axis[1:]):
        run.append(run[-1] + math.dist(p, q))

    def at(d):
        i = max(0, min(len(axis) - 2, next((k for k, r in enumerate(run) if r > d), len(run)) - 1))
        f = (d - run[i]) / (run[i + 1] - run[i])
        return [axis[i][n] + (axis[i + 1][n] - axis[i][n]) * f for n in range(3)]
    first, last = 2200.0, run[-1] - 2200.0
    n = math.ceil((last - first) / hm.TUBE)
    step, chunk, high = (last - first) / n, [], {}
    for k in range(n):
        p, q = at(first + k * step), at(first + (k + 1) * step)
        x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        high[(x, y)] = (p[2] + q[2]) / 2
        chunk.append((x, y, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), 1.0, math.degrees(math.atan2(q[2] - p[2], math.dist(p[:2], q[:2])))))
    old, base.height = base.height, lambda x, y: high[(x, y)]
    for k in range(0, n, 6):
        mark(base.place_instances(meshes["VeinTube"], "Tunnel_%s_%02d" % (a.code, k // 6), "", chunk[k:k + 6], True, 0, False), "Tunnel")
    base.height = old
    way = [(*a.to_ue(22, 0), a.levels[1] + 4)] + axis + [(*b.to_ue(22, 0), b.levels[1] + 4)]
    for plan, route, even in ((a, way, True), (b, way[::-1], False)):
        stop = base.by_label(plan.code + "_PulseStop_01")
        nature.put(stop, route=[unreal.Vector(*q) for q in route], even_pulse=even)
    log("туннель %s-%s: %.0f м, звеньев %d" % (a.code, b.code, run[-1] / 100, n))


def build_cableway(t, a, b, meshes, ground):
    """Канатка через хребет: опоры, тросы, у каждой станции место посадки со своим маршрутом. Туда едут под одним тросом, обратно под другим."""
    line = ws.cable(t, a, b)
    ends = [next((plan.to_ue(*i[1:3]), math.radians(plan.yaw(i[3]))) for i in plan.items if i[0] == "CableStation") for plan in (a, b)]
    line[0], line[-1] = (*line[0][:2], floor_level("CableStation", *ends[0][0], math.degrees(ends[0][1]), ground) + 385.0), (
        *line[-1][:2], floor_level("CableStation", *ends[1][0], math.degrees(ends[1][1]), ground) + 385.0)
    yaw = math.atan2(line[-1][1] - line[0][1], line[-1][0] - line[0][0])
    for k, (x, y, z) in enumerate(line[1:-1]):
        nature.w.always_loaded(mark(base.place_mesh(meshes["CableTower"], "Cable_Tower_%02d" % k, "", (x, y, z - 96), math.degrees(yaw)), "Cableway"))
    for k, (p, q) in enumerate(zip(line, line[1:])):
        flat = math.dist(p[:2], q[:2])
        s = nature.w.always_loaded(mark(base.place_mesh(meshes["CableLine"], "Cable_Line_%02d" % k, "", p, math.degrees(yaw)), "Cableway"))
        s.set_actor_rotation(unreal.Rotator(roll=0, pitch=math.degrees(math.atan2(q[2] - p[2], flat)), yaw=math.degrees(yaw)), True)
        s.set_actor_scale3d(unreal.Vector(math.hypot(flat, q[2] - p[2]) / 100.0, 1, 1))

    def under(side, from_a):
        """Маршрут пола кабины под своим тросом; у станций он кончается на перроне."""
        nx, ny = -math.sin(yaw) * 190 * side, math.cos(yaw) * 190 * side
        f, g = 480.0 / math.dist(line[0][:2], line[1][:2]), 480.0 / math.dist(line[-2][:2], line[-1][:2])
        pts = [[line[0][n] + (line[1][n] - line[0][n]) * f for n in range(3)]] + [list(q) for q in line[1:-1]] + [[line[-1][n] + (line[-2][n] - line[-1][n]) * g for n in range(3)]]
        pts = [unreal.Vector(x + nx, y + ny, z - 314) for x, y, z in pts]
        return pts if from_a else pts[::-1]
    for plan, (spot, turn), z, route in ((a, ends[0], line[0][2], under(1, True)), (b, ends[1], line[-1][2], under(-1, False))):
        at = (spot[0] + 250 * math.cos(turn), spot[1] + 250 * math.sin(turn), z - 345)
        stop = mark(prov.actor(unreal.HoePulseSledStop, plan.code + "_CableStop", "", at, math.degrees(turn) + 180), plan.code)
        nature.put(stop, route=route, cableway=True)
    log("канатка %s-%s: опор %d" % (a.code, b.code, len(line) - 2))


def build_fires(t, plans, fires, ground):
    """Каждый огонь держит вокруг Покой (AHoeEmberPillar). Четверть кольца к приходу игрока погасла, за каждым вторым огнём в Тревогу и Явь выходят враги."""
    cx, cy = (sum(q[k] for q in fires) / len(fires) for k in (0, 1))
    foes = 0
    for k, (x, y) in enumerate(fires):
        a = prov.actor(unreal.HoeEmberPillar, "EmberRing_%02d" % k, "", (x, y, ground(x, y)), math.degrees(math.atan2(y - cy, x - cx)))
        a.set_editor_property("start_fuel_pct", 0 if k % 4 == 2 else 55 + (k * 17) % 45)
        nature.w.always_loaded(mark(a, "EmberRing"))
        gx, gy = t.lake(x + 800, y) - t.lake(x - 800, y), t.lake(x, y + 800) - t.lake(x, y - 800)
        n = math.hypot(gx, gy) or 1.0
        px, py = x + gx / n * 5200, y + gy / n * 5200
        if k % 2 == 0 and t.lake(px, py) > 2500 and t._near_rail(px, py)[0] > 2500 and all(math.dist((px, py), p.origin) > 30000 for p in plans):
            foe = prov.actor(unreal.HoeEnemySpawnPoint, "EmberFoe_%02d" % k, "", (px, py, ground(px, py)))
            nature.put(foe, active_in_calm=False, max_alive=2, spawn_radius_cm=900.0, min_player_distance_cm=2500.0)
            mark(foe, "EmberRing")
            foes += 1
    log("огней вокруг озера %d, точек врагов %d" % (len(fires), foes))


def put_landmark(mesh, label, x, y, sink, scale, ground, reach):
    """Крупный ориентир виден издалека, поэтому загружен всегда. Стоит по самой низкой земле под собой."""
    z = min(ground(x + reach * math.cos(k), y + reach * math.sin(k)) for k in range(6)) - sink
    a = nature.w.always_loaded(mark(base.place_mesh(mesh, label, "", (x, y, z)), "Landmarks"))
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    return z


def build_landmarks(t, plans, meshes, ground):
    west, spot = nature.w.west, type("Spot", (), {"code": "Landmarks"})
    done = [p.to_ue(i[1], i[2]) for p in plans for i in p.items if i[0] == "ShardEgg"]
    for k, q in enumerate(west.SHARDS):
        x, y = t.p.to_ue(*q)
        if any(math.dist((x, y), d) < 40000 for d in done):
            continue
        great, label = t.p.code(*q) == "W01", "Shard_%02d" % k
        scale = 7.7 if great else 3.0 if t.p.code(*q) in ("W04", "W02") else 1.1
        z = put_landmark(meshes["ShardEgg"], label, x, y, 100 * scale, scale, ground, 400 * scale)
        if t.lake(x, y) > 0:
            mark(base.place_mesh(meshes["VeinRoots"], label + "_Roots", "", (x, y, ground(x, y))), "Landmarks").set_actor_scale3d(
                unreal.Vector(min(scale, 5.0), min(scale, 5.0), min(scale, 3.0)))
        glow(spot, label + "_Glow", (x + 620 * scale, y, z + 500 * scale), CYAN, 26 * scale * scale, 1700 * scale, 14000.0 * scale)
        if great:                   # лес лёг вершинами от Осколка
            rng, fan = base.random.Random(71), []
            while len(fan) < 420:
                a, r = rng.uniform(0, 6.2832), math.sqrt(rng.uniform(0.09, 1.0)) * nature.GREAT_FAN * 1.04
                px, py = x + r * math.cos(a), y + r * math.sin(a)
                if t._near_river(px, py)[0] > 2400 and all(math.dist((px, py), o[:2]) > 480 for o in fan):
                    fan.append((px, py, math.degrees(a) + rng.uniform(-7, 7), rng.uniform(0.8, 1.35), rng.uniform(-87, -82)))
            base.height = lambda u, v: ground(u, v) + 45
            mark(base.place_instances(meshes["LarchDead"], label + "_Fan", "", fan, True, 90000), "Landmarks")
            base.height = ground
    for k, q in enumerate(west.ISLES):
        x, y = t.p.to_ue(*q[:2])
        z = put_landmark(meshes["Spire"], "EmberSpire_%d" % k, x, y, -120, 1.0, ground, 2600)
        glow(spot, "EmberSpire_%d_Glow" % k, (x + 3000, y, z + 1500), AMBER, 300, 6000, 300000.0)
    log("ориентиры поставлены")


def forced():
    """Какие готовые модели собрать заново. HOE_MESHES="Vokzal,Canopy": только те, в имени которых есть одна из подстрок."""
    everything = bool(os.environ.get("HOE_REBUILD_MESHES"))
    words = [w for w in os.environ.get("HOE_MESHES", "").split(",") if w]
    return lambda name: everything or any(w in name for w in words)


def dress_stations():
    """Перрон и навес каждой станции в коже её провинции."""
    for a in base.actors.get_all_level_actors():
        if isinstance(a, unreal.HoeStationHub):
            style = a.get_actor_label().replace("Station_", "")
            style = stm.name("border" if style.startswith("border") else style)
            a.set_editor_property("platform_model", "SM_Kit_Platform" + style)
            a.set_editor_property("canopy_mesh", "SM_Kit_Canopy" + style)


def clean():
    old = [a for a in base.actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    for a in old:
        base.actors.destroy_actor(a)
    log("убрано акторов: %d" % len(old))


def build():
    materials = wm.build_materials()
    again = forced()
    nature.build_meshes({k: v for k, v in MESHES.items() if again(k) or not base.eal.does_asset_exist(nature.w.MESH_DIR + "/" + k)}, materials)
    if again("") or not base.eal.does_asset_exist(wm.MESH_DIR + "/SM_West_Barrier"):
        wm.build(wm.TOWN, materials)
    elif not base.eal.does_asset_exist(wm.MESH_DIR + "/SM_West_Spire"):
        wm.build({"SM_West_Spire": wm.TOWN["SM_West_Spire"]}, materials)
    wm.build({k: v for k, v in em.EMBER.items() if again(k) or not base.eal.does_asset_exist(wm.MESH_DIR + "/" + k)}, materials)
    old, wm.MESH_DIR = wm.MESH_DIR, kit.KIT + "/Meshes"
    wm.build({k: v for k, v in em.KIT.items() if again(k) or not base.eal.does_asset_exist(wm.MESH_DIR + "/" + k)}, materials)
    wm.build({k: v for k, v in {**hm.KIT, **nm.KIT, **stm.KIT, **rm.KIT}.items() if again(k) or not base.eal.does_asset_exist(wm.MESH_DIR + "/" + k)}, materials)
    wm.build({k: v for k, v in sm.KIT.items() if again(k) or not base.eal.does_asset_exist(wm.MESH_DIR + "/" + k)}, materials)
    wm.MESH_DIR = old
    wm.build({k: v for k, v in {**hm.HILL, **nm.NORTH, **stm.YARD, **rm.WEST}.items() if again(k) or not base.eal.does_asset_exist(wm.MESH_DIR + "/" + k)}, materials)
    wm.build({k: v for k, v in sm.SHARD.items() if again(k) or not base.eal.does_asset_exist(wm.MESH_DIR + "/" + k)}, materials)
    for b in HOUSE.values():       # место трубы считает оболочка, даже если готовая модель не пересобиралась
        bm.shell(b)
    meshes = {k: base.eal.load_asset(p) for k, p in PATHS.items()}
    lost = [k for k, v in meshes.items() if v is None]
    if lost:
        raise RuntimeError("нет моделей: " + ", ".join(lost))
    t = wt.Terrain()
    plans = ws.build(t)
    fires = ws.ember_ring(t, plans)
    bad = ws.check(t, plans)
    if bad:
        raise RuntimeError("правило поселений нарушено: " + "; ".join(bad))
    world = nature.open_map()
    clean()
    dress_stations()
    for p in plans:
        shape_ground(world, p)
    log("земля выровнена")
    biome = nature.fill_map(world, t, plans, fires)
    ground = base.height = biome.get_ground_z
    for p in plans:
        build_plan(p, meshes, ground)
        sign = base.by_label("Place_Settlement_" + p.code) if p.code.startswith("S") else None
        if sign:
            sign.set_actor_location(unreal.Vector(*p.origin, ground(*p.origin)), False, True)
    code = {p.code: p for p in plans}
    build_tunnel(t, *(code[m[0]] for m in ws.MOUTHS), meshes)
    build_cableway(t, code[ws.STUZHEN[0]], code[ws.RIDGE[0]], meshes, ground)
    build_landmarks(t, plans, meshes, ground)
    build_fires(t, plans, fires, ground)
    sheet = base.by_label("Districts_West")         # новые места сразу на карте игрока
    sheet.modify()
    nature.w.build_map_sheet(sheet, t, plans)
    nature.save()


if __name__ == "__main__":
    build()
