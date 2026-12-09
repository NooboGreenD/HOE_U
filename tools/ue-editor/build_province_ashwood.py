#!/usr/bin/env python3
"""Первая провинция открытого мира «Пепельный бор»: /Game/HOE/Maps/Province_Ashwood (docs/41).

Запуск при закрытом редакторе, с видеокартой (слои ландшафта считает GPU, -nullrhi не подходит):
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_province_ashwood.py" -RenderOffscreen -SCCProvider=None -unattended

Готовую карту скрипт не трогает. Чтобы собрать её заново (ручные правки пропадут), сначала удалите при закрытом
редакторе Content/HOE/Maps/Province_Ashwood.umap и папки Province_Ashwood в Content/__ExternalActors__/HOE/Maps
и Content/__ExternalObjects__/HOE/Maps.

Карта: World Partition, ландшафт 4032 x 4032 м, в центре станция «Бор-Пассаж» в тех же координатах, что на BorPassazh.
Путь: общий перегон через Бор-Пассаж и две ветки, западная и восточная; выбирает стрелка у перрона.
"""
import math
import os
import random
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_borpassazh_level as home  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402

LOG = "[PROVINCE]"
MAP_PATH = "/Game/HOE/Maps/Province_Ashwood"
MESH_DIR = "/Game/HOE/Art/Environment/Province/Meshes"
KIT = "/Game/HOE/Art/Kit/Meshes/"
HALF = 201600.0
GRID, STEP = 505, 800.0
CELL = 51200.0
LOADING_RANGE = 204800  # до шага build_province_far_view.py лес виден целиком
smooth, fbm = base.smooth, base.fbm

# ---------------------------------------------------------------------------
# Пути (сантиметры, по ходу движения)
# ---------------------------------------------------------------------------
MAIN_X, JUNCTION_Y = 1345.0, 60000.0
SPACING = 2000.0


def branch(side, reach, leg_y, station_z, bend):
    """Ветка от южной стрелки к северной: дуга, перегон с изгибом, дуга, прямая со станцией, дуга, перегон, дуга."""
    r = leg_y - JUNCTION_Y
    pts = []

    def arc(cx, cy, a0, a1):
        n = max(2, int(abs(a1 - a0) * r / SPACING))
        pts.extend((cx + side * r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n))
                   for k in range(n))

    def line(x0, y0, x1, y1, amp):
        n = int(math.hypot(x1 - x0, y1 - y0) / SPACING)
        pts.extend((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n + amp * math.sin(math.pi * k / n) ** 2) for k in range(n))
    near, far = MAIN_X + side * r, side * (reach - r)
    arc(near, -JUNCTION_Y, math.pi, 1.5 * math.pi)
    line(near, -leg_y, far, -leg_y, -bend)
    arc(far, -JUNCTION_Y, -0.5 * math.pi, 0.0)
    line(side * reach, -JUNCTION_Y, side * reach, JUNCTION_Y, 0.0)
    arc(far, JUNCTION_Y, 0.0, 0.5 * math.pi)
    line(far, leg_y, near, leg_y, bend * 0.6)
    arc(near, JUNCTION_Y, 0.5 * math.pi, math.pi)
    pts.append((MAIN_X, JUNCTION_Y))
    n = len(pts) - 1
    return [(x, y, station_z * smooth(0.14, 0.36, i / n) * (1 - smooth(0.64, 0.86, i / n))) for i, (x, y) in enumerate(pts)]


COMMON = [(MAIN_X, JUNCTION_Y - 2 * JUNCTION_Y * k / 60.0, 0.0) for k in range(61)]
WEST = branch(-1, 140000.0, 105000.0, 1200.0, 8000.0)
EAST = branch(1, 140000.0, 100000.0, 900.0, -9000.0)
RAILS = [("через Бор-Пассаж", 0, COMMON), ("западная ветка, Смоляная Заимка", 1, WEST), ("восточная ветка, Дальний Кордон", 1, EAST)]

