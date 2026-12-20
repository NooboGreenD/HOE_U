#!/usr/bin/env python3
"""Мглистое Поморье (E09), таможенный остров и паром на карте Province_West (docs/41 §6.11).

Запуск при закрытом редакторе, после скриптов запада:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_east.py" -RenderOffscreen -SCCProvider=None -unattended

Повторный запуск убирает всё восточное (тег HoeEast, два ландшафта, восточные линии путей) и строит заново; запад не трогает.
HOE_EAST_MODELS=1 собирает только модели, HOE_MESHES="Ferry,Crane" пересобирает часть готовых. HOE_EAST_GRAPH=1 пересобирает только графы природы, HOE_EAST_PLACES=1 только паром, районы и туман.
Рельеф считает tools/world/east_terrain.py, места и паром tools/world/east_settlements.py.
"""
import math
import os
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_province_ashwood as prov  # noqa: E402
import build_west_nature as nature  # noqa: E402
import build_west_settlements as town  # noqa: E402
import building_meshes as bm  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import east  # noqa: E402
import east_settlements as es  # noqa: E402
import east_terrain as et  # noqa: E402
import pomor_meshes as pm  # noqa: E402
import station_meshes as stm  # noqa: E402
import west_meshes as wm  # noqa: E402
import west_terrain as wt  # noqa: E402

w = nature.w
TAG = town.TAG = "HoeEast"
FIRST = 200                                 # номера стрелок востока; запад занимает меньшие
SHEET = (1250.0, -700.0, 2640.0, 960.0)     # лист карты в пикселях W05; тот же в tools/ui/make_map_texture.py
MARSH, MEADOW, HEATH = 1 << east.MARSH, nature.MEADOW, nature.HEATH
N, A = nature.N, nature.A
town.PATHS.update({k[8:]: wm.MESH_DIR + "/" + k for k in pm.POMOR})
town.PATHS.update(Boardwalk=wm.MESH_DIR + "/SM_West_Causeway")

OAK = dict(nature.OAK, biomes=MEADOW | HEATH)
CAP = dict(biomes=MARSH, place="ANYWHERE", step_cm=5200, salt=341, fill=0.35, min_clear_cm=300, min_scale=0.45, max_scale=0.95, tilt=4)
GRASS = dict(biomes=MEADOW | HEATH | MARSH, place="ANYWHERE", step_cm=125, salt=381, fill=0.7, min_clear_cm=60, min_scale=0.7, max_scale=1.6, tilt=6, follow_slope=1, max_slope=0.8)
HEATHER = [r for r in nature.LAYERS if r[0] in ("Heather", "HeathPatches")]
ROCKS = ("Rocks", 256, 620, dict(biomes=HEATH, place="ANYWHERE", step_cm=3600, salt=361, fill=0.3, min_clear_cm=200, min_scale=0.7, max_scale=2.4, tilt=8, follow_slope=0.8, max_slope=1.5),
         [(A + "Rock_A", 1), (A + "Rock_B", 1)], dict(end=600))
