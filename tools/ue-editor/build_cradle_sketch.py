#!/usr/bin/env python3
"""Legacy East helpers. The old production writer has been retired."""
import hashlib
import json
import math
import re
import os
import sys
from pathlib import Path

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_east as be  # noqa: E402
import build_west_nature as nature  # noqa: E402
import cradle_sketch as cs  # noqa: E402
import cradle_landscape as pipeline  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import east_terrain as et  # noqa: E402
import west_terrain as wt  # noqa: E402

w = nature.w
TAG = "HoeCradle"
SHAPES = "/Engine/BasicShapes/"
MAST_CM = 4500.0
RANK_CM = {"H": 6000.0, "C": 6000.0, "A": 4000.0, "B": 2400.0}
MAP = "/Game/HOE/Maps/Province_West"
ROOT_LABEL = "Landscape_Cradle_Unified"
LAYER_ASSET = MAP + "/Cradle/LI_Track"
MATERIAL_NAME = "M_Cradle_Landscape_Unified"
COLOR_NAME = "T_Cradle_Biomes_Unified"
MATERIAL_DIR = "/Game/HOE/Art/Environment/West/Materials/"
MARKER = re.compile(r"Cradle_(?:Station(?:Name)?|Mast(?:Cone)?|Bridge|Pier|Portal)_\d+(?:_\d+)?\Z")
WALLS = {"East_Edge_0", "East_Edge_1", "East_Edge_2", "East_Edge_3", "Cradle_Edge_1"}
AUDIT_FIELDS = ("components", "missing_components", "duplicate_components", "edge_pairs", "mismatched_edge_samples",
                "low_limit_samples", "high_limit_samples", "min_height_cm", "max_height_cm")


def log(msg):
    unreal.log("[CRADLE] %s" % msg)


def own(a, folder):
    a.set_editor_property("tags", [TAG])
    a.set_folder_path("Cradle/" + folder)
    return a


def grid(s, production=False):
    g = unreal.HoeLandscapeGrid()
    steps = 2 if production else 1
    for k, v in (("coarse_x", s.gw), ("coarse_y", s.gh), ("upsample", cs.UPSAMPLE * steps), ("quad_cm", cs.QUAD / steps), ("origin", unreal.Vector2D(s.x0, s.y0)), ("proxy_components", 4)):
        g.set_editor_property(k, v)
    g.set_editor_property("fit_height_range", True)
    return g


