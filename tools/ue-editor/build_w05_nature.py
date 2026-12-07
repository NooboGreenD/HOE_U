#!/usr/bin/env python3
"""Лес, подлесок и трава Province_W05 через PCG (docs/21 §5.3).

Запуск при закрытом редакторе, после build_w05_settlements.py (он заполняет карту природы):
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_w05_nature.py" -RenderOffscreen -SCCProvider=None -unattended

Деревья в карту не сохраняются. Граф PCG_W05_Nature сажает их вокруг игрока на ходу по карте природы BM_W05.
Чтобы изменить густоту, правьте LAYERS ниже или сам граф в редакторе: повторный запуск пересобирает граф по LAYERS.
"""
import math
import os
import random
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_province_w05 as w  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import w05_terrain as wt  # noqa: E402

DIR = "/Game/HOE/World/W05"
MAP_ASSET, GRAPH_ASSET = DIR + "/BM_W05", DIR + "/PCG_W05_Nature"
A = base.MESH_DIR + "/SM_Ashwood_"
P = w.MESH_DIR + "/SM_W05_"
TREES = [(A + "Larch_A", 40), (A + "Larch_B", 28), (A + "Larch_C", 25), (A + "LarchDead", 3)]
TREE = dict(place="FOREST", step_cm=560, salt=11, min_clear_cm=350, min_scale=0.75, max_scale=1.3, tilt=2.5)
M = 100

# Слой: имя, ячейка PCG в метрах, радиус посадки в метрах, посадка, модели с весами, настройки экземпляров.
LAYERS = [
    ("Trees", 256, 620, TREE, TREES, dict(end=600)),
    # Те же места и модели, но невидимые: столкновения нужны только рядом с игроком.
    ("Trunks", 64, 130, dict(TREE, on_server=True), TREES, dict(solid=True, hidden=True)),
    ("MidForest", 1024, 3200, dict(place="FOREST", step_cm=4000, salt=21, jitter=0.1, min_clear_cm=200, footprint_cm=1700, min_scale=0.9,
                                   max_scale=1.12, tilt=0, follow_slope=1, max_slope=1.0), [(P + "ForestMid_A", 1), (P + "ForestMid_B", 1)],
     dict(start=570, end=3000)),
    ("FarForest", 2048, 14000, dict(place="FOREST", step_cm=16000, salt=31, jitter=0.1, min_clear_cm=0, footprint_cm=5800, min_scale=0.95,
                                    max_scale=1.1, tilt=0, follow_slope=1, max_slope=1.0), [(P + "ForestFar_A", 1), (P + "ForestFar_B", 1)],
     dict(start=2900, end=40000, shadow=False)),     # без end движок не учитывает start
    ("Undergrowth", 128, 230, dict(place="FOREST", step_cm=620, salt=41, fill=0.75, min_clear_cm=150, min_scale=0.7, max_scale=1.5, tilt=4, follow_slope=0.7),
     [(A + "Shrub", 60), (P + "Sapling", 34), (A + "Stump", 7), (A + "FallenLog", 7), (A + "Rock_A", 5), (A + "Rock_B", 9)], dict(end=210, shadow_near=True)),
    ("Edge", 128, 230, dict(place="EDGE", step_cm=560, salt=51, fill=0.8, min_clear_cm=150, min_scale=0.8, max_scale=1.7, tilt=4, follow_slope=0.7),
     [(A + "Shrub", 60), (P + "Sapling", 40)], dict(end=210, shadow_near=True)),
    ("Grass", 32, 64, dict(place="ANYWHERE", step_cm=120, salt=61, fill=0.8, min_clear_cm=60, min_scale=0.8, max_scale=1.8, tilt=6, follow_slope=1, max_slope=0.8),
     [(A + "Grass", 1)], dict(end=60, shadow=False)),
]


def log(msg):
    unreal.log("[NATURE] %s" % msg)


# ---------------------------------------------------------------------------
# Карта природы
# ---------------------------------------------------------------------------
def grid():
    g = unreal.HoeLandscapeGrid()
    for k, v in (("coarse_x", wt.GW), ("coarse_y", wt.GH), ("upsample", wt.UPSAMPLE), ("quad_cm", wt.QUAD),
                 ("origin", unreal.Vector2D(wt.X0, wt.Y0)), ("proxy_components", 4)):
        g.set_editor_property(k, v)
    return g


def stroke(pts, half, strength=1.0):
    s = unreal.HoeTrackStroke()
    s.set_editor_property("points", [unreal.Vector2D(q[0], q[1]) for q in pts])
    s.set_editor_property("half_width_cm", half)
    s.set_editor_property("strength", strength)
    return s


def forest_cover(t):
    """Лес с карты провинции; вне лесных пятен остаются перелески, у моря и на голых мысах леса нет."""
    out = []
    for j in range(wt.GH):
        for i in range(wt.GW):
            px, py = t.p.to_map(wt.X0 + i * wt.STEP, wt.Y0 + j * wt.STEP)
            if not t.p.is_land(px, py):
                out.append(0.0)
                continue
            shore = wt.smooth(2.0, 7.0, t.coast(px, py))
            out.append(shore * max(0.26, min(1.0, 0.24 + 1.1 * t.p.forest(px, py))))
    return out


