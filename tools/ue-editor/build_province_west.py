#!/usr/bin/env python3
"""Весь запад материка одной бесшовной картой: провинции W01-W06 (docs/41 §6).

Запуск при закрытом редакторе, с видеокартой:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_province_west.py" -RenderOffscreen -SCCProvider=None -unattended

Создаёт /Game/HOE/Maps/Province_West. Готовую карту скрипт не трогает, кроме районов: с переменной среды HOE_WEST_DISTRICTS=1
он обновляет на ней только их и метки карты материка. Чтобы собрать её заново (ручные правки пропадут), сначала удалите при закрытом редакторе
Content/HOE/Maps/Province_West.umap и папки Province_West в Content/__ExternalActors__/HOE/Maps и Content/__ExternalObjects__/HOE/Maps.

На карте: земля, море, реки, дороги, железная дорога с мостами, станциями и стрелками, метки мест. Затем запустите
build_west_settlements.py (поселения) и build_west_nature.py (лес, вереск, луга).
Рельеф считает tools/world/west_terrain.py, пути tools/world/west_rails.py, данные карт сводит tools/world/west.py.
"""
import math
import os
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_province_ashwood as prov  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import west  # noqa: E402
import west_meshes as wm  # noqa: E402
import west_settlements as ws  # noqa: E402
import west_terrain as wt  # noqa: E402

MAP_PATH = "/Game/HOE/Maps/Province_West"
MESH_DIR = "/Game/HOE/Art/Environment/ProvinceW05/Meshes"      # дома и лес бора
TEX_SIZE = (2048, 2048)         # карта биомов для цвета земли, точка около 30 м
MAP_ART = "MapWest"             # лист карты материка: tools/ui/make_map_texture.py
MAP_TITLE = "Дикобережье"
CELL = 102400.0
LOADING_RANGE = 307200
always_loaded, actor = prov.always_loaded, prov.actor


def log(msg):
    unreal.log("[WEST] %s" % msg)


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
    net = always_loaded(actor(unreal.HoeRailNetwork, "RailNetwork_West", "Rails", (0, 0, 0)))
    lines = []
    for name, src in t.network.lines.items():
        line = unreal.HoeRailLine()
        for k, v in (("title", src["title"]), ("section", src["node"]), ("next_section", src["next"]),
                     ("points", [unreal.Vector(*q) for q in t.rails[name]])):
            line.set_editor_property(k, v)
        lines.append(line)
    net.set_editor_property("lines", lines)

    posts = {code: node for node, code in t.network.switches.items()}
    for code, s in t.network.stations.items():
        (x, y), h = s["dock"], s["heading"]
        z = min((q for r in t.rails.values() for q in r), key=lambda q: math.dist(q[:2], (x, y)))[2]
        # Место стоянки в осях станции: 20 м назад и 5,45 м вправо (AHoeStationHub::GetDockLocation).
        hx, hy = x + h[0] * 2000 + h[1] * 545, y + h[1] * 2000 - h[0] * 545
        hub = always_loaded(actor(unreal.HoeStationHub, "Station_" + code, "Stations", (hx, hy, z), math.degrees(math.atan2(h[1], h[0]))))
        hub.set_editor_property("station_title", s["title"])
        hub.set_editor_property("home_station", code == "home")
        hub.set_editor_property("canopy_mesh", CANOPIES[s["title"]])
        if code in posts:               # пост стрелки на перроне, в том же месте, что в Бор-Пассаже
            u, v = 500.0, 160.0
            post = actor(unreal.HoeRailSwitch, "RailSwitch_" + code, "Rails",
                         (hx + u * h[0] - v * h[1], hy + u * h[1] + v * h[0], z + 164), -90 + math.degrees(math.atan2(h[1], h[0])))
            post.set_editor_property("section", posts[code])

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
            "Северо-восточная": "SM_Kit_StationCanopyNorthEast", "Южная": "SM_Kit_StationCanopySouth",
            "Тройной Кордон": "SM_Kit_StationCanopyBorder", "Посад у Брода": "SM_Kit_StationCanopyFord",
            "Полукружье": "SM_Kit_StationCanopyHarbour", "Луговое": "SM_Kit_StationCanopyMeadow", "Чернокорье": "SM_Kit_StationCanopyCastle",
            "Капище Углей": "SM_Kit_StationCanopyPosad"}