# Названия рабочие. (название, x, y, z, yaw): путь у перрона идёт на +Y.
STATIONS = [("Смоляная Заимка", -139455.0, 10000.0, 1200.0, 90.0), ("Дальний Кордон", 140545.0, 10000.0, 900.0, 90.0)]
CANOPIES = ("SM_Kit_StationCanopyZaimka", "SM_Kit_StationCanopyKordon")
# Ровные площадки: (x, y, высота, радиус, ширина склона).
PADS = [(-137000.0, 6000.0, 1200.0, 7000.0, 9000.0), (143000.0, 6000.0, 900.0, 7000.0, 9000.0)]

ROADS = [
    [(-2300, 0), (-9000, -1500), (-24000, -7000), (-43000, -3000), (-60000, 1500), (-72000, 0), (-86000, -2500),
     (-104000, 5000), (-122000, 9000), (-133000, 6000), (-137600, 6000)],
    [(14600, -3600), (24000, -8000), (41000, -4000), (62000, 6000), (84000, 3000), (106000, -6000), (126000, 2000),
     (139000, 15500), (142500, 14500), (143800, 6000), (143500, -1500)],
    [(62000, 6000), (66000, 24000), (58000, 42000), (70000, 60000)],
    [(-43000, -3000), (-38000, -22000), (-48000, -42000), (-36000, -58000)],
]
# Лагеря врагов: (x, y, класс, сколько). Поляна расчищается, точка сдвигается на ровное место.
CAMPS = [
    (-25000, -11500, "HoeWalkerEnemy", 2), (-47000, 2500, "HoeWalkerEnemy", 3), (-66000, 6500, "HoeShieldbearerEnemy", 1),
    (-90000, 3500, "HoeWalkerEnemy", 3), (-112000, 1000, "HoeWalkerEnemy", 2), (-36000, -60000, "HoeShieldbearerEnemy", 2),
    (-45500, -33000, "HoeWalkerEnemy", 3), (-100000, 48000, "HoeWalkerEnemy", 3), (-45000, 62000, "HoePressurerEnemy", 2),
    (29000, -2500, "HoeWalkerEnemy", 2), (50000, 6000, "HoeWalkerEnemy", 3), (76000, 9500, "HoeShieldbearerEnemy", 1),
    (98000, 3500, "HoeWalkerEnemy", 3), (118000, -6000, "HoeWalkerEnemy", 2), (70000, 62000, "HoeShieldbearerEnemy", 2),
    (61000, 33000, "HoeWalkerEnemy", 3), (92000, -52000, "HoeWalkerEnemy", 3), (40000, -60000, "HoePressurerEnemy", 2),
]


def log(msg):
    unreal.log("%s %s" % (LOG, msg))