def color_texture(s, h, name, size=(1024, 1024), east=None):
    """Цвет почвы по биомам провинций (cradle_sketch.Sketch.colors) в текстуру sRGB на весь ландшафт наброска."""
    cells, (sx, sy) = s.colors(h), size
    if east:
        b = be.east
        palette = {b.HEATH: (0.102, 0.059, 0.063), b.MARSH: (0.091, 0.080, 0.044),
                   b.MEADOW: (0.077, 0.088, 0.037), b.BARE: (0.12, 0.11, 0.09)}
        for k, (x, y) in enumerate(s.points()):
            weight = s.detail_weights[k]
            if weight > 0:
                e = palette[east.p.biome(*east.p.to_map(x, y))]
                cells[k] = tuple(a + weight * (b - a) for a, b in zip(cells[k], e))
    body = bytearray()
    for j in range(sy):
        for i in range(sx):
            x, y = s.x0 + (i + 0.5) * s.size[0] / sx, s.y0 + (j + 0.5) * s.size[1] / sy
            r, g, b = cells[s.cell(x, y)]
            body += bytes(round(255 * min(1.0, v) ** (1 / 2.2)) for v in (b, g, r))
    tex = w.import_mask(name, sx, sy, body)
    for k, v in (("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT), ("srgb", True)):
        tex.set_editor_property(k, v)
    base.eal.save_loaded_asset(tex, False)
    return tex


def ground_material(s, tex, name="M_Cradle_Landscape"):
    """Материал запада (мох, камень по уклону, тропы) с почвой из текстуры биомов; у моря ил."""
    U, e, op = unreal, base._expr, base._op

    def tint(g, c, litter, wp, xy, col):
        origin = e(g, U.MaterialExpressionConstant2Vector, -2000, -900, r=s.x0, g=s.y0)
        size = e(g, U.MaterialExpressionConstant2Vector, -2000, -800, r=s.size[0], g=s.size[1])
        sample = e(g, U.MaterialExpressionTextureSample, -1500, -900, texture=tex, sampler_type=base._sampler(tex))
        base._link(op(g, U.MaterialExpressionDivide, -1650, -900, op(g, U.MaterialExpressionSubtract, -1800, -900, xy, origin), size), sample, "UVs")
        vary = op(g, U.MaterialExpressionAdd, -1300, -760, op(g, U.MaterialExpressionMultiply, -1400, -760, litter, None, const_b=0.5), None, const_b=0.75)
        hue = op(g, U.MaterialExpressionMultiply, -1150, -850, (sample, "RGB"), vary)
        z = e(g, U.MaterialExpressionComponentMask, -1800, -700, r=False, g=False, b=True, a=False)
        base._link(wp, z, "")
        low = base._saturate(g, -900, -700, op(g, U.MaterialExpressionMultiply, -1000, -700, op(g, U.MaterialExpressionSubtract, -1100, -700, None, z, const_a=wt.SEA + 110.0),
                                                None, const_b=1 / 120.0))
        return op(g, U.MaterialExpressionLinearInterpolate, -350, -900, hue, col("MudColor", (0.040, 0.034, 0.026), -700), low)
    old, base.MAT_DIR = base.MAT_DIR, be.wm.ROOT + "/Materials"
    try:
        return be.prov.build_landscape_material(name, tint)
    finally:
        base.MAT_DIR = old


def xyz(vec):
    return [vec.x, vec.y, vec.z]


def unique(actors, label, cls):
    found = [a for a in actors if a.get_actor_label() == label and isinstance(a, cls)]
    if len(found) != 1:
        raise RuntimeError(f"Expected one {label}, found {len(found)}")
    return found[0]


def open_production(include_markers=False):
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    worlds = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = worlds.get_editor_world()
    if not world or world.get_path_name().split(".")[0] != MAP:
        if not levels.load_level(MAP):
            raise RuntimeError("Cannot open " + MAP)
        world = worlds.get_editor_world()
    if not world or world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Wrong world after opening the production level")
    base.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    wp = unreal.WorldPartitionBlueprintLibrary
    result = wp.get_actor_descs()
    descs = result[1] if isinstance(result, tuple) else result
    by_path = {}
    load = []
    for d in descs:
        cls = d.get_editor_property("native_class")
        label = str(d.get_editor_property("label"))
        path = str(d.get_editor_property("actor_path"))
        by_path[path] = str(d.get_editor_property("actor_package"))
        if cls.get_name() in ("Landscape", "LandscapeStreamingProxy", "HoeDistrictMap") or label in WALLS or label == "Sea" or (include_markers and MARKER.fullmatch(label)):
            load.append(d.get_editor_property("guid"))
    if not load:
        raise RuntimeError("No World Partition descriptors in production")
    wp.load_actors(load)
    return world, levels, list(base.actors.get_all_level_actors()), by_path


def verified_backup(snapshot, targets, packages):
    """Bind the opt-in to the actual current level and every package we supersede."""
    workspace = Path(HERE).resolve().parents[1]
    content = workspace / "HOE/Content"
    saved = workspace / "HOE/Saved"
    snapshot = Path(snapshot).resolve(strict=True)
    if not snapshot.is_relative_to(saved) or snapshot == saved:
        raise RuntimeError("Backup must be an explicit directory under HOE/Saved")
    with (snapshot / "manifest.json").open(encoding="utf-8") as f:
        index = {name: (size, digest) for name, size, digest in json.load(f)["files"]}
    names = {"HOE/Content/HOE/Maps/Province_West.umap"}
    for a in targets:
        package = packages.get(a.get_path_name(), "")
        if not package.startswith("/Game/__ExternalActors__/HOE/Maps/Province_West/"):
            raise RuntimeError(f"Target is not a saved external actor of this map: {a.get_path_name()} ({package})")
        names.add((content / (package[len("/Game/"):] + ".uasset")).relative_to(workspace).as_posix())
    for key in sorted(names):
        expected = index.get(key)
        if not expected:
            raise RuntimeError("Package missing from rollback manifest: " + key)
        for p in (workspace / key, snapshot / key):
            with p.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            if (p.stat().st_size, digest) != expected:
                raise RuntimeError("Package differs from recorded rollback baseline: " + str(p))
    log(f"verified {len(names)} touched packages against {snapshot}")
    return snapshot


def inspect_landscape(land, nx, ny, *, allow_limits=False):
    struct = unreal.HoeWorldBuilderLibrary.audit_landscape(land, nx, ny)
    a = {k: struct.get_editor_property(k) for k in AUDIT_FIELDS}
    bad = ["missing_components", "duplicate_components", "mismatched_edge_samples"]
    if not allow_limits:
        bad += ["low_limit_samples", "high_limit_samples"]
    if a["components"] != nx * ny or a["edge_pairs"] != (nx - 1) * ny + (ny - 1) * nx or any(a[k] for k in bad):
        raise RuntimeError(f"Invalid saved grid {land.get_actor_label()}: {a}")
    return a


def migration_targets(s, actors):
    lib = unreal.HoeWorldBuilderLibrary
    roots = [a for a in actors if isinstance(a, unreal.Landscape)]
    if any(a.get_actor_label() == ROOT_LABEL for a in roots):
        raise RuntimeError("The production Landscape is already integrated; do not migrate it again")
    west = unique(roots, "Landscape", unreal.Landscape)
    isles = unique(roots, "Landscape_Isles", unreal.Landscape)
    old_cradle = unique(roots, "Landscape_Cradle", unreal.Landscape)
    old_east = unique(roots, "Landscape_East", unreal.Landscape)
    if len(roots) != 4 or math.dist(xyz(old_cradle.get_actor_location())[:2], (s.x0, s.y0)) > 1.0:
        raise RuntimeError("Unexpected root landscape layout; inspect the map rather than cleaning it")
    old = list(lib.landscape_family(old_cradle)) + list(lib.landscape_family(old_east))
    protected = {a.get_path_name() for land in (west, isles) for a in lib.landscape_family(land)}
    owned = {a.get_path_name() for a in old}
    orphans = []
    for a in actors:
        if not isinstance(a, unreal.LandscapeStreamingProxy) or a.get_path_name() in protected | owned:
            continue
        pos = a.get_actor_location()
        scale = a.get_actor_scale3d()
        mat = a.get_editor_property("landscape_material")
        ix, iy = (pos.x - s.x0) / cs.COMPONENT, (pos.y - s.y0) / cs.COMPONENT
        if (not a.get_editor_property("landscape_actor_ref") and mat and mat.get_name() == "M_Cradle_Landscape"
                and scale.x == scale.y == cs.QUAD and 0 <= ix < s.nx and 0 <= iy < s.ny
                and abs(ix - round(ix)) < 1e-6 and abs(iy - round(iy)) < 1e-6):
            orphans.append(a)
        else:
            raise RuntimeError("Unclassified Landscape proxy: " + a.get_path_name())
    walls = [a for a in actors if a.get_actor_label() in WALLS and isinstance(a, unreal.BlockingVolume)]
    markers = [a for a in actors if MARKER.fullmatch(a.get_actor_label()) and TAG in [str(tag) for tag in a.tags]
               and isinstance(a, (unreal.StaticMeshActor, unreal.TextRenderActor))]
    log(f"replacement scope: {len(old)} Landscape actors + {len(orphans)} verified orphan proxies; "
        f"{len(walls)} intermediate walls; {len(markers)} generated survey props; {len(protected)} west/island actors protected")
    return old_cradle, old_east, old + orphans, walls, markers


def marker(mesh, label, folder, at, scale):
    a = own(base.place_mesh(base.eal.load_asset(SHAPES + mesh), label, folder, at), folder)
    a.set_actor_scale3d(unreal.Vector(*scale))
    return a


def text(label, words, at, size, yaw=0.0):
    a = own(w.actor(unreal.TextRenderActor, label, "", at, yaw), "Labels")
    c = a.text_render
    nature.put(c, text=words, world_size=size, horizontal_alignment=unreal.HorizTextAligment.EHTA_CENTER, text_render_color=unreal.Color(r=250, g=236, b=200, a=255))
    return a


def build_marks(s, ground):
    """Станции: столб по рангу и имя над ним. Мачты дирижаблей — у станций A и узлов, 45 м, в 300 м от вокзала."""
    masts = 0
    for k, st in enumerate(s.stations):
        x, y = st["at"]
        z = ground(x, y)
        tall = RANK_CM[st["rank"]]
        marker("Cylinder", "Cradle_Station_%02d" % k, "Stations", (x, y, z), (12, 12, tall / 100))
        for yaw in (0.0, 180.0):
            text("Cradle_StationName_%02d_%d" % (k, yaw), st["name"], (x, y, z + tall + 600), 1400.0, yaw)
        if st["rank"] in "HAC":
            mx, my = x + 30000, y - 12000
            mz = ground(mx, my)
            marker("Cylinder", "Cradle_Mast_%02d" % k, "Masts", (mx, my, mz), (2.5, 2.5, MAST_CM / 100))
            marker("Cone", "Cradle_MastCone_%02d" % k, "Masts", (mx, my, mz + MAST_CM), (5, 5, 6))
            masts += 1
    log("станций %d, мачт %d" % (len(s.stations), masts))


def build_bridges(s):
    """Мосты наброска: настил на всю длину пролёта и опоры через 200 м до земли."""
    n = 0
    for k, (a, b, za, zb) in enumerate(s.bridges()):
        run = math.dist(a, b)
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        pitch = math.degrees(math.atan2(zb - za, run))
        deck = marker("Cube", "Cradle_Bridge_%03d" % k, "Bridges", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 - 100), (run / 100 + 0.5, 9, 2))
        deck.set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False)
        for j in range(int(run // 20000) + 1):
            t = (j + 0.5) / (int(run // 20000) + 1)
            x, y, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, za + (zb - za) * t
            g = s.natural_at(x, y)
            if z - g > 400:
                marker("Cylinder", "Cradle_Pier_%03d_%d" % (k, j), "Bridges", (x, y, g - 200), (5, 5, (z - g) / 100))
        n += 1
    for k, (a, b, za, zb) in enumerate(s.tunnels()):      # порталы тоннелей: арка-короб у каждого входа
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for j, (q, z) in enumerate(((a, za), (b, zb))):
            p = marker("Cube", "Cradle_Portal_%03d_%d" % (k, j), "Tunnels", (q[0], q[1], z - 100), (4, 14, 12))
            p.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), False)
    log("пролётов моста %d, тоннелей %d" % (n, len(s.tunnels())))


def build_districts(s):
    """Районы — провинции: имя всплывает при входе. Лист карты MapCradle, края — ландшафт наброска."""
    a = own(w.always_loaded(w.actor(unreal.HoeDistrictMap, "Districts_Cradle", "", (s.x0 + s.size[0] / 2, s.y0 + s.size[1] / 2, 0))), "Places")
    rows, marks = [], []
    for code in cs.CODES:
        pts = [q for k, q in enumerate(s.points()) if s.code[k] == code and k % 97 == 0 and s.coast[k] > 3]
        d = unreal.HoeDistrict()
        name = cs.RELIEF[code][0]
        biome, climate, _ = cs.BIOMES[code]
        nature.put(d, id=code.lower(), title=name, province="Колыбель", subtitle=biome, points=[unreal.Vector2D(*q) for q in pts], own_climate=True,
                   climate=getattr(unreal.HoeBiomeId, climate))
        rows.append(d)
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        marks.append(w.map_mark(name, "LANDMARK", (sum(xs) / len(xs), sum(ys) / len(ys))))
    towns = [w.map_mark(st["name"], "TOWN" if st["rank"] in "HAC" else "VILLAGE", st["at"]) for st in s.stations]
    nature.put(a, province_title="Колыбель", districts=rows, map_art="MapCradle", map_title="Колыбель: набросок", map_origin=unreal.Vector2D(s.x0, s.y0),
               map_size=unreal.Vector2D(*s.size), marks=towns, provinces=marks)
    log("районов %d, меток %d" % (len(rows), len(towns)))


def install_province_grids(cradle_map, east_map, x0, y0, nx, ny, labels):
    """Bind both existing chart sheets to the same XY membership grid as the terrain."""
    index = {str(d.get_editor_property("id")).upper(): i + 1
             for i, d in enumerate(cradle_map.get_editor_property("districts"))}
    expected = set(pipeline.CODES) - {"E09"}
    if set(index) != expected or set(labels) - {None} != set(pipeline.CODES) or len(labels) != nx * ny:
        raise RuntimeError("Unexpected province entries; cannot bind the chart grids")
    origin = unreal.Vector2D(x0, y0)
    for sheet, values in ((cradle_map, [index.get(code, 0) for code in labels]),
                          (east_map, [255 if code == "E09" else 0 for code in labels])):
        if not sheet.set_province_grid(origin, cs.STEP, nx, ny, values):
            raise RuntimeError("Could not assign province membership to " + sheet.get_actor_label())


def carve(points):
    c = unreal.HoeCarveLine()
    nature.put(c, points=[unreal.Vector(*q) for q in points], half_width_cm=1600.0, slope_cm=4000.0)
    return c


def build():
    raise RuntimeError("Legacy East generation retired. Do not reapply build_cradle_sketch to Province_West.")


if __name__ == "__main__":
    build()
