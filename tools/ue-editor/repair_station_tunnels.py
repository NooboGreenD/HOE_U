"""Keep railway tubes and Landscape visibility holes outside every station.

A read-only preflight always precedes the armed write. Only EastFill tunnel and
portal actors are replaced; rail paths, stations, platforms and other actors stay.
"""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_fill as fill
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs
import rail_station_tunnels as safe
import importlib
importlib.reload(safe)

REQUEST = SAVED / "HoeStationTunnelRepairRequest.json"
OUTPUT = SAVED / "HoeStationTunnelRepair.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def stroke(points, half=2400.0):
    result = u.HoeTrackStroke()
    result.set_editor_property("points", [u.Vector2D(p[0], p[1]) for p in points])
    result.set_editor_property("half_width_cm", half)
    result.set_editor_property("strength", 1.0)
    return result


def same_points(a, b):
    return len(a) == len(b) and all(math.dist(p, q) < 0.01 for p, q in zip(a, b))


def midpoint(a, b):
    return [(a[i] + b[i]) * 0.5 for i in range(3)]


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open Province_West before station tunnel repair")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before station tunnel repair")
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    desc_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = desc_value[1] if isinstance(desc_value, tuple) else desc_value
    prefixes = ("EastFill_Tunnel_", "EastFill_Portal_")
    # Weightmap allocations and collision components exist only on loaded proxies.
    # Loading just the tunnel meshes leaves most of the continent's Landscape
    # unloaded, so SetAlphaData/FinalHole validation cannot cover the full route.
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
                                                 if str(d.get_editor_property("label")).startswith(prefixes)
                                                 or str(d.get_editor_property("native_class").get_name())
                                                 in ("Landscape", "LandscapeStreamingProxy")])
    current = actors.get_all_level_actors()
    land = east.find_land()
    family = list(u.HoeWorldBuilderLibrary.landscape_family(land))
    hole_material = "/Game/HOE/Art/Environment/West/Materials/M_Hoe_LandscapeHole.M_Hoe_LandscapeHole"
    bad_hole_materials = [a.get_actor_label() for a in family
                          if not a.get_editor_property("landscape_hole_material")
                          or a.get_editor_property("landscape_hole_material").get_path_name() != hole_material]
    if bad_hole_materials:
        raise RuntimeError("Invalid Landscape hole material: " + repr(bad_hole_materials[:12]))
    u.log("HOE_STATION_LANDSCAPE loaded_family=%d hole_material=valid" % len(family))
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Expected the verified 188-record network")
    plan = json.loads((SAVED / "HoeEastFillReady.json").read_text(encoding="utf-8"))
    actual_lines = networks[0].get_editor_property("lines")
    for source, line in zip(plan["lines"], actual_lines[-len(plan["lines"]):]):
        if (line.get_editor_property("section") != source["section"] or
                not same_points([xyz(v) for v in line.get_editor_property("points")], source["points"])):
            raise RuntimeError("Rail path changed; refusing engineering reconstruction")
    by_label = {}
    for actor in current:
        if actor.get_actor_label().startswith(prefixes):
            by_label.setdefault(actor.get_actor_label(), []).append(actor)
    if any(len(rows) != 1 for rows in by_label.values()):
        raise RuntimeError("Duplicate railway tunnel labels")
    if len([a for a in current if a.get_actor_label().startswith("EastFill_Tunnel_")]) != 1085:
        raise RuntimeError("Unexpected tunnel generation; expected original 1085 tubes")
    hubs = [a for a in current if isinstance(a, u.HoeStationHub)]
    station_by_title = {s["name"]: s for s in plan["stations"]}
    rectangles = []
    station_rows = []
    for hub in hubs:
        title = str(hub.get_editor_property("station_title"))
        source = station_by_title.get(title)
        length = source["platform_length_m"] if source else 88.0
        hub_at = xyz(hub.get_actor_location())
        rect = safe.station_rectangle(hub_at, hub.get_actor_rotation().yaw, length)
        dock = xyz(u.MathLibrary.transform_location(hub.get_actor_transform(), u.Vector(-2000, 545, 0)))
        if source and math.dist(dock, source["dock"]) > 1.0:
            raise RuntimeError("Station moved since its rail plan: " + title)
        rectangles.append({"title": title, "rect": rect})
        station_rows.append({"title": title, "hub": hub_at, "dock": dock, "platform_length_m": length,
                             "protected_local_bounds": list(rect[2:])})
    boxes = [row["rect"] for row in rectangles]
    groups = []
    tube_index = 0
    for line in plan["lines"]:
        if line["role"] not in ("main", "platform", "turnaround"):
            continue
        points = line["points"]
        for run_id, group in enumerate(fill.tunnel_runs(line)):
            first, last = max(0, group[0] - 1), min(len(points) - 1, group[-1] + 1)
            original = points[first:last + 1]
            old_tubes = []
            for i in range(first, last):
                length = math.dist(points[i], points[i + 1])
                if length < 100.0:
                    continue
                count = max(1, math.ceil(length / 4000.0))
                old_tubes.extend("EastFill_Tunnel_%04d" % (tube_index + k) for k in range(count))
                tube_index += count
            old_portals = ["EastFill_Portal_%d_%02d_%d" % (line["section"], run_id, end) for end in (0, 1)]
            retained = safe.outside_runs(original, boxes)
            affected = len(retained) != 1 or not same_points(original, retained[0])
            groups.append({"section": line["section"], "title": line["title"], "run_id": run_id,
                           "original": original, "retained": retained, "affected": affected,
                           "old_tubes": old_tubes, "old_portals": old_portals})
    if tube_index != 1085:
        raise RuntimeError("Tube index mismatch: %d" % tube_index)
    missing = [label for g in groups if g["affected"] for label in g["old_tubes"] + g["old_portals"]
               if label not in by_label]
    if missing:
        raise RuntimeError("Missing original engineering actors: " + repr(missing[:12]))
    affected = [g for g in groups if g["affected"]]
    affected_stations = set()
    for g in affected:
        for row in station_rows:
            clipped = safe.outside_runs(g["original"], [next(r["rect"] for r in rectangles if r["title"] == row["title"])])
            if len(clipped) != 1 or not same_points(g["original"], clipped[0]):
                affected_stations.add(row["title"])
    summary = {"status": "preflight_passed_no_changes", "stations_protected": len(station_rows),
               "original_tubes": tube_index, "original_runs": len(groups), "affected_runs": len(affected),
               "old_tubes_to_remove": sum(len(g["old_tubes"]) for g in affected),
               "new_tubes": sum(math.ceil(math.dist(a, b) / 4000.0) for g in affected for run in g["retained"]
                                for a, b in zip(run, run[1:])),
               "affected_stations": sorted(affected_stations),
               "groups": [{"section": g["section"], "title": g["title"], "run_id": g["run_id"],
                           "original_length_m": safe.group_length(g["original"]) / 100.0,
                           "retained_length_m": sum(safe.group_length(r) for r in g["retained"]) / 100.0,
                           "retained_runs": g["retained"], "old_tubes": g["old_tubes"]} for g in affected],
               "stations": station_rows}
    if not affected:
        summary["status"] = "no_station_intersections_no_changes"
        OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in summary.items() if k not in ("groups", "stations")}, ensure_ascii=False))
        return
    allow = json.loads(REQUEST.read_text(encoding="utf-8")).get("allow_repair") is True
    if not allow:
        OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in summary.items() if k not in ("groups", "stations")}, ensure_ascii=False))
        return
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.save_current_level():
        raise RuntimeError("Cannot save the pre-repair recovery point")
    try:
        tube_mesh = fill.asset(fill.MESH_DIR + "/SM_Kit_RailTunnel")
        portal_mesh = fill.asset(fill.MESH_DIR + "/SM_Kit_RailTunnelPortal")
        removed_tubes = 0
        removed_portals = 0
        new_tubes = 0
        new_portals = 0
        for g in affected:
            for label in g["old_tubes"] + g["old_portals"]:
                actor = by_label[label][0]
                if not actors.destroy_actor(actor):
                    raise RuntimeError("Cannot remove superseded actor " + label)
                if label in g["old_tubes"]:
                    removed_tubes += 1
                else:
                    removed_portals += 1
            for sub, run in enumerate(g["retained"]):
                a, b = run[0], run[-1]
                yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                for end, point in enumerate((a, b)):
                    label = "EastFill_Portal_%d_%02d_%d_%d" % (g["section"], g["run_id"], sub, end)
                    actor = fill.spawn(u.StaticMeshActor, label, "Engineering/Tunnels", point, yaw)
                    actor.static_mesh_component.set_static_mesh(portal_mesh)
                    new_portals += 1
                for i, (p, q) in enumerate(zip(run, run[1:])):
                    length = math.dist(p, q)
                    n = max(1, math.ceil(length / 4000.0))
                    for k in range(n):
                        start = safe.interpolate(p, q, k / n)
                        end = safe.interpolate(p, q, (k + 1) / n)
                        mid = midpoint(start, end)
                        seg = math.dist(start, end)
                        pitch = math.degrees(math.asin(max(-1.0, min(1.0, (end[2] - start[2]) / seg))))
                        direction = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
                        label = "EastFill_Tunnel_StationSafe_%03d_%02d_%02d_%02d_%02d" % (
                            g["section"], g["run_id"], sub, i, k)
                        actor = fill.spawn(u.StaticMeshActor, label, "Engineering/Tunnels", mid, direction)
                        actor.set_actor_rotation(u.Rotator(roll=0.0, pitch=pitch, yaw=direction), False)
                        actor.set_actor_scale3d(u.Vector(seg / 4060.0, 1.0, 1.0))
                        actor.static_mesh_component.set_static_mesh(tube_mesh)
                        new_tubes += 1
        grid = cradle.grid(cs.Sketch(), production=True)
        restored = u.HoeWorldBuilderLibrary.cut_landscape_holes(
            world, grid, [stroke(g["original"]) for g in groups], True)
        u.log("HOE_STATION_RESTORE restored=%d" % restored)
        if restored < 0:
            raise RuntimeError("Landscape restore failed: %d" % restored)
        retained_runs = [run for g in groups for run in (g["retained"] if g["affected"] else [g["original"]])]
        cut = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, [stroke(run) for run in retained_runs], False)
        u.log("HOE_STATION_CUT cut=%d retained_runs=%d" % (cut, len(retained_runs)))
        if cut < 0:
            raise RuntimeError("Landscape cut failed: %d" % cut)
        station_queries = []
        for row in station_rows:
            length = row["platform_length_m"] * 100.0
            rect = next(r["rect"] for r in rectangles if r["title"] == row["title"])
            for x in range(-int(length) + 600, 601, 2000):
                for y in (-250.0, 0.0, 545.0):
                    station_queries.append(safe.from_local(float(x), y, 0.0, rect)[:2])
        visibility = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(
            land, [u.Vector2D(*p) for p in station_queries]))
        bad_stations = [{"point": p, "mask": mask} for p, mask in zip(station_queries, visibility) if mask != 0]
        if bad_stations:
            raise RuntimeError("Station visibility holes remain: " + repr(bad_stations[:8]))
        tunnel_queries = [u.Vector2D(*midpoint(a, b)[:2]) for run in retained_runs for a, b in zip(run, run[1:])]
        masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, tunnel_queries))
        bad_tunnels = [{"point": [q.x, q.y], "mask": mask} for q, mask in zip(tunnel_queries, masks) if mask != 255]
        if bad_tunnels:
            raise RuntimeError("Retained tunnels lack real Landscape holes: " + repr(bad_tunnels[:8]))
        if len(networks[0].get_editor_property("lines")) != 188:
            raise RuntimeError("Rail network changed during repair")
        if not levels.save_current_level():
            raise RuntimeError("Could not save station-safe railway engineering")
    except Exception as exc:
        REQUEST.write_text(json.dumps({"allow_repair": False}, indent=2), encoding="utf-8")
        report = {"status": "failed_rolled_back", "error": repr(exc)}
        OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        levels.load_level(fill.MAP)
        raise
    REQUEST.write_text(json.dumps({"allow_repair": False}, indent=2), encoding="utf-8")
    report = {"status": "saved_requires_station_boarding_playtest", "stations_protected": len(station_rows),
              "original_tubes": tube_index, "affected_runs": len(affected), "removed_tubes": removed_tubes,
              "new_tubes": new_tubes, "removed_portals": removed_portals, "new_portals": new_portals,
              "restored_visibility_cells": restored, "new_visibility_cells": cut,
              "station_visibility_samples": len(station_queries), "station_visibility_failures": 0,
              "retained_tunnel_midpoint_samples": len(tunnel_queries), "retained_tunnel_mask_failures": 0,
              "network_records": 188, "affected_groups": summary["groups"],
              "affected_stations": summary["affected_stations"]}
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("affected_groups", "affected_stations")}, ensure_ascii=False))
    u.log("HOE_STATION_TUNNELS " + json.dumps({k: report[k] for k in (
        "status", "stations_protected", "affected_runs", "removed_tubes", "new_tubes",
        "station_visibility_samples", "retained_tunnel_midpoint_samples")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
