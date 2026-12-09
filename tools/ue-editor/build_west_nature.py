#!/usr/bin/env python3
"""Лес, вереск, споровые низины, луга, тайга и камни севера на Province_West через PCG (docs/41 §5.3, §6.4).

Запуск при закрытом редакторе, после build_west_settlements.py (он заполняет карту природы):
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_west_nature.py" -RenderOffscreen -SCCProvider=None -unattended

Деревья в карту не сохраняются. Граф PCG_West_Nature сажает их вокруг игрока на ходу по карте природы BM_West.
Чтобы изменить густоту, правьте LAYERS ниже или сам граф в редакторе: повторный запуск пересобирает граф по LAYERS.
"""
import json
import math
import os
import random
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_province_west as w  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import west_meshes as wm  # noqa: E402
import west_settlements as ws  # noqa: E402
import west_terrain as wt  # noqa: E402

DIR = "/Game/HOE/World/West"
MAP_ASSET, GRAPH_ASSET = DIR + "/BM_West", DIR + "/PCG_West_Nature"
A = base.MESH_DIR + "/SM_Ashwood_"
P = w.MESH_DIR + "/SM_W05_"
N = wm.MESH_DIR + "/SM_West_"
BOR, HEATH, SPORE, MEADOW, TAIGA, SNOW, DUNE, BEECH = (1 << k for k in range(8))     # биты UHoePlantingSettings::Biomes
BARE = 8                                   # озеро и море: там ничего не растёт
NEW = HEATH | SPORE | MEADOW | BEECH
TREES = [(A + "Larch_A", 40), (A + "Larch_B", 28), (A + "Larch_C", 25), (A + "LarchDead", 3)]
TREE = dict(biomes=BOR, place="FOREST", step_cm=560, salt=11, min_clear_cm=350, min_scale=0.75, max_scale=1.3, tilt=2.5)
OAKS = [(N + "Oak_A", 40), (N + "Oak_B", 35), (N + "Oak_C", 25)]
OAK = dict(biomes=NEW, place="FOREST", step_cm=1000, salt=111, min_clear_cm=600, min_scale=0.75, max_scale=1.2, tilt=2)
SPRUCES = [(N + "Spruce_A", 45), (N + "Spruce_B", 30), (N + "Spruce_C", 25)]
SPRUCE = dict(biomes=TAIGA, place="FOREST", step_cm=640, salt=211, min_clear_cm=350, min_scale=0.75, max_scale=1.25, tilt=2)
SHROOMS = [(N + "Mushroom_A", 2), (N + "Mushroom_B", 5)]
SHROOM = dict(biomes=SPORE, place="OPEN", step_cm=2600, salt=141, fill=0.55, min_clear_cm=500, min_scale=0.7, max_scale=1.35, tilt=3)
M = 100
GREAT_FAN = 24000           # вокруг Великого Осколка лес лежит веером: build_west_settlements.py