LAYERS = [
    ("Reeds", 64, 130, dict(biomes=MARSH, place="ANYWHERE", step_cm=360, salt=311, fill=0.5, min_clear_cm=60, min_scale=0.55, max_scale=1.05, tilt=4), [(N + "Reeds", 1)], dict(end=125, shadow=False)),
    ("ReedPatches", 256, 680, dict(biomes=MARSH, place="ANYWHERE", step_cm=1500, salt=321, fill=0.5, min_clear_cm=500, min_scale=0.8, max_scale=1.25, tilt=0), [(N + "ReedPatch", 1)],
     dict(start=105, end=660, shadow=False)),
    ("Grass", 32, 64, GRASS, [(N + "Meadow", 1)], dict(end=60, shadow=False)),
    ("Caps", 256, 620, CAP, [(N + "Mushroom_B", 1)], dict(end=600)),
    ("CapTrunks", 64, 130, dict(CAP, on_server=True), [(N + "Mushroom_B", 1)], dict(solid=True, hidden=True)),
    ("Toadstools", 64, 130, dict(biomes=MARSH, place="ANYWHERE", step_cm=1100, salt=351, fill=0.4, min_clear_cm=100, min_scale=0.6, max_scale=1.5, tilt=6), [(N + "Toadstools", 1)], dict(end=120, shadow=False)),
    ("Alders", 256, 620, OAK, nature.OAKS, dict(end=600)),
    ("AlderTrunks", 64, 130, dict(OAK, on_server=True), nature.OAKS, dict(solid=True, hidden=True)),
    ("MidAlders", 1024, 3200, dict(biomes=MEADOW | HEATH, place="FOREST", step_cm=4000, salt=121, jitter=0.1, min_clear_cm=200, footprint_cm=1700, min_scale=0.9, max_scale=1.12, tilt=0,
                                   follow_slope=1, max_slope=1.0), [(N + "OakMid_A", 1), (N + "OakMid_B", 1)], dict(start=570, end=3000)),
    ("Bushes", 128, 230, dict(biomes=MEADOW | HEATH, place="ANYWHERE", step_cm=1500, salt=331, fill=0.35, min_clear_cm=150, min_scale=0.7, max_scale=1.5, tilt=4, follow_slope=0.7),
     [(N + "Shrub", 60), (A + "Rock_B", 5)], dict(end=210, shadow_near=True)),
    ROCKS,
] + HEATHER
ISLE_LAYERS = [("Grass", 32, 64, dict(GRASS, biomes=HEATH), [(N + "Meadow", 1)], dict(end=60, shadow=False)), ROCKS] + HEATHER


def log(msg):
    unreal.log("[EAST] %s" % msg)


def own(a, folder):
    a.set_editor_property("tags", [TAG])
    a.set_folder_path("East/" + folder)
    return a


# ---------------------------------------------------------------------------
# Модели
# ---------------------------------------------------------------------------
def reed_patch(seed):
    """Тростник издали: 15 x 15 м, по три грани на пучок."""
    m = base.Mesh(seed)
    for _ in range(70):
        x, y, h = m.rng.uniform(-750, 750), m.rng.uniform(-750, 750), m.rng.uniform(150, 260)
        m.tube("Hay", (x, y, -160), (x + m.rng.uniform(-30, 50), y, h), 34, 5, 3)
    return m


def build_models():
    materials, again = wm.build_materials(), town.forced()

    def lack(table, where):
        return {k: v for k, v in table.items() if again(k) or not base.eal.does_asset_exist(where + "/" + k)}
    nature.build_meshes(lack({k: v for k, v in town.MESHES.items() if "Pomor" in k or "Brick" in k}, w.MESH_DIR), materials)
    wm.build(lack({**pm.POMOR, "SM_West_ReedPatch": (lambda: reed_patch(715), "none")}, wm.MESH_DIR), materials)
    kits = town.kit.KIT + "/Meshes"
    table = {k: v for k, v in stm.KIT.items() if any(k.endswith(stm.name(s)) for s in et_styles())}
    old, wm.MESH_DIR = wm.MESH_DIR, kits
    try:
        wm.build(lack({**table, **pm.KIT}, kits), materials)
    finally:
        wm.MESH_DIR = old
    town.kit.build_map_material("MapSea")
    log("модели готовы")


def et_styles():
    return list(es.STATIONS)


# ---------------------------------------------------------------------------
# Земля
# ---------------------------------------------------------------------------
def biome_mask(t, name, size, kinds):
    """Доли биомов для цвета земли: kinds идут в каналы R, G, B."""
    g, (sx, sy) = t.grid, size
    cells = []
    for j in range(sy):
        for i in range(sx):
            q = t.p.to_map(g.x0 + (i + 0.5) * g.size[0] / sx, g.y0 + (j + 0.5) * g.size[1] / sy)
            cells.append(t.p.biome(*q) if t.p.is_land(*q) else -1)
    body = bytearray()
    for j in range(sy):
        for i in range(sx):
            near = [cells[min(max(j + b, 0), sy - 1) * sx + min(max(i + a, 0), sx - 1)] for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 1), (-2, -1), (1, -2), (-1, 2))]
            land = [k for k in near if k >= 0] or [east.MEADOW]
            body += bytes(round(255 * land.count(k) / len(land)) for k in kinds[::-1])
    return w.import_mask(name, sx, sy, body)