def fill_map(world, t, plans):
    obstacles = [stroke(r, 500) for r in t.roads] + [stroke(r, 900) for r in t.rails.values()] + [stroke(r, 2300) for r in t.rivers]
    obstacles += [stroke([t.p.to_ue(q[0], q[1])], q[2] * t.p.cm) for q in w.w05.TAR_PITS]
    obstacles += [stroke([t.p.to_ue(*q)], 6000) for q in w.w05.SHARDS] + [stroke([t.p.to_ue(*q)], 2500) for q in w.w05.KILNS]
    for p in plans:
        obstacles += [stroke([p.to_ue(*q) for q in pts], half * M) for pts, half in p.clear + [(s[0], s[1] + 1.5) for s in p.streets]]
    asset = base.eal.load_asset(MAP_ASSET) if base.eal.does_asset_exist(MAP_ASSET) else None
    if asset is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.HoeBiomeMap)
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BM_W05", DIR, unreal.HoeBiomeMap, factory)
    if not unreal.HoeWorldBuilderLibrary.fill_biome_map(world, asset, grid(), forest_cover(t), obstacles):
        raise RuntimeError("карта природы не заполнена")
    base.eal.save_loaded_asset(asset, False)
    log("карта природы: помех %d" % len(obstacles))
    return asset


# ---------------------------------------------------------------------------
# Модели: саженец и куртины дальнего леса
# ---------------------------------------------------------------------------
def patch(seed, size, step, sides, tiers, trunk):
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
                m.face("Needles", [ring[q], ring[(q + 1) % sides], (x, y, hi)], (x, y, lo), shade)
    return m


MESHES = {
    "SM_W05_Sapling": (lambda: base.larch(71, 420, 6, 9, 0.08), "none"),
    "SM_W05_ForestMid_A": (lambda: patch(72, 4000, 600, 5, 3, True), "none"),
    "SM_W05_ForestMid_B": (lambda: patch(73, 4000, 600, 5, 3, True), "none"),
    "SM_W05_ForestFar_A": (lambda: patch(74, 16000, 1000, 4, 1, False), "none"),
    "SM_W05_ForestFar_B": (lambda: patch(75, 16000, 1000, 4, 1, False), "none"),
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


def build_graph(biome):
    if base.eal.does_asset_exist(GRAPH_ASSET):
        graph = base.eal.load_asset(GRAPH_ASSET)
        for n in list(graph.get_editor_property("nodes")):
            graph.remove_node(n)
    else:
        graph = unreal.AssetToolsHelpers.get_asset_tools().create_asset("PCG_W05_Nature", DIR, unreal.PCGGraph, unreal.PCGGraphFactory())
    put(graph, use_hierarchical_generation=True, use2d_grid=True, hi_gen_grid_size=unreal.PCGHiGenGrid.GRID2048)
    radii = graph.get_editor_property("generation_radii")
    for row, (name, cell, reach, planting, meshes, how) in enumerate(LAYERS):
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
    log("граф: слоёв %d, узлов %d" % (len(LAYERS), len(graph.get_editor_property("nodes"))))
    return graph


seen = set()


def place_volume(graph):
    for a in base.actors.get_all_level_actors():
        if isinstance(a, unreal.PCGVolume):
            base.actors.destroy_actor(a)
    cx, cy = wt.X0 + wt.NX * wt.COMPONENT / 2, wt.Y0 + wt.NY * wt.COMPONENT / 2
    v = w.always_loaded(w.actor(unreal.PCGVolume, "Nature_W05", "Nature", (cx, cy, 10000)))
    v.set_actor_scale3d(unreal.Vector(1, 1, 1))     # у PCGVolume свой начальный масштаб
    _, ext = v.get_actor_bounds(False)
    v.set_actor_scale3d(unreal.Vector(wt.NX * wt.COMPONENT / 2 / ext.x, wt.NY * wt.COMPONENT / 2 / ext.y, 60000 / ext.z))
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


def remove_old_forest():
    old = [a for a in base.actors.get_all_level_actors() if a.get_actor_label().startswith("Forest_")]
    for a in old:
        base.actors.destroy_actor(a)
    log("убрано старых кусков леса: %d" % len(old))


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
        raise RuntimeError("нет %s: сначала build_w05_settlements.py" % MAP_ASSET)
    materials = {s: base.eal.load_asset("%s/%s" % (base.MAT_DIR, v[0])) for s, v in base.SURFACES.items()}
    build_meshes({k: v for k, v in MESHES.items() if not os.environ.get("HOE_GRAPH_ONLY")}, materials)
    graph = build_graph(base.eal.load_asset(MAP_ASSET))
    if os.environ.get("HOE_GRAPH_ONLY"):
        return
    open_map()
    remove_old_forest()
    place_volume(graph)
    save()


if __name__ == "__main__":
    build()
