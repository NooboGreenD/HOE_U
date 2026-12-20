"""Rebuild engineering only on the six independently validated aligned branches.

The saved rail graph is authoritative. Old tunnel ownership is recovered from the
original deterministic labels, never from broad spatial deletion. New tubes,
portals, timber trestles and masonry viaducts use a few HISM batches. All station
rectangles stay open and every retained tunnel is checked against collision-aware
Landscape visibility after the cut.
"""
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
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open Province_West before aligned engineering rebuild")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before aligned engineering rebuild")
    alignment = json.loads((SAVED / "HoeStationAlignmentApply.json").read_text(encoding="utf-8"))
    viaduct_report = json.loads((SAVED / "HoeViaductRepair.json").read_text(encoding="utf-8"))
    validation = json.loads((SAVED / "HoeStationAlignmentValidation.json").read_text(encoding="utf-8"))
    if (alignment.get("status") != "saved_requires_engineering_and_timetable_rebuild"
            or viaduct_report.get("status") != "saved_requires_rendered_playtest"
            or validation.get("status") != "passed"):
        raise RuntimeError("Alignment, masonry viaducts and offline validation must be complete first")
    old = json.loads((SAVED / "HoeEastFillReady.json").read_text(encoding="utf-8"))
    plan = json.loads((SAVED / "HoeEastStationAlignedPlan.json").read_text(encoding="utf-8"))
    changed_sections = set(alignment["changed_sections"])
    forward_sections = {line["section"] for line in plan["lines"]
                        if line["role"] == "platform" and line.get("station_aligned")}
    if len(forward_sections) != 6 or not forward_sections <= changed_sections:
        raise RuntimeError("Expected exactly six aligned forward sections")
    desc_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = desc_value[1] if isinstance(desc_value, tuple) else desc_value
    prefixes = ("EastFill_Tunnel_", "EastFill_Portal_", "EastFill_TrestleBatch_",
                "EastFill_StoneViaductBatch_", "EastFill_Aligned")
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("label")).startswith(prefixes)
        or str(d.get_editor_property("native_class").get_name()) in ("Landscape", "LandscapeStreamingProxy", "HoeRailNetwork", "HoeStationHub")])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    current = actors.get_all_level_actors()
    if any(a.get_actor_label().startswith("EastFill_Aligned") for a in current):
        raise RuntimeError("Aligned engineering already exists; inspect instead of duplicating")
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Expected the aligned 188-record network")
    actual = list(networks[0].get_editor_property("lines"))[-122:]
    for source, line in zip(plan["lines"], actual):
        points = [xyz(v) for v in line.get_editor_property("points")]
        if line.get_editor_property("section") != source["section"] or not same_points(points, source["points"]):
            raise RuntimeError("Live network differs from the validated alignment")
    land = east.find_land()
    family = list(u.HoeWorldBuilderLibrary.landscape_family(land))
    hole_material = "/Game/HOE/Art/Environment/West/Materials/M_Hoe_LandscapeHole.M_Hoe_LandscapeHole"
    if any(not a.get_editor_property("landscape_hole_material")
           or a.get_editor_property("landscape_hole_material").get_path_name() != hole_material for a in family):
        raise RuntimeError("Invalid Landscape hole material")
    heights = east.Heights(land)
    changed_forward = []
    for line in plan["lines"]:
        if line["role"] != "platform" or not line.get("station_aligned"):
            continue
        queries = [u.Vector2D(p[0], p[1]) for p in line["points"]]
        ground = []
        for start in range(0, len(queries), 768):
            ground.extend(float(z) for z in u.HoeWorldBuilderLibrary.sample_saved_landscape(land, queries[start:start + 768]))
        if len(ground) != len(queries) or any(not math.isfinite(z) for z in ground):
            raise RuntimeError("Incomplete aligned Landscape samples")
        bridges, carves, tunnels = [], [], []
        for i, (p, z) in enumerate(zip(line["points"], ground)):
            clearance = p[2] - z
            entry = {"index": i, "point": list(p), "ground_z": z, "clearance_m": clearance / 100.0}
            (bridges if clearance > 1200.0 else tunnels if clearance < -3000.0 else carves).append(entry)
        line["bridge_points"], line["carve_points"], line["tunnel_points"] = bridges, carves, tunnels
        line["ground_range_m"] = [min(ground) / 100.0, max(ground) / 100.0]
        line["length_m"] = sum(math.dist(a, b) for a, b in zip(line["points"], line["points"][1:])) / 100.0
        line["max_abs_grade"] = max(abs(b[2] - a[2]) / max(0.01, math.dist(a[:2], b[:2]))
                                    for a, b in zip(line["points"], line["points"][1:]))
        reverse = next(r for r in plan["lines"] if r["role"] == "reverse" and r["section"] != line["section"]
                       and same_points(r["points"], list(reversed(line["points"]))))
        for key in ("ground_range_m", "length_m", "max_abs_grade"):
            reverse[key] = line[key]
        last_index = len(line["points"]) - 1
        for key in ("bridge_points", "carve_points", "tunnel_points"):
            reverse[key] = [dict(entry, index=last_index - entry["index"],
                                 point=list(reverse["points"][last_index - entry["index"]]))
                            for entry in reversed(line[key])]
        changed_forward.append(line)
    station_by_title = {s["name"]: s for s in plan["stations"]}
    boxes, station_rows = [], []
    for hub in [a for a in current if isinstance(a, u.HoeStationHub)]:
        title = str(hub.get_editor_property("station_title"))
        source = station_by_title.get(title)
        length = source["platform_length_m"] if source else 88.0
        rect = safe.station_rectangle(xyz(hub.get_actor_location()), hub.get_actor_rotation().yaw, length)
        boxes.append(rect)
        station_rows.append({"title": title, "rect": rect, "platform_length_m": length})
    forward_keys = {(line["section"], line["next_section"]) for line in changed_forward}
    old_forward = [line for line in old["lines"] if line["role"] == "platform"
                   and (line["section"], line["next_section"]) in forward_keys]
    if len(old_forward) != 6:
        raise RuntimeError("Expected exactly six explicitly aligned source paths")
    old_segments = [(a, b) for line in old_forward for a, b in zip(line["points"], line["points"][1:])]
    old_segment_index = {}
    spatial_cell = 5000.0
    for a, b in old_segments:
        dx, dy = b[0] - a[0], b[1] - a[1]
        denom = dx * dx + dy * dy
        if denom < 0.01:
            continue
        entry = (a, b, dx, dy, denom)
        for cx in range(math.floor(min(a[0], b[0]) / spatial_cell), math.floor(max(a[0], b[0]) / spatial_cell) + 1):
            for cy in range(math.floor(min(a[1], b[1]) / spatial_cell), math.floor(max(a[1], b[1]) / spatial_cell) + 1):
                old_segment_index.setdefault((cx, cy), []).append(entry)
    def on_old_path(position):
        # Exact generated centres lie on a selected segment; broad section-id deletion is forbidden.
        px, py = math.floor(position[0] / spatial_cell), math.floor(position[1] / spatial_cell)
        for cx in range(px - 1, px + 2):
            for cy in range(py - 1, py + 2):
                for a, b, dx, dy, denom in old_segment_index.get((cx, cy), []):
                    t = ((position[0] - a[0]) * dx + (position[1] - a[1]) * dy) / denom
                    if t < -1e-7 or t > 1.0 + 1e-7:
                        continue
                    q = [a[k] + (b[k] - a[k]) * t for k in range(3)]
                    if math.dist(position, q) < 1.0:
                        return True
        return False
    old_tunnels = [a for a in current if a.get_actor_label().startswith(("EastFill_Tunnel_", "EastFill_Portal_"))]
    removed_engineering = [a for a in old_tunnels if on_old_path(xyz(a.get_actor_location()))]
    # All new station-safe runs are calculated before the armed write.
    new_tubes, new_portals, retained_runs = tunnel_geometry({"lines": changed_forward}, boxes)
    all_retained_tubes, all_retained_portals, all_retained_runs = tunnel_geometry(plan, boxes)
    bridge_rows = [a for a in current if a.get_actor_label().startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_"))]
    component_rows = []
    for actor in bridge_rows:
        components = list(actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent))
        if len(components) != 1:
            raise RuntimeError("Unexpected bridge component count " + actor.get_actor_label())
        component = components[0]
        mesh = component.get_editor_property("static_mesh")
        if mesh is None:
            raise RuntimeError("Empty bridge batch " + actor.get_actor_label())
        if (math.dist(xyz(actor.get_actor_location()), [0, 0, 0]) > 0.01
                or any(abs(v) > 0.01 for v in (actor.get_actor_rotation().roll, actor.get_actor_rotation().pitch, actor.get_actor_rotation().yaw))
                or any(abs(v - 1) > 0.001 for v in xyz(actor.get_actor_scale3d()))):
            raise RuntimeError("Bridge batch must have identity actor transform")
        transforms = [component.get_instance_transform(i, True) for i in range(component.get_instance_count())]
        component_rows.append({"actor": actor, "component": component, "mesh": mesh.get_name(), "original": transforms})
    removed_pier_keys = set()
    retained_stone_endpoint_keys = set()
    occupied_cells = set()
    for row in component_rows:
        if row["mesh"] not in ("SM_Kit_Trestle", "SM_Kit_StoneViaductBay"):
            continue
        keep = []
        for transform in row["original"]:
            position = xyz(transform.translation)
            if on_old_path(position):
                rot = transform.rotation.rotator()
                for sign in (-1.0, 1.0):
                    endpoint = u.MathLibrary.transform_location(transform, u.Vector(sign * 600, 0, 0))
                    removed_pier_keys.add((round(endpoint.x / 25.0), round(endpoint.y / 25.0)))
            else:
                keep.append(transform)
                occupied_cells.add((round(position[0] / 400.0), round(position[1] / 400.0)))
                if row["mesh"] == "SM_Kit_StoneViaductBay":
                    for sign in (-1.0, 1.0):
                        endpoint = u.MathLibrary.transform_location(transform, u.Vector(sign * 600, 0, 0))
                        retained_stone_endpoint_keys.add((round(endpoint.x / 25.0), round(endpoint.y / 25.0)))
        row["keep"] = keep
    removed_pier_keys -= retained_stone_endpoint_keys
    for row in component_rows:
        if row["mesh"] in ("SM_Kit_Trestle", "SM_Kit_StoneViaductBay"):
            continue
        row["keep"] = [t for t in row["original"]
                       if (round(t.translation.x / 25.0), round(t.translation.y / 25.0)) not in removed_pier_keys]
    existing_pier_keys = {(round(t.translation.x / 25.0), round(t.translation.y / 25.0))
                          for row in component_rows if row["mesh"] == "SM_Kit_StoneViaductPier" for t in row["keep"]}
    timber, stone, piers, footings = bridge_geometry(changed_forward, heights, occupied_cells, existing_pier_keys)
    summary = {"status": "preflight_passed_no_changes", "changed_forward_sections": sorted(forward_sections),
               "old_tunnel_and_portal_actors": len(removed_engineering), "new_tube_instances": len(new_tubes),
               "new_portal_instances": len(new_portals), "new_timber_bays": len(timber), "new_stone_bays": len(stone),
               "new_piers": len(piers), "new_footings": len(footings),
               "removed_bridge_instances": sum(len(row["original"]) - len(row["keep"]) for row in component_rows),
               "station_rectangles": len(boxes), "retained_tunnel_runs": len(all_retained_runs),
               "landscape_proxies": len(family), "network_records": 188}
    if not json.loads(REQUEST.read_text(encoding="utf-8")).get("allow_rebuild") is True:
        OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False))
        return
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.save_current_level():
        raise RuntimeError("Could not save aligned engineering recovery point")
    touched_packages = set()
    try:
        for actor in removed_engineering:
            if not actors.destroy_actor(actor):
                raise RuntimeError("Could not remove old aligned tunnel " + actor.get_actor_label())
        for row in component_rows:
            if len(row["keep"]) == len(row["original"]):
                continue
            component = row["component"]
            row["actor"].modify()
            component.modify()
            component.clear_instances()
            if row["keep"]:
                component.add_instances(row["keep"], False, True)
            touched_packages.add(row["actor"].get_package())
            if component.get_instance_count() != len(row["keep"]):
                raise RuntimeError("Retained bridge count mismatch " + row["actor"].get_actor_label())
        meshes = {
            "timber": fill.asset(fill.MESH_DIR + "/SM_Kit_Trestle"),
            "stone": fill.asset(fill.MESH_DIR + "/SM_Kit_StoneViaductBay"),
            "pier": fill.asset(fill.MESH_DIR + "/SM_Kit_StoneViaductPier"),
            "footing": fill.asset(fill.MESH_DIR + "/SM_Kit_StoneViaductFooting"),
            "tube": fill.asset(fill.MESH_DIR + "/SM_Kit_RailTunnel"),
            "portal": fill.asset(fill.MESH_DIR + "/SM_Kit_RailTunnelPortal"),
        }
        add_batch("EastFill_AlignedTrestleBatch", "Engineering/AlignedBridges", meshes["timber"], timber)
        add_batch("EastFill_AlignedStoneViaductBatch_Bay", "Engineering/AlignedBridges", meshes["stone"], stone)
        add_batch("EastFill_AlignedStoneViaductBatch_Pier", "Engineering/AlignedBridges", meshes["pier"], piers)
        add_batch("EastFill_AlignedStoneViaductBatch_Footing", "Engineering/AlignedBridges", meshes["footing"], footings)
        add_batch("EastFill_AlignedTunnelBatch", "Engineering/AlignedTunnels", meshes["tube"], new_tubes)
        add_batch("EastFill_AlignedPortalBatch", "Engineering/AlignedTunnels", meshes["portal"], new_portals)
        grid = cradle.grid(cs.Sketch(), production=True)
        old_runs = []
        for line in old["lines"]:
            points = line["points"]
            for group in fill.tunnel_runs(line):
                first, last = max(0, group[0] - 1), min(len(points) - 1, group[-1] + 1)
                old_runs.append(points[first:last + 1])
        restored = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, [stroke(run) for run in old_runs], True)
        if restored < 0:
            raise RuntimeError("Could not restore superseded Landscape holes")
        cut = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, [stroke(run) for run in all_retained_runs], False)
        if cut < 0:
            raise RuntimeError("Could not cut retained aligned Landscape holes")
        station_queries = []
        for row in station_rows:
            for x in range(int(row["rect"][2]) + 600, 601, 2000):
                for y in (-250.0, 0.0, 545.0):
                    station_queries.append(safe.from_local(float(x), y, 0.0, row["rect"])[:2])
        visibility = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, [u.Vector2D(*p) for p in station_queries]))
        if any(mask != 0 for mask in visibility):
            raise RuntimeError("Station visibility holes remain after aligned rebuild")
        tunnel_queries = [u.Vector2D(*midpoint(a, b)[:2]) for run in all_retained_runs for a, b in zip(run, run[1:])]
        masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, tunnel_queries))
        if any(mask != 255 for mask in masks):
            raise RuntimeError("A retained aligned tunnel lacks a collision-aware Landscape hole")
        if len(networks[0].get_editor_property("lines")) != 188:
            raise RuntimeError("Rail network changed during engineering rebuild")
        touched_packages.update(a.get_package() for a in family)
        if not levels.save_current_level():
            raise RuntimeError("Could not save aligned engineering")
        if touched_packages and not u.EditorLoadingAndSavingUtils.save_packages(list(touched_packages), False):
            raise RuntimeError("Could not explicitly save retained bridge actor packages")
    except Exception as exc:
        REQUEST.write_text(json.dumps({"allow_rebuild": False}, indent=2), encoding="utf-8")
        OUTPUT.write_text(json.dumps({"status": "failed_rolled_back", "error": repr(exc)}, ensure_ascii=False, indent=2), encoding="utf-8")
        levels.load_level(fill.MAP)
        raise
    REQUEST.write_text(json.dumps({"allow_rebuild": False}, indent=2), encoding="utf-8")
    plan["status"] = "aligned_engineering_saved_requires_rendered_playtest"
    PLAN_OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    report = dict(summary)
    report.update({"status": "saved_requires_rendered_playtest", "restored_visibility_cells": restored,
                   "new_visibility_cells": cut, "station_visibility_samples": len(station_queries),
                   "station_visibility_failures": 0, "retained_tunnel_midpoint_samples": len(tunnel_queries),
                   "retained_tunnel_mask_failures": 0, "timetable_status": "stale_until_live_network_reaudited"})
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    u.log("HOE_ALIGNED_ENGINEERING " + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
