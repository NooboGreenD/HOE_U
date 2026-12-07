#!/usr/bin/env python3
"""Вся провинция W05 «Пепельный бор» по карте docs/assets/maps/provinces/W05.png: /Game/HOE/Maps/Province_W05 (docs/19 §5.1).

Запуск при закрытом редакторе, с видеокартой:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_province_w05.py" -RenderOffscreen -SCCProvider=None -unattended

Готовую карту скрипт не трогает, кроме районов и вывесок станций: с переменной среды HOE_W05_DISTRICTS=1 он обновляет на ней только их.
Чтобы собрать её заново (ручные правки пропадут), сначала удалите при закрытом
редакторе Content/HOE/Maps/Province_W05.umap и папки Province_W05 в Content/__ExternalActors__/HOE/Maps
и Content/__ExternalObjects__/HOE/Maps.

На карте: земля, море, реки, дороги, железная дорога с мостами и станциями, редкий лес, дома поселений и метки мест.
Рельеф считает tools/world/w05_terrain.py, пути tools/world/w05_rails.py, данные карты лежат в tools/world/province_w05.py.
"""
import math
import os
import random
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_province_ashwood as prov  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import province_w05 as w05  # noqa: E402
import w05_districts as wd  # noqa: E402
import w05_terrain as wt  # noqa: E402

MAP_PATH = "/Game/HOE/Maps/Province_W05"
MESH_DIR = "/Game/HOE/Art/Environment/ProvinceW05/Meshes"
CELL = 102400.0
LOADING_RANGE = 307200
TREE_STEP = 2600.0
always_loaded, actor = prov.always_loaded, prov.actor


def log(msg):
    unreal.log("[W05] %s" % msg)


class Ground:
    """Высота земли в точке: та же кубическая интерполяция, что в UHoeWorldBuilderLibrary."""

    def __init__(self, heights):
        self.h = heights

    def __call__(self, x, y):
        u, v = (x - wt.X0) / wt.STEP, (y - wt.Y0) / wt.STEP
        i, j = int(min(max(u, 0), wt.GW - 2)), int(min(max(v, 0), wt.GH - 2))
        u, v = u - i, v - j

        def cub(a, b, c, d, t):
            return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))

        def at(p, q):
            return self.h[min(max(q, 0), wt.GH - 1) * wt.GW + min(max(p, 0), wt.GW - 1)]
        return cub(*[cub(*[at(i + k, j + m) for k in (-1, 0, 1, 2)], u) for m in (-1, 0, 1, 2)], v)

    def slope(self, x, y):
        return math.hypot(self(x + 800, y) - self(x - 800, y), self(x, y + 800) - self(x, y - 800)) / 1600.0


def on_bridge(t, q):
    """Над долиной реки путь идёт по эстакаде, насыпи там нет."""
    return t._near_river(q[0], q[1])[0] < 11000 and q[2] - t.ground(q[0], q[1]) > 150


def embankments(t):
    out = []
    for line in t.rails.values():
        run = []
        for q in line:
            if on_bridge(t, q):
                out.append(run)
                run = []
            else:
                run.append(q)
        out.append(run)
    return [r for r in out if len(r) > 1]