SHARD_TITLES = {"W01": "Великий Осколок"}


def map_mark(title, kind, at):
    m = unreal.HoeMapMark()
    for k, v in (("title", title), ("kind", getattr(unreal.HoeMapMarkKind, kind)), ("location", unreal.Vector2D(*at))):
        m.set_editor_property(k, v)
    return m


def build_map_sheet(a, t):
    """Карта материка: только то, что уже стоит на земле. Станции и поезд игра находит сама."""
    p = t.p
    a.set_editor_property("map_art", MAP_ART)
    a.set_editor_property("map_title", MAP_TITLE)
    a.set_editor_property("map_origin", unreal.Vector2D(wt.X0, wt.Y0))
    a.set_editor_property("map_size", unreal.Vector2D(wt.NX * wt.COMPONENT, wt.NY * wt.COMPONENT))
    kinds = {"ring": "VILLAGE", "river": "VILLAGE", "harbour": "TOWN", "toll": "LANDMARK", "shrine": "LANDMARK",
             "posad": "TOWN", "ostrog": "LANDMARK", "fishers": "VILLAGE", "watch": "LANDMARK",
             "castle": "TOWN", "croft": "VILLAGE"}
    marks = [map_mark(s.title, kinds[s.kind], s.origin) for s in ws.build(t) if s.kind in kinds]
    marks += [map_mark(SHARD_TITLES.get(p.code(*q), "Осколок"), "SHARD", p.to_ue(*q)) for q in west.SHARDS]
    marks += [map_mark("Шпиль-реликварий", "LANDMARK", p.to_ue(*q[:2])) for q in west.ISLES]
    a.set_editor_property("marks", marks)
    names = []
    for code in west.CODES:
        own = [(x, y) for y in range(west.Y_MIN, west.Y_MAX, 8) for x in range(west.X_MIN, west.X_MAX, 8) if p.code(x, y) == code]
        mid = sum(q[0] for q in own) / len(own), sum(q[1] for q in own) / len(own)
        names.append(map_mark(west.TITLES[code], "LANDMARK", p.to_ue(*mid)))
    a.set_editor_property("provinces", names)
    log("карта материка: меток %d" % len(marks))


def build_districts(t):
    p = t.p
    bad = west.check(p)
    if bad:
        raise RuntimeError("районы не прошли проверку: " + "; ".join(bad))
    a = base.by_label("Districts_West") or always_loaded(actor(unreal.HoeDistrictMap, "Districts_West", "Places", (0, 0, 0)))
    out = []
    for province, code, title, subtitle, points in west.districts(p):
        d = unreal.HoeDistrict()
        for k, v in (("id", code), ("title", title), ("province", west.TITLES[province]), ("subtitle", subtitle),
                     ("points", [unreal.Vector2D(*p.to_ue(*q)) for q in points])):
            d.set_editor_property(k, v)
        out.append(d)
    a.modify()
    a.set_editor_property("province_title", "Пепельный бор")
    a.set_editor_property("districts", out)
    build_map_sheet(a, t)
    log("районов: %d" % len(out))


def update_districts():
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP_PATH):
        raise RuntimeError("не открыта карта " + MAP_PATH)
    base.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    build_districts(wt.Terrain())
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")


def biome_textures(p):
    """Две маски для цвета земли. Первая: вереск (R), споровые низины (G), луга и буковые леса (B). Вторая: тайга, снег, дюны.

    Граница размыта на 2-3 точки.
    never_stream: для ландшафта движок грузил бы мелкий вариант, где точка шириной в километр."""
    w, h = TEX_SIZE
    sx, sy = wt.NX * wt.COMPONENT / w, wt.NY * wt.COMPONENT / h
    grid = []
    for j in range(h):
        for i in range(w):
            q = p.to_map(wt.X0 + (i + 0.5) * sx, wt.Y0 + (j + 0.5) * sy)
            grid.append(p.biome(*q) if p.is_land(*q) else 9)
    first, second = bytearray(), bytearray()
    for j in range(h):
        for i in range(w):
            near = [grid[min(max(j + b, 0), h - 1) * w + min(max(i + a, 0), w - 1)] for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 1), (-2, -1), (1, -2), (-1, 2))]
            land = [k for k in near if k != 9] or [0]
            for body, groups in ((first, ((west.MEADOW, west.BEECH), (west.SPORE,), (west.HEATH,))), (second, ((west.DUNE,), (west.SNOW,), (west.TAIGA,)))):
                body += bytes(round(255 * sum(map(land.count, g)) / len(land)) for g in groups)     # в TGA порядок BGR
    return import_mask("T_West_Biomes", w, h, first), import_mask("T_West_Biomes_North", w, h, second)