def ground_material(t, name, mask=None):
    """Поморье: вереск, топь, луг; у воды ил, на островах камень. Основа та же, что у запада."""
    U, e, op = unreal, base._expr, base._op
    Lerp, Mul, Sub = U.MaterialExpressionLinearInterpolate, U.MaterialExpressionMultiply, U.MaterialExpressionSubtract

    def tint(g, c, litter, wp, xy, col):
        rows = (("Meadow", (0.094, 0.100, 0.044), (0.060, 0.076, 0.030), None),)
        if mask:
            origin = e(g, U.MaterialExpressionConstant2Vector, -2000, -900, r=t.grid.x0, g=t.grid.y0)
            size = e(g, U.MaterialExpressionConstant2Vector, -2000, -800, r=t.grid.size[0], g=t.grid.size[1])
            s = e(g, U.MaterialExpressionTextureSample, -1500, -900, texture=mask, sampler_type=base._sampler(mask))
            base._link(op(g, U.MaterialExpressionDivide, -1650, -900, op(g, Sub, -1800, -900, xy, origin), size), s, "UVs")
            rows += (("Heath", (0.074, 0.058, 0.034), (0.130, 0.060, 0.092), (s, "R")), ("Marsh", (0.070, 0.062, 0.036), (0.112, 0.098, 0.052), (s, "G")))
        for k, (title, low, high, pin) in enumerate(rows):
            y = -1400 + k * 160
            hue = op(g, Lerp, -700, y, col(title + "Low", low, y), col(title + "High", high, y + 70), litter)
            c = op(g, Lerp, -500, y, c, hue, pin) if pin else hue
        z = e(g, U.MaterialExpressionComponentMask, -1800, -700, r=False, g=False, b=True, a=False)
        base._link(wp, z, "")
        low = base._saturate(g, -900, -700, op(g, Mul, -1000, -700, op(g, Sub, -1100, -700, None, z, const_a=wt.SEA + 110.0), None, const_b=1 / 120.0))
        return op(g, Lerp, -350, -900, c, col("MudColor", (0.040, 0.034, 0.026) if mask else (0.105, 0.098, 0.084), -700), low)
    old, base.MAT_DIR = base.MAT_DIR, wm.ROOT + "/Materials"
    try:
        return prov.build_landscape_material(name, tint)
    finally:
        base.MAT_DIR = old


def build_land(world, t, material, label):
    nature.AREA = t.grid

    def carve(pts, dz, half, slope):
        c = unreal.HoeCarveLine()
        nature.put(c, points=[unreal.Vector(x, y, z + dz) for x, y, z in pts], half_width_cm=half, slope_cm=slope)
        return c
    carves = [carve(r, 0, 700, 2600) for r in (w.embankments(t) if t.rails else [])]
    carves += [carve(r, -380, half, 900) for r, half in zip(t.rivers, getattr(t, "river_half", ()))]
    strokes = [nature.stroke(r, 420) for r in t.roads] + [nature.stroke(r, 600, 0.8) for r in t.rails.values()]
    heights = t.heights()
    land = unreal.HoeWorldBuilderLibrary.create_landscape(world, material, base.MAT_DIR + "/LI_Track", nature.grid(), heights, carves, strokes)
    if land is None:
        raise RuntimeError("ландшафт не создан: " + label)
    land.set_actor_label(label)
    log("%s: %d x %d, %.0f..%.0f см" % (label, t.grid.gw, t.grid.gh, min(heights), max(heights)))


def edges(grid, name):
    hx, hy = grid.size[0] / 2, grid.size[1] / 2
    cx, cy = grid.x0 + hx, grid.y0 + hy
    for k, (dx, dy, sx, sy) in enumerate(((hx, 0, 1000, hy), (-hx, 0, 1000, hy), (0, hy, hx, 1000), (0, -hy, hx, 1000))):
        v = own(w.always_loaded(w.actor(unreal.BlockingVolume, "%s_Edge_%d" % (name, k), "", (cx + dx, cy + dy, 10000))), "Bounds")
        _, ext = v.get_actor_bounds(False)
        v.set_actor_scale3d(unreal.Vector(sx / ext.x, sy / ext.y, 30000 / ext.z))