# ---------------------------------------------------------------------------
# Рельеф
# ---------------------------------------------------------------------------
class Nearest:
    """Ближайший отрезок ломаных в пределах reach: сетка вёдер вместо перебора."""

    def __init__(self, lines, reach):
        self.reach, self.cells = reach, {}
        for line in lines:
            for a, b in zip(line, line[1:]):
                for i in range(int((min(a[0], b[0]) - reach) // reach), int((max(a[0], b[0]) + reach) // reach) + 1):
                    for j in range(int((min(a[1], b[1]) - reach) // reach), int((max(a[1], b[1]) + reach) // reach) + 1):
                        self.cells.setdefault((i, j), []).append((a, b))

    def __call__(self, x, y):
        """(расстояние, высота пути в ближайшей точке); дальше reach возвращает reach."""
        best, bz = self.reach ** 2, 0.0
        for a, b in self.cells.get((int(x // self.reach), int(y // self.reach)), ()):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
            d = (x - a[0] - t * dx) ** 2 + (y - a[1] - t * dy) ** 2
            if d < best:
                best = d
                bz = a[2] + (b[2] - a[2]) * t if len(a) > 2 else 0.0
        return math.sqrt(best), bz


near_rail = Nearest([r[2] for r in RAILS], 8000.0)
near_road = Nearest(ROADS + base.PATHS, 3000.0)
WATER_Z = -900.0


def river_x(y):
    return -72000.0 + 13000.0 * math.sin(y / 47000.0) + 3500.0 * math.sin(y / 17000.0 + 1.0) - 3500.0 * math.sin(1.0)


def raw_height(x, y):
    d_home = base.flat_distance(x, y)
    h = smooth(0, 11000, d_home) * (300 + 2300 * fbm(x / 11000, y / 11000, 4, 3))
    h += smooth(9000, 60000, d_home) * 6500 * (fbm(x / 48000, y / 48000, 3, 40) - 0.38)
    edge = max(abs(x), abs(y))
    h += smooth(152000, 198000, edge) * (8000 + 17000 * fbm(x / 21000, y / 21000, 4, 77))
    # Русло: пойма, берега, дно. У дороги брод по колено.
    dr = abs(x - river_x(y))
    h = h * smooth(3000, 19000, dr) - 350 * (1 - smooth(3000, 12000, dr))
    bed = -940.0 if abs(y) < 1500 else -940.0 - 900.0 * smooth(1500, 5000, abs(y))
    h += (bed - h) * (1 - smooth(1700, 5200, dr))
    for px, py, pz, pr, slope in PADS:
        h += (pz - h) * (1 - smooth(pr, pr + slope, math.hypot(x - px, y - py)))
    # Полотно; над рекой земля не поднимается, там эстакада.
    d, z = near_rail(x, y)
    h += (z - h) * (1 - smooth(1100, 7800, d)) * smooth(5200, 8200, dr)
    return h


HEIGHTS = []


def build_heights():
    for j in range(GRID):
        y = -HALF + j * STEP
        HEIGHTS.extend(raw_height(-HALF + i * STEP, y) for i in range(GRID))


def height(x, y):
    """Та же кубическая интерполяция сетки, что в UHoeWorldBuilderLibrary: предметы стоят ровно на земле."""
    u, v = (x + HALF) / STEP, (y + HALF) / STEP
    i, j = int(min(max(u, 0), GRID - 2)), int(min(max(v, 0), GRID - 2))
    u, v = u - i, v - j

    def cub(a, b, c, d, t):
        return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))

    def at(p, q):
        return HEIGHTS[min(max(q, 0), GRID - 1) * GRID + min(max(p, 0), GRID - 1)]
    return cub(*[cub(*[at(i + k, j + m) for k in (-1, 0, 1, 2)], u) for m in (-1, 0, 1, 2)], v)


def slope(x, y):
    return math.hypot(height(x + 300, y) - height(x - 300, y), height(x, y + 300) - height(x, y - 300)) / 600.0


# ---------------------------------------------------------------------------
# Материал земли и вода
# ---------------------------------------------------------------------------
def build_landscape_material(name="M_Ashwood_Landscape", tint=None):
    """Мох и хвоя пятнами шума, камень по уклону, слой Track (тропы и дороги) можно дорисовать кистью в редакторе. tint меняет цвет почвы по месту."""
    U, P = unreal, unreal.MaterialProperty
    e, op, sat = base._expr, base._op, base._saturate
    g = base._new_material(name)
    tex = base.eal.load_asset("/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq")
    wp = e(g, U.MaterialExpressionWorldPosition, -2000, 600)
    xy = e(g, U.MaterialExpressionComponentMask, -1800, 600, r=True, g=True, b=False, a=False)
    base._link(wp, xy, "")
    s = []
    for i, scale in enumerate((1 / 31000.0, 1 / 9000.0, 1 / 1700.0, 1 / 420.0)):
        t = e(g, U.MaterialExpressionTextureSample, -1400, 400 + i * 250, texture=tex, sampler_type=base._sampler(tex))
        base._link(op(g, U.MaterialExpressionMultiply, -1600, 400 + i * 250, xy, None, const_b=scale), t, "UVs")
        s.append((t, "R"))
    Lerp, Mul, Add, Sub = (U.MaterialExpressionLinearInterpolate, U.MaterialExpressionMultiply, U.MaterialExpressionAdd,
                           U.MaterialExpressionSubtract)

    def contrast(src, mid, gain, y):
        return sat(g, -700, y, op(g, Mul, -800, y, op(g, Sub, -900, y, src, None, const_b=mid), None, const_b=gain))

    def col(name, rgb, y):
        return e(g, U.MaterialExpressionVectorParameter, -1150, y, parameter_name=name,
                 default_value=U.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    n = op(g, Lerp, -1100, 700, s[1], s[2], None, const_alpha=0.5)
    litter = contrast(op(g, Lerp, -1000, 500, s[0], n, None, const_alpha=0.55), 0.43, 5.0, 100)
    nrm = e(g, U.MaterialExpressionVertexNormalWS, -1400, 1500)
    nz = e(g, U.MaterialExpressionComponentMask, -1250, 1500, r=False, g=False, b=True, a=False)
    base._link(nrm, nz, "")
    steep = e(g, U.MaterialExpressionOneMinus, -1100, 1500)
    base._link(nz, steep, "")
    rocky = contrast(op(g, Add, -1000, 1500, steep, op(g, Mul, -1050, 1600, n, None, const_b=0.12)), 0.17, 9.0, 250)
    track = e(g, U.MaterialExpressionLandscapeLayerSample, -1000, 900, parameter_name="Track")
    worn = contrast(op(g, Add, -950, 900, track, op(g, Mul, -1000, 1000, n, None, const_b=0.5)), 0.55, 2.6, 400)
    c = op(g, Lerp, -300, -400, col("MossColor", (0.052, 0.050, 0.022), -500), col("NeedleColor", (0.235, 0.072, 0.020), -350), litter)
    if tint:
        c = tint(g, c, litter, wp, xy, col)
    c = op(g, Lerp, -180, -250, c, col("StoneColor", (0.115, 0.106, 0.092), -200), rocky)
    c = op(g, Lerp, -60, -100, c, col("PathColor", (0.105, 0.072, 0.046), -50), worn)
    fine = op(g, Lerp, -500, 800, s[2], s[3], None, const_alpha=0.65)
    shade = op(g, Lerp, -300, 700, None, None, fine, const_a=0.40, const_b=1.50)
    base.mel.connect_material_property(op(g, Mul, 80, 0, c, shade), "", P.MP_BASE_COLOR)
    base.mel.connect_material_property(e(g, U.MaterialExpressionConstant, 80, 200, r=0.95), "", P.MP_ROUGHNESS)
    base.mel.connect_material_property(e(g, U.MaterialExpressionConstant, 80, 300, r=0.2), "", P.MP_SPECULAR)
    base.mel.recompile_material(g)
    base.eal.save_loaded_asset(g, False)
    return g


def river_mesh(y0, y1):
    m = base.Mesh(int(abs(y0)) % 997)
    n = 16
    for k in range(n):
        ya, yb = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
        xa, xb = river_x(ya), river_x(yb)
        m.face("Water", [(xa - 5200, ya, 0), (xa + 5200, ya, 0), (xb + 5200, yb, 0), (xb - 5200, yb, 0)], (xa, ya, -900), 0.8)
    return m


def build_river(water):
    old, base.MESH_DIR = base.MESH_DIR, MESH_DIR
    base.NO_NANITE = tuple(base.NO_NANITE) + tuple("SM_River_%d" % k for k in range(8))
    try:
        for k in range(8):
            y0 = -HALF + k * HALF / 4
            mesh = river_mesh(y0, y0 + HALF / 4)
            for part in mesh.parts.values():
                part[0][:] = [(p[0] + 72000.0, p[1] - y0, p[2]) for p in part[0]]
            dyn, slots = base.to_dynamic(mesh)
            sm = base.write_static_mesh("SM_River_%d" % k, dyn, {"Water": water}, slots, "none")
            base.set_simple_collision(sm, "none", mesh)
            base.eal.save_loaded_asset(sm, False)
            a = base.place_mesh(sm, "River_%d" % k, "River", (-72000.0, y0, WATER_Z))
            a.static_mesh_component.set_collision_profile_name("NoCollision")
            always_loaded(a)
    finally:
        base.MESH_DIR = old


# ---------------------------------------------------------------------------
# Акторы
# ---------------------------------------------------------------------------
def always_loaded(a):
    a.set_editor_property("is_spatially_loaded", False)
    return a


def actor(cls, label, folder, loc, yaw=0.0):
    a = base.actors.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def build_environment():
    always_loaded(actor(unreal.DirectionalLight, "Sun", "Sky", (0, 0, 1000)))
    always_loaded(actor(unreal.SkyAtmosphere, "SkyAtmosphere", "Sky", (0, 0, 0)))
    always_loaded(actor(unreal.SkyLight, "SkyLight", "Sky", (0, 0, 500)))
    always_loaded(actor(unreal.ExponentialHeightFog, "HeightFog", "Sky", (0, 0, 0)))
    always_loaded(actor(unreal.PlayerStart, "PlayerStart_Entrance", "", (-600, 0, 120)))
    base.build_lighting()
    always_loaded(base.by_label("PPV_AshwoodSunset"))
    for k, (x, y, sx, sy) in enumerate(((HALF, 0, 1000, HALF), (-HALF, 0, 1000, HALF), (0, HALF, HALF, 1000), (0, -HALF, HALF, 1000))):
        v = always_loaded(actor(unreal.BlockingVolume, "WorldEdge_%d" % k, "Bounds", (x, y, 10000)))
        _, ext = v.get_actor_bounds(False)
        v.set_actor_scale3d(unreal.Vector(sx / ext.x, sy / ext.y, 25000 / ext.z))
    v = always_loaded(actor(unreal.NavMeshBoundsVolume, "NavBounds_Province", "Bounds", (0, 0, 4000)))
    _, ext = v.get_actor_bounds(False)
    v.set_actor_scale3d(unreal.Vector(160000 / ext.x, 160000 / ext.y, 8000 / ext.z))


def build_home():
    """Бор-Пассаж: те же акторы и координаты, что на тестовой карте."""
    for row in home.LAYOUT:
        name, x, y, z, yaw = row[:5]
        a = always_loaded(actor(getattr(unreal, name), name, "BorPassazh", (x, y, z), yaw))
        if len(row) > 5:
            a.set_actor_scale3d(unreal.Vector(*row[5]))


def build_rails():
    net = actor(unreal.HoeRailNetwork, "RailNetwork_Ashwood", "Rails", (0, 0, 0))
    lines = []
    for title, section, pts in RAILS:
        line = unreal.HoeRailLine()
        line.set_editor_property("title", title)
        line.set_editor_property("section", section)
        line.set_editor_property("points", [unreal.Vector(*p) for p in pts])
        lines.append(line)
    net.set_editor_property("lines", lines)
    actor(unreal.HoeRailSwitch, "RailSwitch_BorPassazh", "Rails", (960, -1200, 164), 180)
    for (name, x, y, z, yaw), canopy in zip(STATIONS, CANOPIES):
        hub = actor(unreal.HoeStationHub, "Station_" + name, "Stations", (x, y, z), yaw)
        hub.set_editor_property("station_title", name)
        hub.set_editor_property("home_station", False)
        hub.set_editor_property("canopy_mesh", canopy)

    # Эстакады там, где полотно выше земли.
    bays = []
    for _, _, pts in RAILS:
        run = 0.0
        for a, b in zip(pts, pts[1:]):
            seg = math.dist(a, b)
            yaw, pitch = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.degrees(math.asin((b[2] - a[2]) / seg))
            while run < seg:
                t = run / seg
                x, y, z = (a[i] + (b[i] - a[i]) * t for i in range(3))
                if z - height(x, y) > 130 and abs(x - river_x(y)) < 9500:
                    bays.append(unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), unreal.Vector(1, 1, 1)))
                run += 1200.0
            run -= seg
    sm = base.eal.load_asset(KIT + "SM_Kit_Trestle")
    for k, t in enumerate(bays):
        a = always_loaded(base.spawn(unreal.StaticMeshActor, "Trestle_%02d" % k, "Rails"))
        a.set_actor_transform(t, False, True)
        a.static_mesh_component.set_static_mesh(sm)
    log("пролётов эстакады: %d" % len(bays))


def build_settlement(index, meshes, busy, rng):
    """Посёлок при дальней станции: улица вдоль перрона, дворы, дровяной или смоляной промысел."""
    name, sx, sy, z, _ = STATIONS[index]
    tag = "Settlement_%d" % (index + 1)

    def mesh(n):
        return meshes["SM_Ashwood_" + n]
    fences, barrels, piles, planks, carts, lamps = [], [], [], [], [], []
    for row, dx in enumerate((2300, 4700)):
        for k in range(4):
            x, y = sx + dx + rng.uniform(-120, 120), sy - 11500 + k * 2700 + row * 1100
            yaw = 180 + rng.uniform(-9, 9)
            base.place_mesh(mesh("Cabin"), "%s_Cabin_%d%d" % (tag, row, k), tag, (x, y, height(x, y)), yaw)
            busy.append((x, y, 700))
            base.add_lantern("%s_Glow_%d%d" % (tag, row, k), (x - 620, y, height(x, y) + 230), 750, 4.0)
            fences += [(x + 560, y - 400 + i * 400, 90, 1.0) for i in range(3)]
            barrels.append((x - 250, y + 340, rng.uniform(0, 360), 1.0))
            piles.append((x + 60, y - 470, yaw, 0.55))
        lamps += [(sx + dx - 1150, sy - 12400 + i * 1900, 180, 1.0) for i in range(6)]
    for i, (x, y, yaw, _) in enumerate(lamps):
        if i % 2:
            base.add_lantern("%s_Lamp_%d" % (tag, i), (x - 70, y, height(x, y) + 262), 900)
    yx, yy = sx + 3400, sy + 2600
    base.place_mesh(mesh("OpenShed"), tag + "_Shed", tag, (yx, yy, height(yx, yy)), 90)
    if index == 0:
        base.place_mesh(mesh("SawBench"), tag + "_Saw", tag, (yx, yy, height(yx, yy)), 90)
        piles += [(yx + 1200, yy - 600 + i * 620, 5 * i, 1.0) for i in range(4)]
        planks += [(yx - 900, yy + 300 + i * 420, 90, 1.0) for i in range(3)]
    else:
        for i in (-1, 1):
            base.place_mesh(mesh("TarMound"), "%s_Mound_%d" % (tag, i), tag, (yx + 1300, yy + i * 800, height(yx + 1300, yy + i * 800)), 180)
        barrels += [(yx - 700 + (i % 4) * 84, yy + 500 + (i // 4) * 84, 37 * i, 1.0) for i in range(12)]
    carts += [(yx - 500, yy - 900, 120, 1.0)]
    busy.append((yx, yy, 2300))
    for key, items in (("WattleFence", fences), ("TarBarrel", barrels), ("LogPile", piles), ("PlankStack", planks), ("Cart", carts),
                       ("LampPost", lamps)):
        base.place_instances(mesh(key), "%s_%s" % (tag, key), tag, items)
    busy.append((sx - 25, sy - 3800, 900))
    log("посёлок «%s» готов" % name)


def build_spawn_points(busy):
    base.build_spawn_points()
    for k, (x, y, cls, alive) in enumerate(CAMPS):
        # Ближайшее ровное место по спирали, не на пути и не в реке.
        for i in range(1600):
            a, r = i * 2.4, 180.0 * math.sqrt(i)
            px, py = x + r * math.cos(a), y + r * math.sin(a)
            if slope(px, py) < 0.22 and near_rail(px, py)[0] > 2500 and abs(px - river_x(py)) > 6500:
                break
        else:
            raise RuntimeError("нет места лагерю %d" % k)
        p = actor(unreal.HoeEnemySpawnPoint, "Camp_%02d" % (k + 1), "SpawnPoints/Camps", (px, py, height(px, py)))
        for prop, v in (("enemy_class", getattr(unreal, cls)), ("max_alive", alive), ("respawn_seconds", 120.0)):
            p.set_editor_property(prop, v)
        busy.append((px, py, 650))
    for a in base.actors.get_all_level_actors():
        if isinstance(a, unreal.HoeEnemySpawnPoint):
            always_loaded(a)


def build_forest(meshes, busy, rng):
    """По актору на ячейку 512 м: ячейки подгружаются вокруг игрока."""
    grid = {}
    for bx, by, br in busy:
        for i in range(int((bx - br - 200) // 2000), int((bx + br + 200) // 2000) + 1):
            for j in range(int((by - br - 200) // 2000), int((by + br + 200) // 2000) + 1):
                grid.setdefault((i, j), []).append((bx, by, br))

    def free(x, y, r):
        if near_rail(x, y)[0] < 900 + r or near_road(x, y)[0] < 240 + r or abs(x - river_x(y)) < 5000 + r:
            return False
        if base.flat_distance(x, y) <= 2500 and not base.is_free(x, y, r):
            return False
        return all((x - bx) ** 2 + (y - by) ** 2 > (br + r) ** 2 for bx, by, br in grid.get((int(x // 2000), int(y // 2000)), ()))

    cells, total = {}, 0
    step, n = 1080.0, int(176000 / 1080.0)
    for ix in range(-n, n):
        for iy in range(-n, n):
            x, y = (ix + rng.uniform(0.1, 0.9)) * step, (iy + rng.uniform(0.1, 0.9)) * step
            clump, wood = fbm(x / 3600, y / 3600, 2, 90), fbm(x / 26000, y / 26000, 2, 140)
            chance = (0.10 + 0.80 * smooth(0.40, 0.56, wood)) * (0.45 + 0.55 * smooth(0.3, 0.6, clump))
            roll, kind, yaw, s = rng.random(), rng.random(), rng.uniform(0, 360), rng.uniform(0.82, 1.22)
            key, r = None, 90
            if roll < chance:
                key = "Larch_A" if kind < 0.42 else "Larch_B" if kind < 0.70 else "Larch_C" if kind < 0.95 else "LarchDead"
            elif roll > 0.975:
                key, r = ("Rock_A" if kind < 0.5 else "Rock_B"), 150
            elif roll > 0.955:
                key, r = "FallenLog", 430
            elif roll > 0.90:
                key = "Shrub"
            if key is None or not free(x, y, r):
                continue
            if slope(x, y) > (0.95 if key.startswith("Larch") else 0.5):
                continue
            item = (x, y, yaw, s, rng.uniform(-2, 2)) if key.startswith("Larch") else (x, y, yaw, s)
            cells.setdefault((int(x // CELL), int(y // CELL)), {}).setdefault(key, []).append(item)
            total += 1
    for (cx, cy), kinds in sorted(cells.items()):
        a = None
        for key, items in sorted(kinds.items()):
            kw = dict(collide=False, cull=14000) if key == "Shrub" else {}
            a = base.place_instances(meshes["SM_Ashwood_" + key], "Forest_%d_%d" % (cx, cy), "Forest", items, actor=a, **kw)
    log("лес: %d предметов в %d ячейках" % (total, len(cells)))


def build():
    eal = base.eal
    if eal.does_asset_exist(MAP_PATH):
        raise RuntimeError("%s уже есть, как собрать заново: см. начало файла" % MAP_PATH)
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not levels.new_level(MAP_PATH, True):
        raise RuntimeError("не создана карта " + MAP_PATH)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    base.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not unreal.HoeWorldBuilderLibrary.set_streaming_grid(world, int(CELL), LOADING_RANGE):
        raise RuntimeError("не заданы ячейки подгрузки")

    build_heights()
    log("высоты: %.0f..%.0f см" % (min(HEIGHTS), max(HEIGHTS)))
    # Общие функции тестовой карты работают с рельефом и путями провинции.
    base.height, base.rail_distance = height, lambda x, y: near_rail(x, y)[0]

    meshes = {n: eal.load_asset("%s/%s" % (base.MESH_DIR, n)) for n in base.MESHES}
    strokes = []
    for pts, width, strength in ([(r, 190.0, 1.0) for r in ROADS] + [(p, 150.0, 1.0) for p in base.PATHS] +
                                 [(r[2], 330.0, 0.75) for r in RAILS] +
                                 [([(s[1] + 1150, s[2] - 12500), (s[1] + 1150, s[2] + 3000)], 420.0, 0.9) for s in STATIONS]):
        st = unreal.HoeTrackStroke()
        st.set_editor_property("points", [unreal.Vector2D(p[0], p[1]) for p in pts])
        st.set_editor_property("half_width_cm", width)
        st.set_editor_property("strength", strength)
        strokes.append(st)
    land = unreal.HoeWorldBuilderLibrary.create_province_landscape(
        world, build_landscape_material(), base.MAT_DIR + "/LI_Track", HEIGHTS, strokes)
    if land is None:
        raise RuntimeError("ландшафт не создан")
    log("ландшафт создан")

    rng = random.Random(1907)
    build_environment()
    build_home()
    build_river(eal.load_asset(base.MAT_DIR + "/MI_Dress_LakeWater"))
    build_rails()
    busy = list(base.build_layout(meshes, None))
    base.build_station_house()
    for k in range(len(STATIONS)):
        build_settlement(k, meshes, busy, rng)
    build_spawn_points(busy)
    build_forest(meshes, busy, rng)
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")
    log("готово")


if __name__ == "__main__":
    build()