# Слой: имя, ячейка PCG в метрах, радиус посадки в метрах, посадка, модели с весами, настройки экземпляров.
LAYERS = [
    ("Trees", 256, 620, TREE, TREES, dict(end=600)),
    # Те же места и модели, но невидимые: столкновения нужны только рядом с игроком.
    ("Trunks", 64, 130, dict(TREE, on_server=True), TREES, dict(solid=True, hidden=True)),
    ("MidForest", 1024, 3200, dict(biomes=BOR, place="FOREST", step_cm=4000, salt=21, jitter=0.1, min_clear_cm=200, footprint_cm=1700, min_scale=0.9,
                                   max_scale=1.12, tilt=0, follow_slope=1, max_slope=1.0), [(P + "ForestMid_A", 1), (P + "ForestMid_B", 1)],
     dict(start=570, end=3000)),
    ("FarForest", 2048, 14000, dict(biomes=BOR, place="FOREST", step_cm=16000, salt=31, jitter=0.1, min_clear_cm=0, footprint_cm=5800, min_scale=0.95,
                                    max_scale=1.1, tilt=0, follow_slope=1, max_slope=1.0), [(P + "ForestFar_A", 1), (P + "ForestFar_B", 1)],
     dict(start=2900, end=40000, shadow=False)),     # без end движок не учитывает start
    ("Undergrowth", 128, 230, dict(biomes=BOR, place="FOREST", step_cm=620, salt=41, fill=0.75, min_clear_cm=150, min_scale=0.7, max_scale=1.5, tilt=4, follow_slope=0.7),
     [(A + "Shrub", 60), (P + "Sapling", 34), (A + "Stump", 7), (A + "FallenLog", 7), (A + "Rock_A", 5), (A + "Rock_B", 9)], dict(end=210, shadow_near=True)),
    ("Edge", 128, 230, dict(biomes=BOR, place="EDGE", step_cm=560, salt=51, fill=0.8, min_clear_cm=150, min_scale=0.8, max_scale=1.7, tilt=4, follow_slope=0.7),
     [(A + "Shrub", 60), (P + "Sapling", 40)], dict(end=210, shadow_near=True)),
    ("Grass", 32, 64, dict(biomes=BOR, place="ANYWHERE", step_cm=120, salt=61, fill=0.8, min_clear_cm=60, min_scale=0.8, max_scale=1.8, tilt=6, follow_slope=1, max_slope=0.8),
     [(A + "Grass", 1)], dict(end=60, shadow=False)),
    # Прибрежье и Засевье: дубравы островами, между ними вереск или луг.
    ("Oaks", 256, 620, OAK, OAKS, dict(end=600)),
    ("OakTrunks", 64, 130, dict(OAK, on_server=True), OAKS, dict(solid=True, hidden=True)),
    ("MidOaks", 1024, 3200, dict(biomes=NEW, place="FOREST", step_cm=4000, salt=121, jitter=0.1, min_clear_cm=200, footprint_cm=1700, min_scale=0.9,
                                 max_scale=1.12, tilt=0, follow_slope=1, max_slope=1.0), [(N + "OakMid_A", 1), (N + "OakMid_B", 1)], dict(start=570, end=3000)),
    ("FarOaks", 2048, 14000, dict(biomes=NEW, place="FOREST", step_cm=16000, salt=131, jitter=0.1, min_clear_cm=0, footprint_cm=5800, min_scale=0.95,
                                  max_scale=1.1, tilt=0, follow_slope=1, max_slope=1.0), [(N + "OakFar_A", 1), (N + "OakFar_B", 1)],
     dict(start=2900, end=40000, shadow=False)),
    ("OakEdge", 128, 230, dict(biomes=NEW, place="EDGE", step_cm=700, salt=151, fill=0.6, min_clear_cm=150, min_scale=0.7, max_scale=1.5, tilt=4, follow_slope=0.7),
     [(N + "Shrub", 60), (A + "Rock_A", 4), (A + "Rock_B", 8)], dict(end=210, shadow_near=True)),
    ("Heather", 32, 64, dict(biomes=HEATH, place="OPEN", step_cm=170, salt=161, fill=0.72, min_clear_cm=90, min_scale=0.8, max_scale=1.5, tilt=5, follow_slope=1,
                             max_slope=0.8), [(N + "Heather_A", 3), (N + "Heather_B", 2)], dict(end=60, shadow=False)),
    ("HeathPatches", 128, 230, dict(biomes=HEATH, place="OPEN", step_cm=820, salt=171, fill=0.62, min_clear_cm=500, min_scale=0.8, max_scale=1.4, tilt=0, follow_slope=1,
                                    max_slope=0.7), [(N + "HeathPatch_A", 1), (N + "HeathPatch_B", 1)], dict(start=50, end=220, shadow=False)),
    ("Meadow", 32, 64, dict(biomes=NEW, place="ANYWHERE", step_cm=115, salt=181, fill=0.75, min_clear_cm=60, min_scale=0.7, max_scale=1.5, tilt=6, follow_slope=1,
                            max_slope=0.8), [(N + "Meadow", 1)], dict(end=60, shadow=False)),
    ("Mushrooms", 256, 620, SHROOM, SHROOMS, dict(end=600)),
    ("MushroomTrunks", 64, 130, dict(SHROOM, on_server=True), SHROOMS, dict(solid=True, hidden=True)),
    ("Toadstools", 64, 130, dict(biomes=SPORE, place="ANYWHERE", step_cm=640, salt=191, fill=0.5, min_clear_cm=100, min_scale=0.6, max_scale=1.6, tilt=6, follow_slope=0.8),
     [(N + "Toadstools", 1)], dict(end=120, shadow=False)),
    # Веерная Тайга: ельник, на снегу и дюнах только камни.
    ("Spruces", 256, 620, SPRUCE, SPRUCES, dict(end=600)),
    ("SpruceTrunks", 64, 130, dict(SPRUCE, on_server=True), SPRUCES, dict(solid=True, hidden=True)),
    ("MidSpruces", 1024, 3200, dict(biomes=TAIGA, place="FOREST", step_cm=4000, salt=221, jitter=0.1, min_clear_cm=200, footprint_cm=1700, min_scale=0.9,
                                    max_scale=1.12, tilt=0, follow_slope=1, max_slope=1.0), [(N + "SpruceMid_A", 1), (N + "SpruceMid_B", 1)], dict(start=570, end=3000)),
    ("FarSpruces", 2048, 14000, dict(biomes=TAIGA, place="FOREST", step_cm=16000, salt=231, jitter=0.1, min_clear_cm=0, footprint_cm=5800, min_scale=0.95,
                                     max_scale=1.1, tilt=0, follow_slope=1, max_slope=1.0), [(N + "SpruceFar_A", 1), (N + "SpruceFar_B", 1)],
     dict(start=2900, end=40000, shadow=False)),
    ("TaigaFloor", 128, 230, dict(biomes=TAIGA, place="ANYWHERE", step_cm=760, salt=241, fill=0.5, min_clear_cm=150, min_scale=0.6, max_scale=1.4, tilt=4, follow_slope=0.7),
     [(N + "SpruceSapling", 40), (N + "Shrub", 25), (A + "FallenLog", 8), (A + "Stump", 5), (A + "Rock_A", 6), (A + "Rock_B", 12)], dict(end=210, shadow_near=True)),
    ("TaigaGrass", 32, 64, dict(biomes=TAIGA, place="ANYWHERE", step_cm=140, salt=251, fill=0.6, min_clear_cm=60, min_scale=0.7, max_scale=1.4, tilt=6, follow_slope=1,
                                max_slope=0.8), [(N + "Meadow", 1)], dict(end=60, shadow=False)),
    ("NorthRocks", 256, 620, dict(biomes=SNOW | DUNE, place="ANYWHERE", step_cm=3400, salt=261, fill=0.35, min_clear_cm=200, min_scale=0.8, max_scale=3.5, tilt=8, follow_slope=0.8,
                                  max_slope=1.5), [(A + "Rock_A", 1), (A + "Rock_B", 1)], dict(end=600)),
]