def fill_nature(world, t, plans, name):
    """Карта природы. Топь считается сухой до 1,5 м под водой: тростник растёт из воды, а деревьев в этом биоме нет."""
    nature.AREA = g = t.grid
    isles = isinstance(t, et.Isles)
    blocks = nature.mast_spots() + [nature.stroke(r, 500) for r in t.roads] + [nature.stroke(r, 900) for r in t.rails.values()]
    blocks += [nature.stroke(r, half + 300) for r, half in zip(t.rivers, getattr(t, "river_half", ()))]
    for p in plans:
        blocks += [nature.stroke(line, 600) for line in p.links] + [nature.stroke([q[:2]], 420) for q in p.deck_line]
        blocks += [nature.stroke([p.to_ue(*q) for q in pts], half * 100) for pts, half in p.clear + [(s[0], s[1] + 1.5) for s in p.streets]]
    forest, kinds, water = [], [], []
    for x, y in g.points():
        q = t.p.to_map(x, y)
        land = t.coast(*q) > 0 if isles else t.p.is_land(*q)
        kind = (east.HEATH if isles else t.p.biome(*q)) if land else east.BARE
        kinds.append(kind)
        water.append(wt.SEA - 150.0 if kind == east.MARSH else wt.SEA)
        forest.append(0.0 if isles or not land or kind == east.MARSH else wt.smooth(2.0, 7.0, t.coast(*q)) * t.p.forest(*q) * (0.5 if kind == east.HEATH else 1.0))
    path = "%s/BM_%s" % (nature.DIR, name)
    asset = base.eal.load_asset(path) if base.eal.does_asset_exist(path) else None
    if asset is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.HoeBiomeMap)
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BM_" + name, nature.DIR, unreal.HoeBiomeMap, factory)
    if not unreal.HoeWorldBuilderLibrary.fill_biome_map(world, asset, nature.grid(), forest, blocks, kinds, water):
        raise RuntimeError("карта природы не заполнена: " + name)
    base.eal.save_loaded_asset(asset, False)
    return asset