def import_mask(name, w, h, body):
    path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_intermediate_dir()), name + ".tga")
    with open(path, "wb") as f:
        f.write(bytes((0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, w & 255, w >> 8, h & 255, h >> 8, 24, 0x20)) + body)
    task = unreal.AssetImportTask()
    for k, v in (("filename", path), ("destination_path", wm.ROOT + "/Materials"), ("automated", True), ("replace_existing", True), ("save", False)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = base.eal.load_asset(wm.ROOT + "/Materials/" + name)
    for k, v in (("compression_settings", unreal.TextureCompressionSettings.TC_MASKS), ("srgb", False), ("never_stream", True),
                 ("address_x", unreal.TextureAddress.TA_CLAMP), ("address_y", unreal.TextureAddress.TA_CLAMP)):
        tex.set_editor_property(k, v)
    base.eal.save_loaded_asset(tex, False)
    return tex


def build_ground_material(p):
    """Материал земли бора плюс цвета вереска, низин, лугов, тайги, снега, ржавых дюн и песок у воды."""
    masks, U = biome_textures(p), unreal
    e, op = base._expr, base._op
    Lerp, Mul, Sub = U.MaterialExpressionLinearInterpolate, U.MaterialExpressionMultiply, U.MaterialExpressionSubtract

    def tint(g, c, litter, wp, xy, col):
        origin = e(g, U.MaterialExpressionConstant2Vector, -2000, -900, r=wt.X0, g=wt.Y0)
        size = e(g, U.MaterialExpressionConstant2Vector, -2000, -800, r=wt.NX * wt.COMPONENT, g=wt.NY * wt.COMPONENT)
        # Делить, а не умножать на обратное: число 1,6e-7 движок печатает в шейдер с двумя знаками, и цвет съезжает на полкилометра.
        uv, s = op(g, U.MaterialExpressionDivide, -1650, -900, op(g, Sub, -1800, -900, xy, origin), size), []
        for k, tex in enumerate(masks):
            s.append(e(g, U.MaterialExpressionTextureSample, -1500, -900 - k * 300, texture=tex, sampler_type=base._sampler(tex)))
            base._link(uv, s[k], "UVs")
        for k, (n, pin, name, low, high) in enumerate(((0, "R", "Heath", (0.070, 0.062, 0.028), (0.180, 0.066, 0.140)),
                                                       (0, "G", "Spore", (0.046, 0.056, 0.034), (0.135, 0.085, 0.048)),
                                                       (0, "B", "Meadow", (0.125, 0.120, 0.042), (0.074, 0.088, 0.028)),
                                                       (1, "R", "Taiga", (0.040, 0.050, 0.026), (0.082, 0.064, 0.036)),
                                                       (1, "G", "Snow", (0.620, 0.660, 0.720), (0.500, 0.550, 0.630)),
                                                       (1, "B", "Dune", (0.300, 0.140, 0.062), (0.235, 0.100, 0.046)))):
            y = -1400 + k * 160
            own = op(g, Lerp, -700, y, col(name + "Low", low, y), col(name + "High", high, y + 70), litter)
            c = op(g, Lerp, -500, y, c, own, (s[n], pin))
        z = e(g, U.MaterialExpressionComponentMask, -1800, -700, r=False, g=False, b=True, a=False)
        base._link(wp, z, "")
        beach = base._saturate(g, -900, -700, op(g, Mul, -1000, -700, op(g, Sub, -1100, -700, None, z, const_a=wt.SEA + 330.0), None, const_b=1 / 170.0))
        return op(g, Lerp, -350, -900, c, col("SandColor", (0.215, 0.175, 0.115), -700), beach)
    old, base.MAT_DIR = base.MAT_DIR, wm.ROOT + "/Materials"
    try:
        return prov.build_landscape_material("M_West_Landscape", tint)
    finally:
        base.MAT_DIR = old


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
        world, build_ground_material(t.p), base.MAT_DIR + "/LI_Track", grid, heights, carves, strokes)
    if land is None:
        raise RuntimeError("ландшафт не создан")
    log("ландшафт создан")