def build_railway(t):
    bad = t.network.check()
    if bad:
        raise RuntimeError("пути не прошли проверку: " + "; ".join(bad))
    net = always_loaded(actor(unreal.HoeRailNetwork, "RailNetwork_W05", "Rails", (0, 0, 0)))
    lines = []
    for name, src in t.network.lines.items():
        line = unreal.HoeRailLine()
        for k, v in (("title", src["title"]), ("section", src["node"]), ("next_section", src["next"]),
                     ("points", [unreal.Vector(*q) for q in t.rails[name]])):
            line.set_editor_property(k, v)
        lines.append(line)
    net.set_editor_property("lines", lines)
    actor(unreal.HoeRailSwitch, "RailSwitch_BorPassazh", "Rails", (960, -1200, 164), 180)

    for k, (title, s) in enumerate(t.network.stations.items()):
        (x, y), h = s["dock"], s["heading"]
        z = min((q for r in t.rails.values() for q in r), key=lambda q: math.dist(q[:2], (x, y)))[2]
        # Место стоянки в осях станции: 20 м назад и 5,45 м вправо (AHoeStationHub::GetDockLocation).
        hx, hy = x + h[0] * 2000 + h[1] * 545, y + h[1] * 2000 - h[0] * 545
        hub = always_loaded(actor(unreal.HoeStationHub, "Station_%d" % k, "Stations", (hx, hy, z), math.degrees(math.atan2(h[1], h[0]))))
        hub.set_editor_property("station_title", title)
        hub.set_editor_property("home_station", k == 0)
        hub.set_editor_property("canopy_mesh", CANOPIES[title])

    sm, bays, seen = base.eal.load_asset(prov.KIT + "SM_Kit_Trestle"), 0, set()
    for line in t.rails.values():
        run = 0.0
        for a, b in zip(line, line[1:]):
            seg = math.dist(a, b)
            rot = unreal.Rotator(roll=0, pitch=math.degrees(math.asin((b[2] - a[2]) / seg)), yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
            while run < seg:
                q = tuple(a[i] + (b[i] - a[i]) * run / seg for i in range(3))
                run += 1200.0
                if not (on_bridge(t, q) or on_bridge(t, a) or on_bridge(t, b)):
                    continue
                cell = (round(q[0] / 400), round(q[1] / 400))       # у стрелок пути совпадают, второй пролёт не нужен
                if cell in seen:
                    continue
                seen.add(cell)
                c = base.spawn(unreal.StaticMeshActor, "Trestle_%03d" % bays, "Rails")
                c.set_actor_transform(unreal.Transform(unreal.Vector(*q), rot, unreal.Vector(1, 1, 1)), False, True)
                c.static_mesh_component.set_static_mesh(sm)
                bays += 1
            run -= seg
    log("линий %d, станций %d, пролётов эстакады %d" % (len(lines), len(t.network.stations), bays))


# Вывеска станции вылеплена на навесе (build_kit_meshes.py).
CANOPIES = {"Бор-Пассаж": "SM_Kit_StationCanopy", "Западная": "SM_Kit_StationCanopyWest",
            "Северо-восточная": "SM_Kit_StationCanopyNorthEast", "Южная": "SM_Kit_StationCanopySouth"}


def build_districts(p):
    bad, _ = wd.check(p)
    if bad:
        raise RuntimeError("районы не прошли проверку: " + "; ".join(bad))
    a = base.by_label("Districts_W05") or always_loaded(actor(unreal.HoeDistrictMap, "Districts_W05", "Places", (0, 0, 0)))
    out = []
    for code, title, subtitle, points in wd.DISTRICTS:
        d = unreal.HoeDistrict()
        for k, v in (("id", code), ("title", title), ("subtitle", subtitle), ("points", [unreal.Vector2D(*p.to_ue(*q)) for q in points])):
            d.set_editor_property(k, v)
        out.append(d)
    a.modify()
    a.set_editor_property("province_title", "Пепельный бор")
    a.set_editor_property("districts", out)
    log("районов: %d" % len(out))


def update_districts():
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP_PATH):
        raise RuntimeError("не открыта карта " + MAP_PATH)
    base.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    build_districts(w05.Province())
    for hub in base.actors.get_all_level_actors():
        if isinstance(hub, unreal.HoeStationHub):
            hub.modify()
            hub.set_editor_property("canopy_mesh", CANOPIES[hub.get_editor_property("station_title")])
            log("вывеска: " + hub.get_editor_property("canopy_mesh"))
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")


def build_landscape(world, t, heights):
    grid = unreal.HoeLandscapeGrid()
    for k, v in (("coarse_x", wt.GW), ("coarse_y", wt.GH), ("upsample", wt.UPSAMPLE), ("quad_cm", wt.QUAD),
                 ("origin", unreal.Vector2D(wt.X0, wt.Y0)), ("proxy_components", 4)):
        grid.set_editor_property(k, v)

    def carve(pts, dz, half, slope):
        c = unreal.HoeCarveLine()
        c.set_editor_property("points", [unreal.Vector(x, y, z + dz) for x, y, z in pts])
        c.set_editor_property("half_width_cm", half)
        c.set_editor_property("slope_cm", slope)
        return c

    def stroke(pts, half, strength):
        s = unreal.HoeTrackStroke()
        s.set_editor_property("points", [unreal.Vector2D(p[0], p[1]) for p in pts])
        s.set_editor_property("half_width_cm", half)
        s.set_editor_property("strength", strength)
        return s
    # Сначала полотно, потом русла: на переправах остаётся проём под мост.
    carves = [carve(r, 0, 700, 2600) for r in embankments(t)] + [carve(r, -280, 900, 800) for r in t.rivers]
    strokes = [stroke(r, 450, 1.0) for r in t.roads] + [stroke(r, 600, 0.8) for r in t.rails.values()]
    land = unreal.HoeWorldBuilderLibrary.create_landscape(
        world, base.eal.load_asset(base.MAT_DIR + "/M_Ashwood_Landscape"), base.MAT_DIR + "/LI_Track", grid, heights, carves, strokes)
    if land is None:
        raise RuntimeError("ландшафт не создан")
    log("ландшафт создан")