# ---------------------------------------------------------------------------
# Пути, паром, районы, туман
# ---------------------------------------------------------------------------
def build_rails(t):
    bad = t.network.check()
    if bad:
        raise RuntimeError("пути не прошли проверку: " + "; ".join(bad))
    net = base.by_label("RailNetwork_West")
    lines = [r for r in net.get_editor_property("lines") if r.get_editor_property("section") < FIRST]
    if any(r.get_editor_property("next_section") >= FIRST for r in lines):
        raise RuntimeError("номера стрелок запада дошли до %d" % FIRST)
    for name, src in t.network.lines.items():
        line = unreal.HoeRailLine()
        nature.put(line, title=src["title"], section=src["node"], next_section=src["next"], points=[unreal.Vector(*q) for q in t.rails[name]])
        lines.append(line)
    net.modify()
    net.set_editor_property("lines", lines)
    for code, s in t.network.stations.items():
        (x, y), h = s["dock"], s["heading"]
        z = min((q for r in t.rails.values() for q in r), key=lambda q: math.dist(q[:2], (x, y)))[2]
        at = (x + h[0] * 2000 + h[1] * 545, y + h[1] * 2000 - h[0] * 545, z)
        hub = own(w.always_loaded(w.actor(unreal.HoeStationHub, "Station_" + code, "", at, math.degrees(math.atan2(h[1], h[0])))), "Stations")
        nature.put(hub, station_title=s["title"], home_station=False, platform_model="SM_Kit_Platform" + stm.name(code), canopy_mesh="SM_Kit_Canopy" + stm.name(code))
    sm, bays, seen = base.eal.load_asset(prov.KIT + "SM_Kit_Trestle"), 0, set()
    for line in t.rails.values():
        run = 0.0
        for a, b in zip(line, line[1:]):
            seg = math.dist(a, b)
            rot = unreal.Rotator(roll=0, pitch=math.degrees(math.asin((b[2] - a[2]) / seg)), yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
            while run < seg:
                q = tuple(a[i] + (b[i] - a[i]) * run / seg for i in range(3))
                run += 1200.0
                cell = (round(q[0] / 400), round(q[1] / 400))
                if cell in seen or not (w.on_bridge(t, q) or w.on_bridge(t, a) or w.on_bridge(t, b)):
                    continue
                seen.add(cell)
                c = own(base.spawn(unreal.StaticMeshActor, "E_Trestle_%03d" % bays, ""), "Rails")
                c.set_actor_transform(unreal.Transform(unreal.Vector(*q), rot, unreal.Vector(1, 1, 1)), False, True)
                c.static_mesh_component.set_static_mesh(sm)
                bays += 1
            run -= seg
    log("линий %d, станций %d, пролётов моста %d" % (len(t.network.lines), len(t.network.stations), bays))


def build_ferry(city, isle):
    """Кассы с картами у причалов двух линий и шесть судов: их ведёт AHoeFerry по часам мира."""
    lands = ([], [])
    spot = type("Spot", (), {"code": "Ferry"})
    for k, (line, east_end, at, yaw, board) in enumerate(es.ferry_booths(city, isle)):
        a = math.radians(yaw)
        stop = own(w.actor(unreal.HoeFerryStop, "Ferry_Stop_%d" % k, "", (*at, wt.SEA + 330.0), yaw), "Ferry")
        nature.put(stop, line=line, east_end=east_end)
        own(w.actor(unreal.HoeFerryMap, "Ferry_Map_%d" % k, "", (*board, wt.SEA + 330.0), yaw - 90), "Ferry")
        lands[line].append(unreal.Vector(at[0] + 200 * math.cos(a), at[1] + 200 * math.sin(a), wt.SEA + 335.0))
        town.glow(spot, "Ferry_Stop_%d_Light" % k, (at[0] + 80 * math.cos(a), at[1] + 80 * math.sin(a), wt.SEA + 600), town.AMBER, 30, 1600, 60000.0)
        town.glow(spot, "Ferry_Map_%d_Light" % k, (board[0] + 110 * math.cos(a), board[1] + 110 * math.sin(a), wt.SEA + 590), town.AMBER, 2.5, 500, 20000.0)
    for line, ((out, back), names) in enumerate(zip(es.ferry_keys(city, isle)[0], es.SHIPS)):
        for k, (name, way) in enumerate(zip(names, (out, back) * 2)):
            x, y, yaw = way[0]
            ship = own(w.always_loaded(w.actor(unreal.HoeFerry, "Ferry_Ship_%d%d" % (line, k), "", (x, y, wt.SEA), yaw)), "Ferry")
            nature.put(ship, ship_name=name, line=line, ship_index=k, eastbound=[unreal.Vector(*q) for q in out], westbound=[unreal.Vector(*q) for q in back], landings=lands[line],
                       sail_minutes=es.FERRY["sail"][line])
            ship.hull.set_static_mesh(base.eal.load_asset(prov.KIT + "SM_Kit_Ferry"))
    log("паром: 4 причала, судов %d" % sum(map(len, es.SHIPS)))


def build_districts(t, rocks, plans, far):
    p = t.p
    a = own(w.always_loaded(w.actor(unreal.HoeDistrictMap, "Districts_East", "", (*plans[0].origin, 0))), "Places")
    strait = es.ferry_ways(plans[0], far[2])
    # У берега и в городах район свой, в море всё ближе точки пролива.
    sea = [q[:2] for way in strait for q in way[::4] if all(math.dist(q[:2], c) > 60000 for c in (plans[0].origin, far[2].origin))]
    rows = [(code, title, "Мглистое Поморье", sub, [p.to_ue(*east.moved(q)) for q in pts]) for code, title, sub, pts in east.DISTRICTS]
    rows += [("customs_isle", "Таможенный остров", "Пролив Пепла", "досмотр Державы и Баронств", [far[2].to_ue(u, v) for u, v in ((0, 0), (-250, 0), (250, 0), (0, 200))]),
             ("ash_strait", "Пролив Пепла", "Морской путь", "паромная линия двух материков", sea + [q.origin for k, q in enumerate(far) if k != 2])]
    out = []
    for code, title, province, sub, pts in rows:
        d = unreal.HoeDistrict()
        nature.put(d, id=code, title=title, province=province, subtitle=sub, points=[unreal.Vector2D(*q) for q in pts])
        out.append(d)
    (x0, y0), (x1, y1) = p.to_ue(*SHEET[:2]), p.to_ue(*SHEET[2:])
    kinds = {"port": "TOWN", "customs": "TOWN", "ring": "VILLAGE", "stilts": "VILLAGE", "fishers": "VILLAGE", "chapel": "LANDMARK", "beacon": "LANDMARK", "craft": "CRAFT"}
    marks = [w.map_mark(s.title, kinds[s.kind], s.origin) for s in plans + far if s.kind in kinds]
    names = [w.map_mark(east.TITLE, "LANDMARK", p.to_ue(*east.moved((250, 440)))), w.map_mark("Пролив Пепла", "LANDMARK", p.to_ue(1640, -330))]
    nature.put(a, province_title=east.TITLE, districts=out, own_climate=True, climate=unreal.HoeBiomeId.MISTY_HARBOUR, map_art="MapEast", map_title="Пролив Пепла и Поморье", map_origin=unreal.Vector2D(x0, y0),
               map_size=unreal.Vector2D(x1 - x0, y1 - y0), marks=marks, provinces=names)
    log("районов %d, меток %d" % (len(out), len(marks)))
    # Морской лист: в открытом море видны только очертания материков, порты линии и остров.
    s = own(w.always_loaded(w.actor(unreal.HoeDistrictMap, "Districts_Sea", "", (*far[2].origin, 0))), "Places")
    points = es.open_sea(plans[0], far[2])
    d = unreal.HoeDistrict()
    nature.put(d, id="ash_strait", title="Пролив Пепла", province="Морской путь", subtitle="паромная линия двух материков", points=[unreal.Vector2D(*points[len(points) // 2])])
    (x0, y0), (x1, y1) = p.to_ue(*east.SEA_SHEET[:2]), p.to_ue(*east.SEA_SHEET[2:])
    ports = [w.map_mark(title, "TOWN", at) for title, at in (("Полукружье", es.west_harbour().origin), ("Таможенный остров", far[2].origin), ("Мглистая Пристань", plans[0].origin))]
    names = [w.map_mark(title, "LANDMARK", p.to_ue(*at)) for title, at in (("Дикобережье", (150, -60)), ("Пролив Пепла", (1640, -330)), ("Колыбель", (2300, -150)))]
    nature.put(s, province_title="Пролив Пепла", districts=[d], own_climate=True, climate=unreal.HoeBiomeId.MISTY_HARBOUR, map_art="MapSea", map_title="Пролив Пепла",
               map_origin=unreal.Vector2D(x0, y0), map_size=unreal.Vector2D(x1 - x0, y1 - y0), marks=ports, provinces=names, sea_points=[unreal.Vector2D(*q) for q in points])
    log("морской лист: точек моря %d" % len(points))


def build_fog(t, plans):
    """Низкий туман над топью: плоские пятна у мест, куда приходит игрок. Без радиальной доли пятно невидимо: доли перемножаются."""
    if not hasattr(unreal, "LocalFogVolume"):
        log("тумана нет: в движке нет LocalFogVolume")
        return
    n = 0
    for p in plans:
        if p.kind not in ("stilts", "lair", "chapel", "port", "fishers", "halt") and p.code[0] != "Q":
            continue
        x, y = p.origin
        if p.code[0] == "Q" and t.p.biome(*t.p.to_map(x, y)) != east.MARSH:
            continue
        a = own(w.actor(unreal.LocalFogVolume, p.code + "_Fog", "", (x, y, wt.SEA + 100)), "Fog")
        size = 90.0 if p.kind == "port" else 60.0
        a.set_actor_scale3d(unreal.Vector(size, size, size))
        a.set_editor_property("is_spatially_loaded", True)       # иначе пятна белеют на горизонте
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        nature.put(c, radial_fog_extinction=0.35, height_fog_extinction=0.03 if p.kind == "port" else 0.035, height_fog_falloff=1600.0, height_fog_offset=0.0,
                   fog_albedo=unreal.LinearColor(0.72, 0.80, 0.90, 1.0))
        n += 1
    log("пятен тумана: %d" % n)


def clean(grids):
    town.clean()
    n = 0
    for a in base.actors.get_all_level_actors():
        if isinstance(a, unreal.LandscapeProxy) and any(g.holds(a.get_actor_location().x, a.get_actor_location().y, -100.0) for g in grids):
            base.actors.destroy_actor(a)
            n += 1
    log("убрано кусков земли: %d" % n)


def build():
    full_rebuild = not any(os.environ.get(key) for key in ("HOE_EAST_GRAPH", "HOE_EAST_MODELS", "HOE_EAST_PLACES"))
    if full_rebuild and base.eal.does_asset_exist(w.MAP_PATH + "/Cradle/LI_Track"):
        raise RuntimeError("The E09 terrain has been migrated into the production Cradle. The full legacy rebuild is disabled.")
    if not os.environ.get("HOE_EAST_GRAPH"):
        build_models()
    if os.environ.get("HOE_EAST_MODELS"):
        return
    if os.environ.get("HOE_EAST_GRAPH"):
        for name, layers in (("East", LAYERS), ("Isles", ISLE_LAYERS)):
            nature.build_graph(base.eal.load_asset("%s/BM_%s" % (nature.DIR, name)), "%s/PCG_%s_Nature" % (nature.DIR, name), layers)
        return
    for b in town.HOUSE.values():
        bm.shell(b)
    meshes = {k: base.eal.load_asset(p) for k, p in town.PATHS.items()}
    lost = [k for k, v in meshes.items() if v is None]
    if lost:
        raise RuntimeError("нет моделей: " + ", ".join(lost))
    t, rocks = et.Terrain(FIRST), et.Isles()
    plans, far = es.build(t), es.build_isles(rocks)
    bad = es.check(t, plans) + es.check(rocks, far)
    if bad:
        raise RuntimeError("правило поселений нарушено: " + "; ".join(bad))
    for p in plans + far:
        p.water = wt.SEA
    log("планов %d и %d" % (len(plans), len(far)))
    if os.environ.get("HOE_EAST_PLACES"):
        nature.open_map()
        for a in base.actors.get_all_level_actors():
            if TAG in [str(q) for q in a.tags] and (a.get_actor_label() in ("Districts_East", "Districts_Sea") or a.get_actor_label().endswith("_Fog") or a.get_actor_label().startswith("Ferry_")):
                base.actors.destroy_actor(a)
        build_ferry(plans[0], far[2])
        build_districts(t, rocks, plans, far)
        build_fog(t, plans)
        nature.save()
        return
    world = nature.open_map()
    if base.by_label("Landscape_Cradle_Unified"):
        raise RuntimeError("E09 is part of the unified Cradle Landscape. Refusing the obsolete separate terrain rebuild.")
    mask = biome_mask(t, "T_East_Biomes", (1024, 1536), (east.HEATH, east.MARSH, east.MEADOW))
    materials = ground_material(t, "M_East_Landscape", mask), ground_material(rocks, "M_Isles_Landscape")
    clean((t.grid, rocks.grid))
    build_rails(t)
    build_ferry(plans[0], far[2])
    build_districts(t, rocks, plans, far)
    build_fog(t, plans)
    for land, own_plans, name, mat, layers in ((t, plans, "East", materials[0], LAYERS), (rocks, far, "Isles", materials[1], ISLE_LAYERS)):
        build_land(world, land, mat, "Landscape_" + name)
        edges(land.grid, name)
        for p in own_plans:
            if p.pads or p.streets or p.links:
                town.shape_ground(world, p)
        biome = fill_nature(world, land, own_plans, name)
        ground = base.height = biome.get_ground_z
        for p in own_plans:
            town.build_plan(p, meshes, ground)
        graph = nature.build_graph(biome, "%s/PCG_%s_Nature" % (nature.DIR, name), layers)
        nature.place_volume(graph, "Nature_" + name, (land.grid.x0, land.grid.y0, *land.grid.size))
    sea = base.by_label("Sea")                      # одна гладь на оба материка
    sea.modify()
    sea.set_actor_location(unreal.Vector(1000000.0, -800000.0, wt.SEA), False, True)
    sea.set_actor_scale3d(unreal.Vector(180000, 180000, 1))
    nature.save()


if __name__ == "__main__":
    build()