def triangles(poly):
    """Разрезать простой многоугольник на треугольники (отсечение ушей)."""
    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    pts, out = list(poly), []
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    while len(pts) > 3:
        for i in range(len(pts)):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
            if turn(a, b, c) > 0 and not any(turn(a, b, q) >= 0 and turn(b, c, q) >= 0 and turn(c, a, q) >= 0 for q in pts if q not in (a, b, c)):
                out.append((a, b, c))
                del pts[i]
                break
        else:
            raise RuntimeError("контур озера пересекает сам себя")
    return out + [tuple(pts)]


def build_lake(p, water):
    """Гладь Озера Углей. Край заходит под берег: земля у воды считается через 24 м."""
    line = [p.to_ue(*q) for q in west.LAKE]
    ox, oy = sum(q[0] for q in line) / len(line), sum(q[1] for q in line) / len(line)
    side = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(line, line[1:] + line[:1])) > 0 else -1
    edge = []
    for a, q, b in zip(line[-1:] + line[:-1], line, line[1:] + line[:1]):
        n = math.dist(a, b)
        edge.append((q[0] + side * (b[1] - a[1]) / n * 2400 - ox, q[1] - side * (b[0] - a[0]) / n * 2400 - oy))
    m = base.Mesh(9)
    for tri in triangles(edge):
        m.face("Water", [(*q, 0.0) for q in tri], (tri[0][0], tri[0][1], -5000), 0.8)
    old, base.MESH_DIR = base.MESH_DIR, wm.MESH_DIR
    base.NO_NANITE = tuple(base.NO_NANITE) + ("SM_West_Lake",)
    try:
        dyn, slots = base.to_dynamic(m)
        sm = base.write_static_mesh("SM_West_Lake", dyn, {"Water": water}, slots, "none")
        base.set_simple_collision(sm, "none", m)
        base.eal.save_loaded_asset(sm, False)
    finally:
        base.MESH_DIR = old
    a = always_loaded(base.place_mesh(sm, "Lake_Embers", "Water", (ox, oy, wt.LAKE)))
    a.static_mesh_component.set_collision_profile_name("NoCollision")
    a.static_mesh_component.set_cast_shadow(False)


def build_water(t):
    water = base.eal.load_asset(base.MAT_DIR + "/MI_Dress_LakeWater")
    sea = always_loaded(base.place_mesh(base.eal.load_asset("/Engine/BasicShapes/Plane"), "Sea", "Water",
                                        (wt.X0 + wt.NX * wt.COMPONENT / 2, wt.Y0 + wt.NY * wt.COMPONENT / 2, wt.SEA)))
    sea.set_actor_scale3d(unreal.Vector(130000, 130000, 1))
    sea.static_mesh_component.set_material(0, water)
    sea.static_mesh_component.set_collision_profile_name("NoCollision")
    sea.static_mesh_component.set_cast_shadow(False)
    build_lake(t.p, water)
    old, base.MESH_DIR = base.MESH_DIR, wm.MESH_DIR
    names = ["SM_West_River_%02d" % k for k in range(len(t.rivers))]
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


def build_places(t, ground):
    """Метки мест: по ним потом ставятся промыслы и лагеря. Дома ставит build_west_settlements.py."""
    places = [("Settlement_" + s[0], s[1], s[2]) for s in west.SETTLEMENTS] + west.PLACES
    rest = [("Kiln", q) for q in west.KILNS] + [("TarPit", q) for q in west.TAR_PITS] + [("Shard", q) for q in west.SHARDS]
    for name, px, py in places + [("%s_%02d" % (kind, k), q[0], q[1]) for k, (kind, q) in enumerate(rest)]:
        x, y = t.p.to_ue(px, py)
        always_loaded(actor(unreal.TargetPoint, "Place_" + name, "Places", (x, y, ground(x, y))))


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
    build_landscape(world, t, heights)
    build_environment(ground)
    build_water(t)
    build_railway(t)
    build_districts(t)
    build_places(t, ground)
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")
    log("готово")


if __name__ == "__main__":
    update_districts() if os.environ.get("HOE_WEST_DISTRICTS") else build()
