#!/usr/bin/env python3
"""Build a requested province window from the independently checked eastern plans.

The request JSON explicitly selects provinces and whether writes are allowed. Existing
rail, station, E09 and western actors are never cleaned or replaced by this script.
"""
import json
import math
import os
import statistics
import sys
from collections import Counter
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_cradle_sketch as cradle  # noqa: E402
import build_west_nature as nature  # noqa: E402
import build_west_settlements as town  # noqa: E402
import cradle_sketch as cs  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import build_east_terminal_details as terminal_details  # noqa: E402
import importlib  # noqa: E402
terminal_details = importlib.reload(terminal_details)  # keep iterative editor runs in sync with disk
import pomor_meshes as pm  # noqa: E402
import mountain_approach  # noqa: E402
import settlements as st  # noqa: E402
import west_meshes as wm  # noqa: E402

MAP = "/Game/HOE/Maps/Province_West"
TAG = "HoeEastFill"
FOLDER = "East/Fill/Settlements"
town.TAG = TAG
town.PATHS.update({k[8:]: wm.MESH_DIR + "/" + k for k in pm.POMOR})
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
base.actors = actors
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)


def log(msg):
    u.log("[EAST-SETTLE] " + str(msg))


def own(a, folder):
    if a is None:
        raise RuntimeError("Cannot own an empty settlement actor")
    a.set_editor_property("tags", [TAG])
    a.set_folder_path(FOLDER + "/" + folder)
    return a


def restore(row):
    p = st.Plan(row["code"], row["title"], row["kind"], row["rank"], 0)
    p.origin, p.angle, p.flip = tuple(row["origin"]), row["angle"], row["flip"]
    p.items = [tuple(i) for i in row["items"]]
    p.lamps = [tuple(i) for i in row["lamps"]]
    p.streets = [([tuple(q) for q in line], half) for line, half in row["streets"]]
    p.pads = [([tuple(q) for q in line], half, slope) for line, half, slope in row["pads"]]
    p.clear = [([tuple(q) for q in line], half) for line, half in row["clear"]]
    p.engineering = row.get("engineering", {})
    p.gates = [tuple(i) for i in row["gates"]]
    p.links = row["links"]
    c, s = math.cos(p.angle), math.sin(p.angle)
    p.wind_local = (st.WIND[0] * c + st.WIND[1] * s, p.flip * (-st.WIND[0] * s + st.WIND[1] * c))
    return p


class Heights:
    def __init__(self, land):
        self.land, self.cache = land, {}

    def sample(self, points):
        todo = []
        seen = set()
        for x, y in points:
            key = (float(x), float(y))
            if key not in self.cache and key not in seen:
                seen.add(key)
                todo.append(key)
        for start in range(0, len(todo), 512):
            chunk = todo[start:start + 512]
            zs = u.HoeWorldBuilderLibrary.sample_saved_landscape(self.land, [u.Vector2D(x, y) for x, y in chunk])
            if len(zs) != len(chunk) or any(not math.isfinite(z) for z in zs):
                raise RuntimeError("Landscape sampling failed")
            self.cache.update(zip(chunk, (float(z) for z in zs)))
        return [self.cache[(float(x), float(y))] for x, y in points]

    def get(self, x, y):
        key = (float(x), float(y))
        if key not in self.cache:
            self.sample([key])
        return self.cache[key]


