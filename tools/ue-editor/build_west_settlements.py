#!/usr/bin/env python3
"""Поселения, гавань, заставы, Осколки и шпиль Капища на Province_West по планировкам tools/world/west_settlements.py (правило: docs/41 §5.4, §6.3).

Запуск при закрытом редакторе:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_west_settlements.py" -RenderOffscreen -SCCProvider=None -unattended

Порядок: выровнять землю и протоптать улицы, заполнить карту природы (лес обходит дворы), поставить дома.
Повторный запуск удаляет и ставит заново только акторы с тегом HoeSettlement. После него запустите build_west_nature.py.
Готовые модели домов не пересобираются; HOE_REBUILD_MESHES=1 собирает их заново.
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
A, L, K = base.MESH_DIR + "/SM_Ashwood_", prov.MESH_DIR + "/SM_Landmark_", prov.KIT + "SM_Kit_"
PATHS = {k[7:]: nature.w.MESH_DIR + "/" + k for k in MESHES}
PATHS.update({k: A + k for k in ("Cabin", "OpenShed", "SawBench", "LogPile", "PlankStack", "TarBarrel", "LampPost", "Cart", "Stump", "LarchDead")})
PATHS.update({k[8:]: wm.MESH_DIR + "/" + k for k in wm.TOWN})
PATHS.update(Fence=A + "WattleFence", Lookout=L + "Lookout", Kiln=L + "ClayKiln", Still=L + "Still", ShardEgg=L + "ShardEgg",
             VeinRoots=L + "VeinRootsCalm", Brazier=L + "Brazier", WaterCrane=L + "WaterCrane", StationHouse=K + "StationHouse")
MANY = ("Fence", "Palisade", "LampPost", "Stump", "Beds", "LogPile", "PlankStack", "TarBarrel", "Brazier", "Rack", "Raft", "Cart", "Quay", "Mole", "NetRack", "Stall")
SEA_LEVEL = {"Quay": 330.0, "Mole": 330.0, "Lighthouse": 330.0, "Pier": 280.0, "Boat": 0.0, "Ship": 0.0}      # высота над морем, см
ACTORS = {"Contracts": unreal.HoeContractBoard}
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
        elif kind in SEA_LEVEL:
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
        elif kind == "ShardEgg":
            light(plan, label + "_Glow", *plan.to_ue(u + 3.5, v), 260, CYAN, 26, 1500, ground)
    for kind, items in sorted(many.items()):
        solid = kind not in ("Beds", "Stump")
        if kind in SEA_LEVEL:
            base.height = lambda x, y, up=wt.SEA + SEA_LEVEL[kind]: up
        a = base.place_instances(meshes[kind], "%s_%s" % (plan.code, kind), "", items, solid, 0 if kind in ("Palisade", "LampPost", "Quay", "Mole") else 26000)
        base.height = ground
        mark(a, plan.code)
    for k, (u, v, z) in enumerate(plan.lamps):
        light(plan, "%s_Lamp_%02d" % (plan.code, k), *plan.to_ue(u, v), z * M, AMBER, 12, 900, ground)
    log("%s «%s»: предметов %d" % (plan.code, plan.title, len(plan.items)))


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
        scale = 7.7 if great else 1.1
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
    # Кольцо огней-молелен вдоль берега: от него имя края.
    line, fires, run = [t.p.to_ue(*q) for q in west.LAKE], [], 0.0
    for a, b in zip(line, line[1:] + line[:1]):
        seg = math.dist(a, b)
        while run < seg:
            x, y = a[0] + (b[0] - a[0]) * run / seg, a[1] + (b[1] - a[1]) * run / seg
            run += 42000
            near = [(x + 3200 * math.cos(c), y + 3200 * math.sin(c)) for c in (n * 0.2618 for n in range(24))]
            x, y = max(near, key=lambda u: t.lake(*u))
            if t._near_rail(x, y)[0] > 1500 and t._near_river(x, y)[0] > 2600 and t.p.is_land(*t.p.to_map(x, y)):
                fires.append((x, y, 0.0, 1.6))
        run -= seg
    mark(base.place_instances(meshes["Brazier"], "EmberRing", "", fires, True), "Landmarks")
    for k, (x, y, _, _) in enumerate(fires):
        light(spot, "EmberRing_%02d" % k, x, y, 260, AMBER, 60, 2200, ground)
    log("ориентиры поставлены, огней вокруг озера %d" % len(fires))


def clean():
    old = [a for a in base.actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    for a in old:
        base.actors.destroy_actor(a)
    log("убрано акторов: %d" % len(old))


def build():
    materials = wm.build_materials()
    again = os.environ.get("HOE_REBUILD_MESHES")
    nature.build_meshes({k: v for k, v in MESHES.items() if again or not base.eal.does_asset_exist(nature.w.MESH_DIR + "/" + k)}, materials)
    if again or not base.eal.does_asset_exist(wm.MESH_DIR + "/SM_West_Barrier"):
        wm.build(wm.TOWN, materials)
    elif not base.eal.does_asset_exist(wm.MESH_DIR + "/SM_West_Spire"):
        wm.build({"SM_West_Spire": wm.TOWN["SM_West_Spire"]}, materials)
    for b in HOUSE.values():       # место трубы считает оболочка, даже если готовая модель не пересобиралась
        bm.shell(b)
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
    build_landmarks(t, plans, meshes, ground)
    nature.save()


if __name__ == "__main__":
    build()
