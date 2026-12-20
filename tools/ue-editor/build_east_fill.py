#!/usr/bin/env python3
"""Add the validated eastern rail fill to the open production world.

Preserves every existing RailNetwork_West line and all E09 actors. Only actors
labelled EastFill_* and tagged HoeEastFill belong to this pass. No broad cleanup,
landscape regeneration, PCG generation or draft population import is performed.
"""
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import rail_station_tunnels as station_safe  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import build_kit_meshes as kit  # noqa: E402
import station_meshes as station_mesh  # noqa: E402
import west_meshes as wm  # noqa: E402

TAG = "HoeEastFill"
MAP = "/Game/HOE/Maps/Province_West"
FOLDER = "East/Fill"
MESH_DIR = kit.KIT + "/Meshes"
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
base.actors = actors


def log(message):
    u.log("[EAST-FILL] " + str(message))


def xyz(v):
    return [v.x, v.y, v.z]


def own(actor, folder, label=None):
    if label:
        actor.set_actor_label(label)
    actor.set_folder_path(FOLDER + "/" + folder)
    actor.set_editor_property("tags", [TAG])
    return actor


def spawn(cls, label, folder, at, yaw=0.0):
    actor = actors.spawn_actor_from_class(cls, u.Vector(*at), u.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    if actor is None:
        raise RuntimeError("Cannot spawn " + label)
    return own(actor, folder, label)


def asset(path):
    result = u.EditorAssetLibrary.load_asset(path)
    if result is None:
        raise RuntimeError("Missing asset: " + path)
    return result


def line_record(line):
    return {"title": str(line.get_editor_property("title")),
            "section": line.get_editor_property("section"),
            "next_section": line.get_editor_property("next_section"),
            "points": [xyz(p) for p in line.get_editor_property("points")]}


def same_line(a, b):
    return (a["title"] == b["title"] and a["section"] == b["section"] and
            a["next_section"] == b["next_section"] and len(a["points"]) == len(b["points"]) and
            all(math.dist(p, q) <= 0.01 for p, q in zip(a["points"], b["points"])))


def rail_tube():
    """A 40 m stone/timber railway bore, open at both ends, without Vein art."""
    m = kit.Mesh(1401)
    half = 2030.0
    ring = []
    for i in range(21):
        angle = -math.pi / 2 + 2 * math.pi * i / 20
        ring.append((510.0 * math.cos(angle), max(-30.0, 270.0 + 510.0 * math.sin(angle))))
    for x0, x1 in ((-half, 0.0), (0.0, half)):
        for (y0, z0), (y1, z1) in zip(ring, ring[1:]):
            if z0 + z1 > -20 or abs(y0 - y1) > 1:
                m.face("WetStone", [(x0, y0, z0), (x0, y1, z1), (x1, y1, z1), (x1, y0, z0)],
                       ((x0 + x1) / 2, y0 * 3, (z0 - 270) * 3 + 270))
    for x in range(-1800, 1801, 600):
        for a, b in zip(ring[3:18], ring[4:19]):
            m.tube("Timber", (x, a[0], a[1]), (x, b[0], b[1]), 24, 24, 6)
        for side in (-1, 1):
            m.tube("BlackMetal", (x, side * 485, -20), (x, side * 485, 330), 16, 16, 6)
    m.box("Stone", (0, 0, -75), (4060, 1040, 90))
    return m


def rail_portal():
    """Stone railway portal; the central 8.5 x 7 m passage stays unobstructed."""
    m = kit.Mesh(1402)
    for side in (-1, 1):
        for row in range(5):
            m.box("Ashlar", (0, side * 520, 45 + row * 125), (430, 180, 118))
        m.tube("Timber", (170, side * 435, -80), (170, side * 435, 650), 34, 30, 8)
    arch = []
    for i in range(13):
        angle = math.pi * i / 12
        arch.append((0.0, 500.0 * math.cos(angle), 285.0 + 500.0 * math.sin(angle)))
    for a, b in zip(arch, arch[1:]):
        m.tube("Ashlar", a, b, 115, 115, 8)
        m.tube("Timber", (180, a[1] * 0.92, 285 + (a[2] - 285) * 0.92),
               (180, b[1] * 0.92, 285 + (b[2] - 285) * 0.92), 27, 27, 6)
    m.box("Timber", (170, 0, 755), (80, 1180, 70))
    m.box("Stone", (0, 0, -65), (430, 1050, 80))
    return m


def ensure_mesh(name, geometry):
    path = MESH_DIR + "/" + name
    if u.EditorAssetLibrary.does_asset_exist(path):
        return asset(path)
    old = base.MESH_DIR
    base.MESH_DIR = MESH_DIR
    try:
        dynamic, slots = base.to_dynamic(geometry)
        materials = {}
        for slot in slots:
            if slot in kit.SURFACES:
                directory, table = kit.KIT + "/Materials", kit.SURFACES
            elif slot in wm.SURFACES:
                directory, table = wm.ROOT + "/Materials", wm.SURFACES
            else:
                directory, table = base.MAT_DIR, base.SURFACES
            materials[slot] = asset(directory + "/" + table[slot][0])
        mesh = base.write_static_mesh(name, dynamic, materials, slots, "complex")
        if mesh is None or not u.EditorAssetLibrary.save_loaded_asset(mesh, False):
            raise RuntimeError("Cannot save mesh " + name)
        return mesh
    finally:
        base.MESH_DIR = old


def add_trestles(plan, mesh):
    """Place identical trestles as spatially chunked HISM instances, not 10k actors."""
    batches = {}
    seen = set()
    count = 0
    for line in plan["lines"]:
        if line["role"] not in ("main", "platform", "turnaround"):
            continue
        bridge = {p["index"] for p in line.get("bridge_points", [])}
        points = line["points"]
        carry = 0.0
        for i, (a, b) in enumerate(zip(points, points[1:])):
            length = math.dist(a, b)
            if length < 0.01:
                continue
            pitch = math.degrees(math.asin(max(-1.0, min(1.0, (b[2] - a[2]) / length))))
            yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            run = carry
            while run < length:
                t = run / length
                q = tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
                run += 1200.0
                cell = (round(q[0] / 400.0), round(q[1] / 400.0))
                if cell in seen or not (i in bridge or i + 1 in bridge):
                    continue
                seen.add(cell)
                bucket = (math.floor(q[0] / 409600.0), math.floor(q[1] / 409600.0))
                batches.setdefault(bucket, []).append((q[0], q[1], yaw, 1.0, pitch, q[2]))
                count += 1
            carry = run - length
    old_height = base.height
    try:
        for number, (bucket, rows) in enumerate(sorted(batches.items())):
            elevations = {(r[0], r[1]): r[5] for r in rows}
            base.height = lambda x, y: elevations[x, y]
            items = [r[:5] for r in rows]
            actor = base.place_instances(mesh, "EastFill_TrestleBatch_%03d" % number, "", items, True, 0)
            own(actor, "Engineering/Bridges")
    finally:
        base.height = old_height
    log("Trestles: %d instances in %d spatial batches" % (count, len(batches)))
    return count, len(batches)


def tunnel_runs(line):
    indices = sorted(p["index"] for p in line.get("tunnel_points", []))
    groups = []
    for index in indices:
        if not groups or index > groups[-1][-1] + 1:
            groups.append([index])
        else:
            groups[-1].append(index)
    return groups


def add_tunnels(plan, tube_mesh, portal_mesh):
    """Generate real open bores, never through any station boarding footprint."""
    lengths = {s["name"]: s["platform_length_m"] for s in plan["stations"]}
    boxes = [station_safe.station_rectangle(xyz(a.get_actor_location()), a.get_actor_rotation().yaw,
                                           lengths.get(str(a.get_editor_property("station_title")), 88.0))
             for a in actors.get_all_level_actors() if isinstance(a, u.HoeStationHub)]
    tubes = 0
    portals = 0
    spans = []
    for line in plan["lines"]:
        if line["role"] not in ("main", "platform", "turnaround"):
            continue
        points = line["points"]
        for run_id, group in enumerate(tunnel_runs(line)):
            first, last = max(0, group[0] - 1), min(len(points) - 1, group[-1] + 1)
            original = points[first:last + 1]
            for sub, run in enumerate(station_safe.outside_runs(original, boxes)):
                a, b = run[0], run[-1]
                yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                for end, point in enumerate((a, b)):
                    label = "EastFill_Portal_%d_%02d_%d_%d" % (line["section"], run_id, sub, end)
                    spawn(u.StaticMeshActor, label, "Engineering/Tunnels", point,
                          yaw).static_mesh_component.set_static_mesh(portal_mesh)
                    portals += 1
                for i, (p, q) in enumerate(zip(run, run[1:])):
                    length = math.dist(p, q)
                    if length < 100.0:
                        continue
                    n = max(1, math.ceil(length / 4000.0))
                    for k in range(n):
                        start = station_safe.interpolate(p, q, k / n)
                        end = station_safe.interpolate(p, q, (k + 1) / n)
                        mid = [(start[j] + end[j]) * 0.5 for j in range(3)]
                        seg = math.dist(start, end)
                        pitch = math.degrees(math.asin(max(-1.0, min(1.0, (end[2] - start[2]) / seg))))
                        direction = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
                        actor = spawn(u.StaticMeshActor, "EastFill_Tunnel_%04d" % tubes,
                                      "Engineering/Tunnels", mid, direction)
                        actor.set_actor_rotation(u.Rotator(roll=0.0, pitch=pitch, yaw=direction), False)
                        actor.set_actor_scale3d(u.Vector(seg / 4060.0, 1.0, 1.0))
                        actor.static_mesh_component.set_static_mesh(tube_mesh)
                        tubes += 1
                spans.append({"section": line["section"], "title": line["title"], "run_id": run_id,
                              "subrun": sub, "start": a, "end": b, "depth_samples": len(group),
                              "station_clearance_applied": True})
    return tubes, portals, spans


def extend_platform(hub, platform_mesh, total_length):
    """Extend the standard 88 m hub towards negative X, preserving its dock."""
    extension = total_length - 8800.0
    if extension <= 0.0:
        return 0
    transform = hub.get_actor_transform()
    yaw = hub.get_actor_rotation().yaw
    scale = extension / 8800.0
    visual_x = -8200.0 - 600.0 * scale
    visual_at = xyz(u.MathLibrary.transform_location(transform, u.Vector(visual_x, 0, 0)))
    visual = spawn(u.StaticMeshActor, hub.get_actor_label() + "_PlatformExtension", "Stations/Extensions", visual_at, yaw)
    visual.set_actor_scale3d(u.Vector(scale, 1.0, 1.0))
    visual.static_mesh_component.set_static_mesh(platform_mesh)
    visual.static_mesh_component.set_collision_profile_name("NoCollision")
    center_x = -8200.0 - extension * 0.5
    for suffix, y, z, width, height in (("Floor", 25.0, 55.0, 490.0, 110.0),
                                        ("Lower", -275.0, 18.5, 110.0, 37.0),
                                        ("Upper", -247.5, 55.0, 55.0, 37.0)):
        at = xyz(u.MathLibrary.transform_location(transform, u.Vector(center_x, y, z)))
        volume = spawn(u.BlockingVolume, hub.get_actor_label() + "_Platform" + suffix, "Stations/Extensions", at, yaw)
        _, extent = volume.get_actor_bounds(False)
        full = [max(0.01, 2.0 * v) for v in xyz(extent)]
        volume.set_actor_scale3d(u.Vector(extension / full[0], width / full[1], height / full[2]))
    return 4


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if world is None or world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open the production Province_West map before the additive fill")
    with (SAVED / "HoeEastFillReady.json").open(encoding="utf-8") as f:
        plan = json.load(f)
    with (SAVED / "HoeEastFillInspection.json").open(encoding="utf-8") as f:
        inspection = json.load(f)
    validation = plan["validation"]
    if (validation["new_station_count"] != 28 or validation["new_line_records"] != 122 or
            validation["directional_reachability_from_200"] != validation["required_sections"] or
            validation["directional_reachability_to_200"] != validation["required_sections"] or
            validation["max_abs_grade"] > 0.025 or validation["max_joint_error_cm"] > 5.0):
        raise RuntimeError("The prepared plan has not passed the import gate")
    current = actors.get_all_level_actors()
    owned = [a for a in current if a.actor_has_tag(TAG) or a.get_actor_label().startswith("EastFill_")]
    if owned:
        raise RuntimeError("East fill actors already exist; inspect instead of duplicating: " + owned[0].get_actor_label())
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1:
        raise RuntimeError("Expected one loaded RailNetwork_West")
    network = networks[0]
    existing = list(network.get_editor_property("lines"))
    before = [line_record(line) for line in existing]
    expected = inspection["rail_networks"][0]["lines"]
    if len(before) != len(expected) or any(not same_line(a, b) for a, b in zip(before, expected)):
        raise RuntimeError("RailNetwork_West changed since inspection; no lines were imported")
    hubs = [a for a in current if isinstance(a, u.HoeStationHub)]
    titles = {str(a.get_editor_property("station_title")) for a in hubs}
    if any(s["name"] in titles for s in plan["stations"]):
        raise RuntimeError("A planned station title already exists")

    appended = []
    for source in plan["lines"]:
        line = u.HoeRailLine()
        line.set_editor_property("title", source["title"])
        line.set_editor_property("section", source["section"])
        line.set_editor_property("next_section", source["next_section"])
        line.set_editor_property("points", [u.Vector(*p) for p in source["points"]])
        appended.append(line)
    network.modify()
    network.set_editor_property("lines", existing + appended)
    log("Appended %d directed lines after %d preserved lines" % (len(appended), len(existing)))

    station_rows = []
    platform_extension_actors = 0
    used_sections = set()
    for index, station in enumerate(plan["stations"]):
        dx, dy, dz = station["dock"]
        hx, hy = station["heading"]
        at = (dx + hx * 2000 + hy * 545, dy + hy * 2000 - hx * 545, dz)
        yaw = math.degrees(math.atan2(hy, hx))
        label = "EastFill_Station_%02d_%s" % (index, station["province"])
        hub = spawn(u.HoeStationHub, label, "Stations/" + station["province"], at, yaw)
        hub.set_editor_property("is_spatially_loaded", False)
        style = plan["station_styles"][station["province"]]
        suffix = station_mesh.name(style)
        platform = "SM_Kit_Platform" + suffix
        canopy = "SM_Kit_Canopy" + suffix
        asset(MESH_DIR + "/" + platform)
        asset(MESH_DIR + "/" + canopy)
        for key, value in (("station_title", station["name"]), ("home_station", False),
                           ("platform_model", platform), ("canopy_mesh", canopy)):
            hub.set_editor_property(key, value)
        for component in hub.get_components_by_class(u.StaticMeshComponent):
                if component.get_name() == "PlatformView":
                    component.set_static_mesh(asset(MESH_DIR + "/" + platform))
                elif component.get_name() == "CanopyView":
                    component.set_static_mesh(asset(MESH_DIR + "/" + canopy))
        platform_extension_actors += extend_platform(hub, asset(MESH_DIR + "/" + platform),
                                                     station["platform_length_m"] * 100.0)
        actual_dock = xyz(u.MathLibrary.transform_location(hub.get_actor_transform(), u.Vector(-2000, 545, 0)))
        if math.dist(actual_dock, station["dock"]) > 0.1:
            raise RuntimeError("Station dock mismatch: " + station["name"])
        if station["section"] not in used_sections:
            sx = at[0] + 500 * hx - 160 * (-hy)
            sy = at[1] + 500 * hy + 160 * hx
            switch = spawn(u.HoeRailSwitch, "EastFill_Switch_%02d_%s" % (index, station["province"]),
                           "Switches/" + station["province"], (sx, sy, at[2] + 164), yaw - 90)
            switch.set_editor_property("section", station["section"])
            switch.set_editor_property("is_spatially_loaded", False)
            used_sections.add(station["section"])
        station_rows.append({"label": label, "title": station["name"], "province": station["province"],
                             "rank": station["rank"], "dock": actual_dock, "hub": list(at),
                             "platform_length_m": station["platform_length_m"], "section": station["section"]})
    log("Created %d station hubs and %d switches" % (len(station_rows), len(used_sections)))

    trestle = asset(MESH_DIR + "/SM_Kit_Trestle")
    bridges, trestle_batches = add_trestles(plan, trestle)
    tube_mesh = ensure_mesh("SM_Kit_RailTunnel", rail_tube())
    portal_mesh = ensure_mesh("SM_Kit_RailTunnelPortal", rail_portal())
    tubes, portals, tunnel_spans = add_tunnels(plan, tube_mesh, portal_mesh)
    log("Engineering: %d trestles, %d tunnel tubes, %d portals" % (bridges, tubes, portals))

    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.save_current_level():
        raise RuntimeError("The production level could not be saved")
    report = {"status": "rail_and_stations_saved_settlements_not_built",
              "world": world.get_path_name(), "preserved_line_count": len(existing),
              "added_line_records": len(appended), "total_line_records": len(existing) + len(appended),
              "new_stations": station_rows, "new_switches": len(used_sections),
              "platform_extension_actors": platform_extension_actors,
              "trestle_instances": bridges, "trestle_batch_actors": trestle_batches,
              "tunnel_tube_actors": tubes, "tunnel_portal_actors": portals,
              "tunnel_spans": tunnel_spans, "role_counts": dict(Counter(l["role"] for l in plan["lines"])),
              "validation": validation, "settlements_built": 0,
              "runtime_status": "not_playtested", "landscape_regenerated": False,
              "e09_existing_lines_preserved": True}
    with (SAVED / "HoeEastFillBuild.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
    u.log("HOE_EAST_FILL_BUILT " + json.dumps({k: report[k] for k in
          ("added_line_records", "total_line_records", "new_switches", "trestle_instances", "trestle_batch_actors", "tunnel_tube_actors", "tunnel_portal_actors")}))


if __name__ == "__main__":
    main()
