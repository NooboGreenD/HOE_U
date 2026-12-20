"""Legacy East helpers. The old production writer has been retired."""
import json
import math
import re
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_fill as fill
import build_east_settlements as east
import dress_borpassazh_level as base
import build_cradle_sketch as cradle
import cradle_sketch as cs
import rail_station_tunnels as safe
import viaduct_meshes as viaduct

REQUEST = SAVED / "HoeAlignedEngineeringRequest.json"
OUTPUT = SAVED / "HoeAlignedEngineering.json"
PLAN_OUT = SAVED / "HoeEastEngineeredPlan.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def midpoint(a, b):
    return [(a[i] + b[i]) * 0.5 for i in range(3)]


def stroke(points, half=2400.0):
    result = u.HoeTrackStroke()
    result.set_editor_property("points", [u.Vector2D(p[0], p[1]) for p in points])
    result.set_editor_property("half_width_cm", half)
    result.set_editor_property("strength", 1.0)
    return result


def same_points(a, b):
    return len(a) == len(b) and all(math.dist(p, q) < 0.01 for p, q in zip(a, b))


def add_batch(label, folder, mesh, transforms):
    if not transforms:
        return None
    actor = fill.spawn(u.Actor, label, folder, (0, 0, 0))
    sds = u.get_engine_subsystem(u.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(actor)[0]
    sds.add_new_subobject(u.AddNewSubobjectParams(
        parent_handle=root, new_class=u.HierarchicalInstancedStaticMeshComponent, blueprint_context=None))
    components = list(actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent))
    if len(components) != 1:
        raise RuntimeError("Could not create aligned HISM " + label)
    component = components[0]
    component.set_editor_property("mobility", u.ComponentMobility.STATIC)
    component.set_static_mesh(mesh)
    component.set_collision_profile_name("BlockAll")
    component.set_editor_property("can_ever_affect_navigation", False)
    component.set_editor_property("cast_shadow", True)
    for flag in ("affect_dynamic_indirect_lighting", "affect_distance_field_lighting", "visible_in_ray_tracing"):
        component.set_editor_property(flag, False)
    component.add_instances(transforms, False, True)
    if component.get_instance_count() != len(transforms):
        raise RuntimeError("Aligned HISM count mismatch " + label)
    return actor


def original_tunnel_owners(plan):
    """Reproduce original global tube numbering without creating any actors."""
    owners = {}
    tube_index = 0
    for line in plan["lines"]:
        if line["role"] not in ("main", "platform", "turnaround"):
            continue
        points = line["points"]
        for run_id, group in enumerate(fill.tunnel_runs(line)):
            first, last = max(0, group[0] - 1), min(len(points) - 1, group[-1] + 1)
            for i in range(first, last):
                length = math.dist(points[i], points[i + 1])
                if length < 100.0:
                    continue
                count = max(1, math.ceil(length / 4000.0))
                for k in range(count):
                    owners["EastFill_Tunnel_%04d" % (tube_index + k)] = line["section"]
                tube_index += count
            for end in (0, 1):
                owners["EastFill_Portal_%d_%02d_%d" % (line["section"], run_id, end)] = line["section"]
    return owners


def owner_from_label(label, original):
    if label in original:
        return original[label]
    match = re.match(r"EastFill_Tunnel_StationSafe_(\d+)_", label)
    if match:
        return int(match.group(1))
    match = re.match(r"EastFill_Portal_(\d+)_\d+_\d+_[01]$", label)
    if match:
        return int(match.group(1))
    return None


def tunnel_geometry(plan, boxes):
    tubes, portals, retained_runs = [], [], []
    for line in plan["lines"]:
        if line["role"] not in ("main", "platform", "turnaround"):
            continue
        points = line["points"]
        for run_id, group in enumerate(fill.tunnel_runs(line)):
            first, last = max(0, group[0] - 1), min(len(points) - 1, group[-1] + 1)
            original = points[first:last + 1]
            for sub, run in enumerate(safe.outside_runs(original, boxes)):
                a, b = run[0], run[-1]
                yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                rotation = u.Rotator(roll=0.0, pitch=0.0, yaw=yaw)
                portals.extend(u.Transform(u.Vector(*p), rotation, u.Vector(1, 1, 1)) for p in (a, b))
                retained_runs.append(run)
                for p, q in zip(run, run[1:]):
                    length = math.dist(p, q)
                    if length < 100.0:
                        continue
                    count = max(1, math.ceil(length / 4000.0))
                    for k in range(count):
                        start = safe.interpolate(p, q, k / count)
                        end = safe.interpolate(p, q, (k + 1) / count)
                        seg = math.dist(start, end)
                        direction = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
                        pitch = math.degrees(math.asin(max(-1.0, min(1.0, (end[2] - start[2]) / seg))))
                        tubes.append(u.Transform(u.Vector(*midpoint(start, end)),
                                                u.Rotator(roll=0.0, pitch=pitch, yaw=direction),
                                                u.Vector(seg / 4060.0, 1.0, 1.0)))
    return tubes, portals, retained_runs


def bridge_geometry(lines, heights, occupied_cells, existing_pier_keys):
    decks = []
    seen = set(occupied_cells)
    for line in lines:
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
                transform = u.Transform(u.Vector(*q), u.Rotator(roll=0.0, pitch=pitch, yaw=yaw), u.Vector(1, 1, 1))
                decks.append({"transform": transform, "position": q})
            carry = run - length
    deck_ground = heights.sample([(row["position"][0], row["position"][1]) for row in decks])
    timber, stone = [], []
    for row, floor in zip(decks, deck_ground):
        (stone if row["position"][2] - floor >= 1800.0 else timber).append(row)
    piers = {}
    for item in stone:
        transform = item["transform"]
        rot = transform.rotation.rotator()
        for sign in (-1.0, 1.0):
            endpoint = u.MathLibrary.transform_location(transform, u.Vector(sign * 600.0, 0.0, 0.0))
            px, py, rail_z = xyz(endpoint)
            key = (round(px / 25.0), round(py / 25.0))
            if key in existing_pier_keys:
                continue
            top = rail_z + viaduct.SPRING_CM
            if key not in piers or top > piers[key][2]:
                piers[key] = (px, py, top, rot.yaw)
    pier_rows = list(piers.values())
    pier_ground = heights.sample([(row[0], row[1]) for row in pier_rows])
    pier_transforms, footing_transforms = [], []
    for (px, py, top, yaw), floor in zip(pier_rows, pier_ground):
        height = max(100.0, top - floor + 30.0)
        pier_transforms.append(u.Transform(u.Vector(px, py, top), u.Rotator(roll=0, pitch=0, yaw=yaw),
                                           u.Vector(1, 1, height / viaduct.PIER_HEIGHT_CM)))
        footing_transforms.append(u.Transform(u.Vector(px, py, floor + 8.0),
                                              u.Rotator(roll=0, pitch=0, yaw=yaw), u.Vector(1, 1, 1)))
    return ([row["transform"] for row in timber], [row["transform"] for row in stone],
            pier_transforms, footing_transforms)


def main():
    raise RuntimeError("Legacy East generation retired. Do not reapply rebuild_aligned_engineering to Province_West.")


if __name__ == "__main__":
    main()