def log(msg):
    unreal.log("[NATURE] %s" % msg)


# ---------------------------------------------------------------------------
# Карта природы
# ---------------------------------------------------------------------------
AREA = None                 # земля, с которой идёт работа: None запад, иначе east_terrain.Grid (build_east.py)


def grid():
    g = unreal.HoeLandscapeGrid()
    w0, h0, x0, y0 = (AREA.gw, AREA.gh, AREA.x0, AREA.y0) if AREA else (wt.GW, wt.GH, wt.X0, wt.Y0)
    for k, v in (("coarse_x", w0), ("coarse_y", h0), ("upsample", wt.UPSAMPLE), ("quad_cm", wt.QUAD),
                 ("origin", unreal.Vector2D(x0, y0)), ("proxy_components", 4)):
        g.set_editor_property(k, v)
    return g


def stroke(pts, half, strength=1.0):
    s = unreal.HoeTrackStroke()
    s.set_editor_property("points", [unreal.Vector2D(q[0], q[1]) for q in pts])
    s.set_editor_property("half_width_cm", half)
    s.set_editor_property("strength", strength)
    return s


def forest_cover(t):
    """Лес с карт провинций и биом каждой точки. В бору и тайге вне лесных пятен остаются перелески, у соседей открытое место; у моря, в озере, на снегу и дюнах леса нет."""
    out, kinds, water, known = [], [], [], {}
    lake = [f(q[k] for q in w.west.LAKE) + pad for f, pad in ((min, -3), (max, 3)) for k in (0, 1)]
    for j in range(wt.GH):
        for i in range(wt.GW):
            px, py = t.p.to_map(wt.X0 + i * wt.STEP, wt.Y0 + j * wt.STEP)
            by_lake = lake[0] < px < lake[2] and lake[1] < py < lake[3]
            x, y = wt.X0 + i * wt.STEP, wt.Y0 + j * wt.STEP
            shore_cm = t.lake(x, y) if by_lake else 1e9
            water.append(wt.LAKE if shore_cm < 2400 else wt.SEA)
            if not t.p.is_land(px, py):
                out.append(0.0)
                kinds.append(BARE)
                continue
            cell = (int(px * 2), int(py * 2))
            if cell not in known:
                known[cell] = t.p.biome(px, py)
            kind = known[cell]
            if shore_cm < 1500:
                kind = BARE
            kinds.append(kind)
            if kind in (BARE, w.west.SNOW, w.west.DUNE):
                out.append(0.0)
                continue
            bor = t.p.zone_at(px, py) == 1 or kind == w.west.TAIGA
            shore = wt.smooth(2.0, 7.0, t.coast(px, py))
            out.append(shore * (max(0.26, min(1.0, 0.24 + 1.1 * t.p.forest(px, py))) if bor else min(1.0, 1.1 * t.p.forest(px, py))))
    return out, kinds, water