def build_water(t):
    water = base.eal.load_asset(base.MAT_DIR + "/MI_Dress_LakeWater")
    sea = always_loaded(base.place_mesh(base.eal.load_asset("/Engine/BasicShapes/Plane"), "Sea", "Water",
                                        (wt.X0 + wt.NX * wt.COMPONENT / 2, wt.Y0 + wt.NY * wt.COMPONENT / 2, wt.SEA)))
    sea.set_actor_scale3d(unreal.Vector(90000, 90000, 1))
    sea.static_mesh_component.set_material(0, water)
    sea.static_mesh_component.set_collision_profile_name("NoCollision")
    sea.static_mesh_component.set_cast_shadow(False)
    old, base.MESH_DIR = base.MESH_DIR, MESH_DIR
    names = ["SM_W05_River_%02d" % k for k in range(len(t.rivers))]
    base.NO_NANITE = tuple(base.NO_NANITE) + tuple(names)
    try:
        for name, line in zip(names, t.rivers):
            ox, oy, oz = line[len(line) // 2]
            edge = []
            for i, (x, y, z) in enumerate(line):
                a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
                n = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
                sx, sy = -(b[1] - a[1]) / n * 1900, (b[0] - a[0]) / n * 1900
                edge.append(((x - sx - ox, y - sy - oy, z - oz), (x + sx - ox, y + sy - oy, z - oz)))
            m = base.Mesh(7)
            for (a, b), (c, d) in zip(edge, edge[1:]):
                under = ((a[0] + d[0]) / 2, (a[1] + d[1]) / 2, min(a[2], c[2]) - 5000)
                m.face("Water", [a, b, d, c], under, 0.8)
            dyn, slots = base.to_dynamic(m)
            sm = base.write_static_mesh(name, dyn, {"Water": water}, slots, "none")
            base.set_simple_collision(sm, "none", m)
            base.eal.save_loaded_asset(sm, False)
            a = always_loaded(base.place_mesh(sm, name[3:], "Water", (ox, oy, oz)))
            a.static_mesh_component.set_collision_profile_name("NoCollision")
    finally:
        base.MESH_DIR = old
    log("рек: %d" % len(names))


def build_environment(ground):
    for cls, label, z in ((unreal.DirectionalLight, "Sun", 1000), (unreal.SkyAtmosphere, "SkyAtmosphere", 0),
                          (unreal.SkyLight, "SkyLight", 500), (unreal.ExponentialHeightFog, "HeightFog", wt.SEA)):
        always_loaded(actor(cls, label, "Sky", (0, 0, z)))
    base.build_lighting()
    always_loaded(base.by_label("PPV_AshwoodSunset"))
    x, y = -600.0, 0.0
    always_loaded(actor(unreal.PlayerStart, "PlayerStart_BorPassazh", "", (x, y, ground(x, y) + 120)))
    w, h = wt.NX * wt.COMPONENT / 2, wt.NY * wt.COMPONENT / 2
    cx, cy = wt.X0 + w, wt.Y0 + h
    for k, (dx, dy, sx, sy) in enumerate(((w, 0, 1000, h), (-w, 0, 1000, h), (0, h, w, 1000), (0, -h, w, 1000))):
        v = always_loaded(actor(unreal.BlockingVolume, "WorldEdge_%d" % k, "Bounds", (cx + dx, cy + dy, 10000)))
        _, ext = v.get_actor_bounds(False)
        v.set_actor_scale3d(unreal.Vector(sx / ext.x, sy / ext.y, 30000 / ext.z))


def build_places(t, ground, meshes, rng):
    """Дома по карте и метки мест: по меткам потом ставятся станции, промыслы и лагеря."""
    busy = []
    to_ue = t.p.to_ue
    for code, px, py, houses, rail in w05.SETTLEMENTS:
        cx, cy = to_ue(px, py)
        placed = 0
        for i in range(2000):
            if placed == houses * 4:
                break
            a, r = i * 2.4, 900.0 * math.sqrt(i + 2)
            x, y = cx + r * math.cos(a) + rng.uniform(-250, 250), cy + r * math.sin(a) + rng.uniform(-250, 250)
            if t._near_rail(x, y)[0] < 3500 or t._near_river(x, y)[0] < 3500 or ground.slope(x, y) > 0.16:
                continue
            base.place_mesh(meshes["SM_Ashwood_Cabin"], "%s_Cabin_%02d" % (code, placed), "Settlements/" + code,
                            (x, y, ground(x, y)), math.degrees(math.atan2(cy - y, cx - x)) + rng.uniform(-12, 12))
            busy.append((x, y, 1100))
            placed += 1
        always_loaded(actor(unreal.TargetPoint, "Place_Settlement_" + code, "Places", (cx, cy, ground(cx, cy))))
    rest = [("Kiln", q[0], q[1], 60) for q in w05.KILNS] + [("TarPit", q[0], q[1], q[2] * t.p.cm / 100) for q in w05.TAR_PITS]
    for k, (kind, px, py, radius) in enumerate(rest + [("Shard", q[0], q[1], 150) for q in w05.SHARDS]):
        x, y = to_ue(px, py)
        always_loaded(actor(unreal.TargetPoint, "Place_%s_%02d" % (kind, k), "Places", (x, y, ground(x, y))))
        busy.append((x, y, radius * 100))
    log("домов: %d" % sum(s[3] * 4 for s in w05.SETTLEMENTS))
    return busy


def build_forest(t, ground, meshes, busy, rng):
    cells, total = {}, 0
    near_road = wt.Nearest([[(x, y, 0.0) for x, y in r] for r in t.roads], 3000.0)
    nx, ny = int(wt.NX * wt.COMPONENT / TREE_STEP), int(wt.NY * wt.COMPONENT / TREE_STEP)
    for iy in range(ny):
        for ix in range(nx):
            x, y = wt.X0 + (ix + rng.uniform(0.05, 0.95)) * TREE_STEP, wt.Y0 + (iy + rng.uniform(0.05, 0.95)) * TREE_STEP
            px, py = t.p.to_map(x, y)
            if not t.p.is_land(px, py) or t.coast(px, py) < 3:
                continue
            wood = t.p.forest(px, py)
            if rng.random() > 0.04 + 0.92 * wood:
                continue
            if t._near_rail(x, y)[0] < 2500 or t._near_river(x, y)[0] < 2600 or near_road(x, y)[0] < 900:
                continue
            if any((x - bx) ** 2 + (y - by) ** 2 < br * br for bx, by, br in busy) or ground.slope(x, y) > 0.9:
                continue
            kind = rng.random()
            key = "Larch_A" if kind < 0.42 else "Larch_B" if kind < 0.70 else "Larch_C" if kind < 0.95 else "LarchDead"
            cells.setdefault((int(x // CELL), int(y // CELL)), {}).setdefault(key, []).append(
                (x, y, rng.uniform(0, 360), rng.uniform(0.85, 1.35), rng.uniform(-2, 2)))
            total += 1
    for (cx, cy), kinds in sorted(cells.items()):
        a = None
        for key, items in sorted(kinds.items()):
            a = base.place_instances(meshes["SM_Ashwood_" + key], "Forest_%d_%d" % (cx, cy), "Forest", items, actor=a)
    log("лес: %d деревьев в %d ячейках" % (total, len(cells)))


def build():
    if base.eal.does_asset_exist(MAP_PATH):
        raise RuntimeError("%s уже есть, как собрать заново: см. начало файла" % MAP_PATH)
    t = wt.Terrain()
    heights = t.heights()
    ground = Ground(heights)
    log("высоты %d x %d: %.0f..%.0f см" % (wt.GW, wt.GH, min(heights), max(heights)))
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level(MAP_PATH, True):
        raise RuntimeError("не создана карта " + MAP_PATH)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    base.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    base.height = ground
    if not unreal.HoeWorldBuilderLibrary.set_streaming_grid(world, int(CELL), LOADING_RANGE):
        raise RuntimeError("не заданы ячейки подгрузки")
    meshes = {n: base.eal.load_asset("%s/%s" % (base.MESH_DIR, n)) for n in base.MESHES}
    rng = random.Random(505)
    build_landscape(world, t, heights)
    build_environment(ground)
    build_water(t)
    build_railway(t)
    build_districts(t.p)
    busy = build_places(t, ground, meshes, rng)
    build_forest(t, ground, meshes, busy, rng)
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")
    log("готово")


if __name__ == "__main__":
    update_districts() if os.environ.get("HOE_W05_DISTRICTS") else build()
