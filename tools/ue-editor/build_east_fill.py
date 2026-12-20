#!/usr/bin/env python3
"""Legacy East helpers. The old production writer has been retired."""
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
    raise RuntimeError("Legacy East generation retired. Do not reapply build_east_fill to Province_West.")


if __name__ == "__main__":
    main()