def required_points(p):
    points = [(p.origin[0], p.origin[1])]
    for kind, u0, v, yaw in p.items:
        x, y = p.to_ue(u0, v)
        points.append((x, y))
        if kind in st.BUILT:
            angle = math.radians(p.yaw(yaw))
            c, s = math.cos(angle), math.sin(angle)
            hx, hy = st.SIZE[kind]
            points += [(x + 100 * (i * hx * c - j * hy * s), y + 100 * (i * hx * s + j * hy * c)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    points += [p.to_ue(u0, v) for u0, v, _ in p.lamps]
    for pts, half, _ in p.pads:
        points += [p.to_ue(*q) for q in pts]
    return points


def set_levels(p, heights, dock_z):
    p.levels = []
    for index, (pts, half, slope) in enumerate(p.pads):
        if p.engineering.get("level_all_pads_to_dock"):
            p.levels.append(dock_z)
            continue
        if len(pts) == 1:
            line = [pts[0]]
        else:
            line = [(pts[0][0] + (pts[-1][0] - pts[0][0]) * k / 4,
                     pts[0][1] + (pts[-1][1] - pts[0][1]) * k / 4) for k in range(5)]
        zs = heights.sample([p.to_ue(*q) for q in line])
        p.levels.append(dock_z if index == 0 else statistics.median(zs))
    p.water = -4500.0
    p.deck_line = []


def shape(world, p, heights):
    carves = []
    ordered = list(zip(p.pads, p.levels))
    if p.engineering:
        # The retained railway terrace wins over overlapping lower residential pads.
        ordered = ordered[1:] + ordered[:1]
    for (pts, half, slope), z in ordered:
        line = [p.to_ue(*q) for q in pts]
        if len(line) == 1:
            line.append((line[0][0] + 10, line[0][1]))
        c = u.HoeCarveLine()
        nature.put(c, points=[u.Vector(x, y, z) for x, y in line], half_width_cm=half * 100, slope_cm=slope * 100)
        carves.append(c)
    if p.engineering:
        # One continuous walkable ramp joins the railway terrace to the inhabited ground.
        # The mesh flights below follow these exact endpoints; no stair begins over a slope.
        su = p.engineering["stair_u"]
        stair_v = p.engineering.get("stair_v", [])
        if p.engineering.get("approach", {}).get("mode") == "serpentine":
            p.approach = mountain_approach.design(p, p.levels[0], heights.get)
            p.stair_low_z = p.approach["bottom"][2]
            for a, b in zip(p.approach["points"], p.approach["points"][1:]):
                ramp = u.HoeCarveLine()
                nature.put(ramp, points=[u.Vector(*p.to_ue(q[0], q[1]), q[2]) for q in (a, b)],
                           half_width_cm=500.0, slope_cm=500.0)
                carves.append(ramp)
        elif stair_v and p.engineering.get("approach", {}).get("mode") != "spline_stair_cobble_tunnel":
            sv0, sv1 = stair_v
            low_xy = p.to_ue(su, sv1)
            p.stair_low_z = heights.get(*low_xy)
            stair_line = [p.to_ue(su, sv0), low_xy]
            ramp = u.HoeCarveLine()
            nature.put(ramp, points=[u.Vector(x, y, z) for (x, y), z in zip(stair_line, [p.levels[0], p.stair_low_z])],
                       half_width_cm=300.0, slope_cm=150.0)
            carves.append(ramp)
        # The platform and the rails share one datum. Cut or raise only the local
        # station throat: otherwise the original hillside can bury the entire halt.
        ulo, uhi = p.engineering.get("track_u", p.engineering["station_u"])
        track_line = [p.to_ue(ulo - 4.0, -5.45), p.to_ue(uhi + 4.0, -5.45)]
        track_bed = u.HoeCarveLine()
        nature.put(track_bed, points=[u.Vector(x, y, p.levels[0]) for x, y in track_line],
                   half_width_cm=750.0, slope_cm=4000.0)
        carves.append(track_bed)
        if p.engineering.get("level_streets_to_dock"):
            for pts, half in p.streets:
                if len(pts) < 2:
                    continue
                road = u.HoeCarveLine()
                nature.put(road, points=[u.Vector(*p.to_ue(*q), p.levels[0]) for q in pts],
                           half_width_cm=half * 100.0, slope_cm=1800.0)
                carves.append(road)
    strokes = [nature.stroke([p.to_ue(*q) for q in pts], half * 100, 0.95) for pts, half in p.streets]
    strokes += [nature.stroke(line, 320, 0.95) for line in p.links]
    sketch = cs.Sketch()
    grid = cradle.grid(sketch, production=True)
    if not u.HoeWorldBuilderLibrary.shape_landscape(world, cradle.LAYER_ASSET, grid, carves, strokes):
        raise RuntimeError("Landscape shaping failed for " + p.code)


def build_switchback(p, meshes, dock_z):
    """One continuous supported stair, including every turn and longitudinal return."""
    import mountain_walkway_meshes as walkway
    assets = {name: u.EditorAssetLibrary.load_asset(wm.MESH_DIR + "/" + name) for name in walkway.TABLE}
    if any(asset is None for asset in assets.values()):
        assets = walkway.build()
    route = getattr(p, "approach", None)
    if route is None or route.get("mode") != "continuous_supported_stair":
        raise RuntimeError("A measured continuous mountain profile is required for " + p.code)
    ground = getattr(p, "path_ground", None)
    if ground is None:
        heights = Heights(find_land())
        ground = heights.get

    def batch(name, mesh, transforms):
        if not transforms:
            return 0
        first = transforms[0].translation
        a = own(base.place_instances(mesh, p.code + "_MountainPath_" + name, "",
                                    [(first.x, first.y, 0.0, 1.0)]), p.code)
        component = a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)[0]
        component.clear_instances()
        for transform in transforms:
            component.add_instance(transform, True)
        return len(transforms)

    decks = {"Stairs": [], "Landings": []}
    rails, supports, footings = [], [], []
    for segment in route["segments"]:
        scale = u.Vector(segment["run_cm"] / 100.0, 1.0, max(0.001, segment["rise_cm"] / 100.0))
        x, y = p.to_ue(segment["u"], segment["v"])
        kind = "Landings" if segment["rise_cm"] < 1.0 else "Stairs"
        decks[kind].append(u.Transform(u.Vector(x, y, segment["z"]), u.Rotator(roll=0.0, pitch=0.0, yaw=segment["yaw"]), scale))
        a, b = segment["a"], segment["b"]
        ax, ay = p.to_ue(a[0], a[1])
        bx, by = p.to_ue(b[0], b[1])
        yaw = math.degrees(math.atan2(by - ay, bx - ax))
        pitch = -math.degrees(math.atan2(b[2] - a[2], segment["run_cm"]))
        length = math.sqrt(segment["run_cm"] ** 2 + (b[2] - a[2]) ** 2) / 100.0
        rails.append(u.Transform(u.Vector(ax, ay, a[2]), u.Rotator(roll=0.0, pitch=pitch, yaw=yaw),
                                 u.Vector(length, 1.0, 1.0)))
        if segment["index"] % 2:
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        length_m = math.hypot(dx, dy)
        nx, ny = -dy / length_m, dx / length_m
        for side in (-1.0, 1.0):
            su = (a[0] + b[0]) / 2.0 + side * 1.4 * nx
            sv = (a[1] + b[1]) / 2.0 + side * 1.4 * ny
            sx, sy = p.to_ue(su, sv)
            top_z = (a[2] + b[2]) / 2.0 - 22.0
            ground_z = ground(sx, sy)
            if top_z - ground_z < 40.0:
                continue
            height = top_z - ground_z + 20.0
            supports.append(u.Transform(u.Vector(sx, sy, top_z), u.Rotator(roll=0.0, pitch=0.0, yaw=segment["yaw"]),
                                        u.Vector(1.0, 1.0, height / 100.0)))
            footings.append(u.Transform(u.Vector(sx, sy, ground_z + 8.0),
                                        u.Rotator(roll=0.0, pitch=0.0, yaw=segment["yaw"]), u.Vector(1.0, 1.0, 1.0)))
    deck_count = batch("Stairs", assets["SM_West_MountainStair"], decks["Stairs"])
    deck_count += batch("Landings", assets["SM_West_MountainLanding"], decks["Landings"])
    counts = {"deck_segments": deck_count,
              "rail_segments": batch("Rail", assets["SM_West_MountainRail"], rails),
              "supports": batch("Support", assets["SM_West_MountainSupport"], supports),
              "footings": batch("Footing", assets["SM_West_MountainFooting"], footings)}
    return {"mode": route["mode"], "stair_flights": len(route["segments"]), "switchback_legs": route["leg_count"],
            "route_length_m": route["length_m"], "max_route_grade": route["max_grade"],
            "max_flight_rise_cm": route["max_flight_rise_cm"], "runtime_status": "not_playtested", **counts}


def build_engineering(p, meshes, original_ground, ground, dock_z):
    """Local retained deck and six real stair flights; no earthwork beyond the plan pads."""
    if not p.engineering:
        return {"mode": "generic", "retaining_sections": 0, "stair_flights": 0}
    if p.engineering.get("approach", {}).get("mode") == "serpentine":
        return build_switchback(p, meshes, dock_z)
    wall = meshes.get("DryWall") or u.EditorAssetLibrary.load_asset(wm.MESH_DIR + "/SM_West_DryWall")
    stair = u.EditorAssetLibrary.load_asset(wm.MESH_DIR + "/SM_West_TerraceStair")
    if wall is None or stair is None:
        raise RuntimeError("Existing retaining-wall or stair mesh is missing")
    ulo, uhi = p.engineering["station_u"]
    vlo, vhi = p.engineering["station_v"]
    edges = [(ulo + 2 + 4 * k, vhi, 0.0) for k in range(int((uhi - ulo) / 4))]
    for u0 in (ulo, uhi):
        edges += [(u0, vlo + 2 + 4 * k, 90.0) for k in range(int((vhi - vlo) / 4))]
    walls = 0
    su = p.engineering["stair_u"]
    if not p.engineering.get("retaining", True):
        edges = []
    spline = p.engineering.get("approach", {})
    spline_points = spline.get("points", []) if spline.get("mode") == "spline_stair_cobble_tunnel" else []

    def blocks_spline(u0, v):
        for a, b in zip(spline_points, spline_points[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = max(0.0, min(1.0, ((u0 - a[0]) * dx + (v - a[1]) * dy) / max(0.0001, dx * dx + dy * dy)))
            if math.hypot(u0 - a[0] - t * dx, v - a[1] - t * dy) < 4.5:
                return True
        return False

    for n, (u0, v, yaw) in enumerate(edges):
        # Never wall off the track side, a cut slope, or any part of the approach spline.
        if abs(v - vhi) < 0.1 and abs(u0 - su) < 4.5 or blocks_spline(u0, v):
            continue
        x, y = p.to_ue(u0, v)
        old_z = original_ground(x, y)
        if old_z >= dock_z - 150:
            continue
        a = own(base.place_mesh(wall, "%s_Retaining_%03d" % (p.code, n), "", (x, y, old_z), p.yaw(yaw)), p.code)
        a.set_actor_scale3d(u.Vector(1.0, 1.0, (dock_z - old_z) / 135.0))
        walls += 1
    # The spline builder owns the complete pedestrian approach; no legacy straight flights.
    if spline_points:
        return {"mode": spline["mode"], "retaining_sections": walls, "stair_flights": 0,
                "note": "Spline construction and bidirectional playtest are handled by build_mountain_spline"}
    # TerraceStair rises along local +X by 700 cm over a 1200 cm run.
    stair_v = p.engineering.get("stair_v", [])
    sv0, sv1 = stair_v if stair_v else (0.0, 0.0)
    low_end_z = getattr(p, "stair_low_z", dock_z)
    delta = dock_z - low_end_z
    run = (sv1 - sv0) / 6.0 if stair_v else 0.0
    for k in range(6 if stair_v else 0):
        v = sv0 + (k + 0.5) * run
        x, y = p.to_ue(su, v)
        if delta >= 0:
            z = dock_z - delta * (k + 1) / 6.0
            yaw = p.yaw(-90.0)  # upper end points back toward the railway deck
        else:
            z = dock_z - delta * k / 6.0
            yaw = p.yaw(90.0)
        a = own(base.place_mesh(stair, "%s_StationStair_%02d" % (p.code, k), "", (x, y, z), yaw), p.code)
        a.set_actor_scale3d(u.Vector(run * 100.0 / 1200.0, 1.0, abs(delta) / 6.0 / 700.0))
    elevators = 0
    if p.code == "EF_E07A":
        for target in p.engineering.get("elevators", []):
            x, y = p.to_ue(*target)
            near = [a for a in actors.get_all_level_actors()
                    if a.get_actor_label().startswith(p.code + "_Barn_")
                    and math.dist((a.get_actor_location().x, a.get_actor_location().y), (x, y)) < 20]
            if len(near) != 1:
                raise RuntimeError("Expected one grain elevator at " + str(target))
            scale = near[0].get_actor_scale3d()
            near[0].set_actor_scale3d(u.Vector(scale.x, scale.y, scale.z * 2.6))
            elevators += 1
    return {"mode": p.engineering["mode"], "retaining_sections": walls,
            "stair_flights": 6 if stair_v else 0, "elevators": elevators,
            "note": "Editor geometry only; pedestrian playtest still required"}


def find_land():
    land = next((a for a in actors.get_all_level_actors() if a.get_actor_label() == "Landscape_Cradle_Unified"), None)
    if land:
        return land
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    load = [d.get_editor_property("guid") for d in descs if str(d.get_editor_property("label")) == "Landscape_Cradle_Unified"]
    if len(load) != 1:
        raise RuntimeError("Expected exactly one production Cradle Landscape descriptor")
    u.WorldPartitionBlueprintLibrary.load_actors(load)
    return next(a for a in actors.get_all_level_actors() if a.get_actor_label() == "Landscape_Cradle_Unified")


def descriptors():
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    return value[1] if isinstance(value, tuple) else value


def main():
    if world is None or world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open Province_West before eastern settlement work")
    with (SAVED / "HoeEastSettlementPlan.json").open(encoding="utf-8") as f:
        source = json.load(f)
    if source["status"] != "passed" or source["issues"]:
        raise RuntimeError("Settlement plan has not passed its offline gate")
    with (SAVED / "HoeEastSettlementRequest.json").open(encoding="utf-8") as f:
        request = json.load(f)
    provinces = request["provinces"]
    replace_existing = request.get("replace_existing", False) and provinces == ["E07"]
    selected = [p for p in source["plans"] if p["code"].split("_")[1][:3] in provinces
                and (not request.get("plans") or p["code"] in request["plans"])]
    if not selected or {p["code"].split("_")[1][:3] for p in selected} != set(provinces):
        raise RuntimeError("A requested province is missing its A/B plan")
    plans = [restore(row) for row in selected]
    for p in plans:
        bad = p.check()
        if bad:
            raise RuntimeError(p.code + ": " + "; ".join(bad))
    descs = descriptors()
    existing = [str(d.get_editor_property("label")) for d in descs]
    duplicates = [label for label in existing if any(label.startswith(p.code + "_") for p in plans)]
    if duplicates and replace_existing and request.get("allow_build", False):
        if not levels.save_current_level():
            raise RuntimeError("Could not save the E07 recovery point")
        for p in plans:
            load = [d.get_editor_property("guid") for d in descs
                    if str(d.get_editor_property("label")).startswith(p.code + "_")]
            u.WorldPartitionBlueprintLibrary.load_actors(load)
            old = [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith(p.code + "_")]
            if any(not a.actor_has_tag(TAG) for a in old):
                raise RuntimeError("Refusing to replace an unowned E07 actor")
            for a in old:
                if not actors.destroy_actor(a):
                    raise RuntimeError("Could not remove old owned actor " + a.get_actor_label())
        duplicates = []
        log("Removed only the old owned EF_E07 settlement actors")
    if duplicates and replace_existing:
        log("Preflight only: old EF_E07 actors are preserved")
        duplicates = []
    if duplicates:
        raise RuntimeError("Settlement actors already exist; no duplicates created: " + duplicates[0])
    networks = [a for a in actors.get_all_level_actors() if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("The verified 188-record network is not loaded")
    required = {i[0] for p in plans for i in p.items}
    required |= {i[0] + "_In" for p in plans for i in p.items if i[0] in town.HOUSE}
    skipped = set(town.ACTORS) | {"Foe", "Shard"}
    missing_names = sorted(k for k in required if k not in skipped and not k.startswith("Raw") and k not in town.PATHS)
    if missing_names:
        raise RuntimeError("No mesh path for: " + ", ".join(missing_names))
    meshes = {k: u.EditorAssetLibrary.load_asset(town.PATHS[k]) for k in required if k not in skipped and not k.startswith("Raw")}
    missing = sorted(k for k, v in meshes.items() if v is None)
    if missing:
        raise RuntimeError("Missing existing mesh assets: " + ", ".join(missing))
    # The existing furniture pipeline derives chimney anchors while constructing
    # the in-memory shell, even when the corresponding saved mesh is reused.
    for kind in sorted(k for k in required if k in town.HOUSE):
        town.bm.shell(town.HOUSE[kind])
    land = find_land()
    stations = {str(a.get_editor_property("station_title")): a for a in actors.get_all_level_actors() if isinstance(a, u.HoeStationHub)}
    reports = []
    dock_by_code = {}
    for p in plans:
        if p.title not in stations:
            raise RuntimeError("Station hub is missing: " + p.title)
        dock = u.MathLibrary.transform_location(stations[p.title].get_actor_transform(), u.Vector(-2000, 545, 0))
        dock_by_code[p.code] = dock.z
        if math.dist((dock.x, dock.y), p.origin) > 2200:
            raise RuntimeError("Plan origin is not aligned to its station: " + p.title)
        sampler = Heights(land)
        before = sampler.sample(required_points(p))
        set_levels(p, sampler, dock.z)
        drops = [max(before) - min(before), dock.z - before[0]]
        reports.append({"code": p.code, "title": p.title, "items": len(p.items), "pads": len(p.pads),
                        "height_samples": len(before), "min_height": min(before), "max_height": max(before),
                        "dock_z": dock.z, "status": "preflight_only"})
    if not request.get("allow_build", False):
        result = {"status": "preflight_passed_no_changes", "provinces": provinces, "plans": reports,
                  "mesh_count_loaded": len(meshes), "runtime_status": "not_playtested"}
        with (SAVED / "HoeEastSettlementPreflight.json").open("w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        u.log("HOE_EAST_SETTLEMENT_PREFLIGHT " + json.dumps(result, ensure_ascii=False))
        return
    terminal_mesh_rows = terminal_details.build_meshes()
    if not levels.save_current_level():
        raise RuntimeError("Could not save recovery point before settlement build")
    town.mark = own
    built = []
    for p, report in zip(plans, reports):
        log("Shaping " + p.code)
        shape(world, p, sampler)
        # Resample the modified landscape before foundations and prop placement.
        ground = Heights(land)
        ground.sample(required_points(p))
        base.height = ground.get
        town.build_plan(p, meshes, ground.get)
        report["engineering"] = build_engineering(p, meshes, sampler.get, ground.get, dock_by_code[p.code])
        report["canonical_details"] = terminal_details.dress(p, dock_by_code[p.code], ground.get, own)
        labels = [a.get_actor_label() for a in actors.get_all_level_actors() if a.actor_has_tag(TAG) and a.get_actor_label().startswith(p.code + "_")]
        if not labels:
            raise RuntimeError("No actors were created for " + p.code)
        if not levels.save_current_level():
            raise RuntimeError("Could not save " + p.code)
        report.update(status="built_and_saved", spawned_loaded_actors=len(labels),
                      classes=dict(Counter(a.get_class().get_name() for a in actors.get_all_level_actors() if a.actor_has_tag(TAG) and a.get_actor_label().startswith(p.code + "_"))))
        built.append(report)
        log("Saved %s: %d loaded tagged actors" % (p.code, len(labels)))
    result = {"status": "built_and_saved", "world": world.get_path_name(), "provinces": provinces,
              "plans": built, "network_line_count_after": len(networks[0].get_editor_property("lines")),
              "landscape_scope": "local station pads and streets only", "runtime_status": "not_playtested",
              "terminal_meshes": terminal_mesh_rows,
              "unique_terminals_claimed": any(r.get("canonical_details") for r in built), "nature_fill": "not_built"}
    with (SAVED / ("HoeEastSettlementBuild_" + "_".join(provinces) + ".json")).open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    u.log("HOE_EAST_SETTLEMENT_BUILT " + json.dumps({"provinces": provinces, "plans": len(built),
          "actors": sum(p["spawned_loaded_actors"] for p in built), "network_lines": result["network_line_count_after"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