def mast_spots():
    """Вырубки у причальных мачт: их места считает tools/world/airways.py."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "world", "airways.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [stroke([(m["x"], m["y"])], 2500) for m in json.load(f)["masts"].values()]


def fill_map(world, t, plans, fires=()):
    obstacles = [stroke([q], 900) for q in fires] + mast_spots()
    obstacles += [stroke(r, 500) for r in t.roads] + [stroke(r, 900) for r in t.rails.values()] + [stroke(r, 2300) for r in t.rivers]
    obstacles += [stroke([t.p.to_ue(q[0], q[1])], q[2] * t.p.cm) for q in w.west.TAR_PITS]
    obstacles += [stroke([t.p.to_ue(*q)], GREAT_FAN if t.p.code(*q) == "W01" else 6000) for q in w.west.SHARDS]
    obstacles += [stroke([t.p.to_ue(*q[:2])], 5000) for q in w.west.ISLES]
    obstacles += [stroke([t.p.to_ue(*q)], 2500) for q in w.west.KILNS]
    code = {p.code: p for p in plans}
    if {ws.STUZHEN[0], ws.RIDGE[0]} <= set(code):       # просека под канаткой
        obstacles.append(stroke([q[:2] for q in ws.cable(t, code[ws.STUZHEN[0]], code[ws.RIDGE[0]])], 600))
    for p in plans:
        obstacles += [stroke(line, 600) for line in p.links]
        obstacles += [stroke([p.to_ue(*q) for q in pts], half * M) for pts, half in p.clear + [(s[0], s[1] + 1.5) for s in p.streets]]
    asset = base.eal.load_asset(MAP_ASSET) if base.eal.does_asset_exist(MAP_ASSET) else None
    if asset is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.HoeBiomeMap)
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BM_West", DIR, unreal.HoeBiomeMap, factory)
    forest, kinds, water = forest_cover(t)
    if not unreal.HoeWorldBuilderLibrary.fill_biome_map(world, asset, grid(), forest, obstacles, kinds, water):
        raise RuntimeError("карта природы не заполнена")
    base.eal.save_loaded_asset(asset, False)
    log("карта природы: помех %d" % len(obstacles))
    return asset


# ---------------------------------------------------------------------------
# Модели: саженец и куртины дальнего леса
# ---------------------------------------------------------------------------
def patch(seed, size, step, sides, tiers, trunk, leaf="Needles"):
    """Кусок леса size x size см из простых деревьев с тем же шагом и ростом, что у настоящих."""
    m, rng = base.Mesh(seed), random.Random(seed)
    n = int(size / step)
    for i in range(n * n):
        x, y = ((i % n + rng.uniform(0.1, 0.9)) / n - 0.5) * size, ((i // n + rng.uniform(0.1, 0.9)) / n - 0.5) * size
        h = rng.choice((2900, 2900, 3500, 1700)) * rng.uniform(0.75, 1.25)
        if trunk:
            m.tube("Bark", (x, y, -400), (x, y, h * 0.6), 45, 25, 3)
        for k in range(tiers):
            f = k / float(tiers)
            lo, hi = h * (0.26 + 0.70 * f), h * (1.0 if k == tiers - 1 else 0.26 + 0.70 * (f + 1.35 / tiers))
            r, off = h * (0.150 - 0.085 * f) * step / (560.0 if trunk else 900.0) ** 1.0 * (1.0 if trunk else 0.8), rng.uniform(0, 6.28)
            r = min(r, step * 0.75)
            ring = [(x + r * math.cos(off + 6.2832 * q / sides), y + r * math.sin(off + 6.2832 * q / sides), lo) for q in range(sides)]
            shade = rng.uniform(0.6, 0.95)
            for q in range(sides):
                m.face(leaf, [ring[q], ring[(q + 1) % sides], (x, y, hi)], (x, y, lo), shade)
    return m


MESHES = {
    "SM_W05_Sapling": (lambda: base.larch(71, 420, 6, 9, 0.08), "none"),
    "SM_W05_ForestMid_A": (lambda: patch(72, 4000, 600, 5, 3, True), "none"),
    "SM_W05_ForestMid_B": (lambda: patch(73, 4000, 600, 5, 3, True), "none"),
    "SM_W05_ForestFar_A": (lambda: patch(74, 16000, 1000, 4, 1, False), "none"),
    "SM_W05_ForestFar_B": (lambda: patch(75, 16000, 1000, 4, 1, False), "none"),
}


TAIGA_MESHES = {
    "SM_West_SpruceSapling": (lambda: wm.spruce(281, 380, 6, 8, 0.06, 0.20), "none"),
    "SM_West_SpruceMid_A": (lambda: patch(282, 4000, 680, 5, 3, True, "Spruce"), "none"),
    "SM_West_SpruceMid_B": (lambda: patch(283, 4000, 680, 5, 3, True, "Spruce"), "none"),
    "SM_West_SpruceFar_A": (lambda: patch(284, 16000, 1000, 4, 1, False, "Spruce"), "none"),
    "SM_West_SpruceFar_B": (lambda: patch(285, 16000, 1000, 4, 1, False, "Spruce"), "none"),
}


def build_meshes(table, materials):
    old, base.MESH_DIR, out = base.MESH_DIR, w.MESH_DIR, {}
    try:
        for name, (fn, collision) in table.items():
            mesh = fn()
            dyn, slots = base.to_dynamic(mesh)
            sm = base.write_static_mesh(name, dyn, materials, slots, collision)
            base.set_simple_collision(sm, collision, mesh)
            base.eal.save_loaded_asset(sm, False)
            out[name] = sm
            log("%s: %d треугольников" % (name, sum(len(p[3]) for p in mesh.parts.values())))
    finally:
        base.MESH_DIR = old
    return out


# ---------------------------------------------------------------------------
# Граф PCG
# ---------------------------------------------------------------------------
def put(obj, **props):
    for k, v in props.items():
        obj.set_editor_property(k, v)
    return obj


def descriptor(mesh, how):
    d = unreal.PCGSoftISMComponentDescriptor()
    solid, hidden = how.get("solid", False), how.get("hidden", False)
    put(d, static_mesh=mesh, cast_shadow=how.get("shadow", True) and not hidden, visible=not hidden, hidden_in_game=hidden,
        can_ever_affect_navigation=solid, affect_dynamic_indirect_lighting=False, affect_distance_field_lighting=False,
        instance_min_draw_distance=how.get("start", 0) * M, instance_end_cull_distance=how.get("end", 0) * M,
        instance_start_cull_distance=int(how.get("end", 0) * M * 0.92))
    body = d.get_editor_property("body_instance")
    body.set_editor_property("collision_profile_name", "BlockAll" if solid else "NoCollision")
    d.set_editor_property("body_instance", body)
    return d


def build_graph(biome, path=GRAPH_ASSET, layers=None):
    layers = layers or LAYERS
    seen.clear()
    if base.eal.does_asset_exist(path):
        graph = base.eal.load_asset(path)
        for n in list(graph.get_editor_property("nodes")):
            graph.remove_node(n)
    else:
        graph = unreal.AssetToolsHelpers.get_asset_tools().create_asset(path.rsplit("/", 1)[1], DIR, unreal.PCGGraph, unreal.PCGGraphFactory())
    put(graph, use_hierarchical_generation=True, use2d_grid=True, hi_gen_grid_size=unreal.PCGHiGenGrid.GRID2048)
    radii = graph.get_editor_property("generation_radii")
    for row, (name, cell, reach, planting, meshes, how) in enumerate(layers):
        size_node, size = graph.add_node_of_type(unreal.PCGHiGenGridSizeSettings)
        size.set_editor_property("hi_gen_grid_size", getattr(unreal.PCGHiGenGrid, "GRID%d" % cell))
        plant_node, plant = graph.add_node_of_type(unreal.HoePlantingSettings)
        props = dict(planting)
        put(plant, map=biome, place=getattr(unreal.HoePlantingPlace, props.pop("place")), **props)
        spawn_node, spawner = graph.add_node_of_type(unreal.PCGStaticMeshSpawnerSettings)
        spawner.set_mesh_selector_type(unreal.PCGMeshSelectorWeighted)
        entries = []
        for path, weight in meshes:
            e = unreal.PCGMeshSelectorWeightedEntry()
            put(e, descriptor=descriptor(base.eal.load_asset(path), how), weight=weight)
            entries.append(e)
        spawner.get_editor_property("mesh_selector_parameters").set_editor_property("mesh_entries", entries)
        # Одинаковое зерно у Trees и Trunks: видимое дерево и его ствол получают одну модель.
        spawner.set_editor_property("seed", 1907 + planting["salt"])
        graph.add_edge(graph.get_input_node(), "In", size_node, "In")
        graph.add_edge(size_node, "Out", plant_node, "In")
        graph.add_edge(plant_node, "Out", spawn_node, "In")
        for col, (n, title) in enumerate(((size_node, None), (plant_node, name), (spawn_node, name + "Meshes"))):
            n.set_node_position(300 + col * 320, row * 220)
            if title:
                n.set_editor_property("node_title", title)
        radius = unreal.PerQualityLevelFloat()
        key = "radius%d" % (cell * 100)
        radius.set_editor_property("default", max(float(reach * M), radii.get_editor_property(key).get_editor_property("default")
                                                  if key in seen else 0.0))
        radii.set_editor_property(key, radius)
        seen.add(key)
    graph.set_editor_property("generation_radii", radii)
    graph.force_notification_for_editor()
    base.eal.save_loaded_asset(graph, False)
    log("граф: слоёв %d, узлов %d" % (len(layers), len(graph.get_editor_property("nodes"))))
    return graph


seen = set()


def place_volume(graph, label="Nature_West", box=(wt.X0, wt.Y0, wt.NX * wt.COMPONENT, wt.NY * wt.COMPONENT)):
    for a in base.actors.get_all_level_actors():
        if isinstance(a, unreal.PCGVolume) and a.get_actor_label() == label:
            base.actors.destroy_actor(a)
    cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
    v = w.always_loaded(w.actor(unreal.PCGVolume, label, "Nature", (cx, cy, 10000)))
    v.set_actor_scale3d(unreal.Vector(1, 1, 1))     # у PCGVolume свой начальный масштаб
    _, ext = v.get_actor_bounds(False)
    v.set_actor_scale3d(unreal.Vector(box[2] / 2 / ext.x, box[3] / 2 / ext.y, 60000 / ext.z))
    c = v.get_editor_property("pcg_component")
    # Сначала посадка на ходу, потом деление и граф: иначе редактор создаст актор на каждую ячейку провинции.
    c.set_editor_property("generation_trigger", unreal.PCGComponentGenerationTrigger.GENERATE_AT_RUNTIME)
    put(c, seed=505, is_component_partitioned=True)
    c.set_graph(graph)
    for a in base.actors.get_all_level_actors():
        if isinstance(a, unreal.PCGWorldActor):
            a.modify()
            a.set_editor_property("treat_editor_viewport_as_generation_source", True)
            log("лес виден и в окне редактора")


def open_map():
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(w.MAP_PATH):
        raise RuntimeError("не открыта карта " + w.MAP_PATH)
    base.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    lib = unreal.WorldPartitionBlueprintLibrary
    found = lib.get_actor_descs()
    descs = found[1] if isinstance(found, tuple) else found
    lib.load_actors([d.get_editor_property("guid") for d in descs])
    log("акторов на карте: %d" % len(base.actors.get_all_level_actors()))
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def save():
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")
    log("готово")


def build():
    if not base.eal.does_asset_exist(MAP_ASSET):
        raise RuntimeError("нет %s: сначала build_west_settlements.py" % MAP_ASSET)
    if not os.environ.get("HOE_GRAPH_ONLY"):
        materials = wm.build_materials()
        build_meshes({k: v for k, v in MESHES.items() if not base.eal.does_asset_exist(w.MESH_DIR + "/" + k)}, materials)
        wm.build({**wm.NATURE, **TAIGA_MESHES}, materials)
    graph = build_graph(base.eal.load_asset(MAP_ASSET))
    if os.environ.get("HOE_GRAPH_ONLY"):
        return
    open_map()
    place_volume(graph)
    save()


if __name__ == "__main__":
    build()
