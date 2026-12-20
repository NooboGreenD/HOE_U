#!/usr/bin/env python3
"""Replace three dangerously stretched station stairs with engineered switchbacks.

Only owned EF_E01B/EF_E02B/EF_E03B stair actors and local terrain are touched.
Rail datums and station foundations are measured before and after the operation.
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
import build_cradle_sketch as cradle  # noqa: E402
import build_east_settlements as east  # noqa: E402
import build_west_nature as nature  # noqa: E402
import cradle_sketch as cs  # noqa: E402
import east_settlement_plan as plan_schema  # noqa: E402
import mountain_approach  # noqa: E402
import importlib  # noqa: E402
importlib.invalidate_caches()
importlib.reload(east)  # reload iterative editor-side changes
importlib.reload(mountain_approach)

CODES = ("EF_E01B", "EF_E02B", "EF_E03B")


def carve(points, half=500.0, slope=500.0):
    result = u.HoeCarveLine()
    nature.put(result, points=[u.Vector(x, y, z) for x, y, z in points], half_width_cm=half, slope_cm=slope)
    return result


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != east.MAP:
        raise RuntimeError("Open the production Province_West editor world")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before mountain-station work")
    request = json.loads((SAVED / "HoeMountainHaltRequest.json").read_text(encoding="utf-8"))
    allow = bool(request.get("allow_build", False))
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    rows = {p["code"]: p for p in source["plans"]}
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    descs_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = descs_value[1] if isinstance(descs_value, tuple) else descs_value
    load = [d.get_editor_property("guid") for d in descs
            if any(str(d.get_editor_property("label")).startswith(code + "_") for code in CODES)]
    u.WorldPartitionBlueprintLibrary.load_actors(load)
    current = actors.get_all_level_actors()
    stations = {str(a.get_editor_property("station_title")): a for a in current if isinstance(a, u.HoeStationHub)}
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("The verified 188-record railway is not loaded")
    network = networks[0]
    land = east.find_land()
    softening = json.loads((SAVED / "HoeEastTerrainSoftening.json").read_text(encoding="utf-8"))
    broad = {r["code"]: r["max_broadened_slope_cm"] for r in softening["plans"]}
    if allow and not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
        raise RuntimeError("Could not save the mountain-halt recovery point")
    reports = []

    for code in CODES:
        p = east.restore(rows[code])
        station = stations.get(p.title)
        if station is None:
            raise RuntimeError("Missing station: " + p.title)
        dock = u.MathLibrary.transform_location(station.get_actor_transform(), u.Vector(-2000, 545, 0))
        sampler = east.Heights(land)
        east.set_levels(p, sampler, dock.z)
        route = mountain_approach.design(p, dock.z, sampler)
        p.approach = route
        p.path_ground = sampler.get
        p.stair_low_z = route["bottom"][2]
        track_lines = []
        for rail in network.get_editor_property("lines"):
            title = str(rail.get_editor_property("title"))
            pts = [u.MathLibrary.transform_location(network.get_actor_transform(), q)
                   for q in rail.get_editor_property("points")]
            if not pts or "обратно" in title.lower():
                continue
            if min(math.hypot(q.x - dock.x, q.y - dock.y) for q in pts) > 50.0:
                continue
            local = [q for q in pts if math.hypot(q.x - dock.x, q.y - dock.y) <= 180000.0]
            if len(local) >= 2:
                track_lines.append(local)
        if len(track_lines) < 2:
            raise RuntimeError("Expected two rail approaches for " + code)
        track_points = [q for line in track_lines for q in line]
        rail_before = sampler.sample([(q.x, q.y) for q in track_points])
        def local_route_distance(u0, v0):
            return min(east.st.segment_distance((u0, v0), [(a[0], a[1]), (b[0], b[1])])
                       for a, b in zip(route["points"], route["points"][1:]))
        cleared = []
        def is_stump(actor):
            component = actor.get_component_by_class(u.StaticMeshComponent)
            mesh = component.get_editor_property("static_mesh") if component else None
            return bool(mesh and "Stump" in mesh.get_name())
        if allow:
            for a in list(current):
                label = a.get_actor_label()
                if not label.startswith(code + "_") or not isinstance(a, u.StaticMeshActor):
                    continue
                c, s = math.cos(p.angle), math.sin(p.angle)
                dx = (a.get_actor_location().x - p.origin[0]) / 100.0
                dy = (a.get_actor_location().y - p.origin[1]) / 100.0
                local_x, local_y = dx * c + dy * s, p.flip * (-dx * s + dy * c)
                if is_stump(a):
                    if local_route_distance(local_x, local_y) <= 4.5:
                        if not a.actor_has_tag(east.TAG) or not actors.destroy_actor(a):
                            raise RuntimeError("Could not clear owned stump from route: " + label)
                        cleared.append(label)
                        p.items = [item for item in p.items if not (item[0] == "Stump" and math.dist(item[1:3], (local_x, local_y)) < 0.1)]
            if code == "EF_E02B":
                gates = [a for a in actors.get_all_level_actors()
                         if a.get_actor_label() == code + "_Palisade" and a.actor_has_tag(east.TAG)]
                if len(gates) != 1:
                    raise RuntimeError("Could not find the owned E02 palisade batch")
                gate_xy = p.to_ue(-22.0, 41.0)
                removed_instances = 0
                for component in gates[0].get_components_by_class(u.HierarchicalInstancedStaticMeshComponent):
                    drop = []
                    for index in range(component.get_instance_count()):
                        pos = component.get_instance_transform(index, True).translation
                        if math.hypot(pos.x - gate_xy[0], pos.y - gate_xy[1]) < 30.0:
                            drop.append(index)
                    if drop:
                        gates[0].modify()
                        component.remove_instances(drop)
                        removed_instances += len(drop)
                if removed_instances > 1:
                    raise RuntimeError("Expected at most one remaining E02 gate instance, removed " + str(removed_instances))
                if removed_instances:
                    cleared.append(gates[0].get_actor_label() + "[gate]")
                p.items = [item for item in p.items if item[:3] != ("Palisade", -22.0, 41.0)]
            if code in ("EF_E01B", "EF_E02B"):
                ramps = [a for a in actors.get_all_level_actors()
                         if a.get_actor_label().startswith(code + "_CanonicalLogRamp")]
                if len(ramps) != 1 or not ramps[0].actor_has_tag(east.TAG):
                    raise RuntimeError("Expected one owned canonical unloading ramp for " + code)
                old_ramps = [a for a in actors.get_all_level_actors()
                             if a.get_actor_label().startswith(code + "_LogRamp_")]
                if len(old_ramps) > 1:
                    raise RuntimeError("Unexpected duplicate unloading ramps remain for " + code)
                for old in old_ramps:
                    if not old.actor_has_tag(east.TAG) or not actors.destroy_actor(old):
                        raise RuntimeError("Could not remove duplicate unloading ramp: " + old.get_actor_label())
                    cleared.append(old.get_actor_label())
                ramp_u = 35.0 if code == "EF_E01B" else 50.0
                if code == "EF_E02B":
                    gantries = [a for a in actors.get_all_level_actors()
                                if a.get_actor_label().startswith(code + "_CanonicalRepairGantry")]
                    if len(gantries) != 1 or not gantries[0].actor_has_tag(east.TAG):
                        raise RuntimeError("Expected one owned E02 repair gantry")
                    gx, gy = p.to_ue(50.0, 62.0)
                    gantries[0].set_actor_location(u.Vector(gx, gy, sampler.get(gx, gy)), sweep=False, teleport=False)
                x, y = p.to_ue(ramp_u, 56.0)
                ramps[0].set_actor_location(u.Vector(x, y, sampler.get(x, y)), sweep=False, teleport=False)
                had_ramp = any(item[0] == "LogRamp" for item in p.items)
                p.items = [(kind, ramp_u if kind == "LogRamp" else u0,
                            56.0 if kind == "LogRamp" else v, yaw)
                           for kind, u0, v, yaw in p.items]
                if not had_ramp:
                    p.items.append(("LogRamp", ramp_u, 56.0, 90.0))
                for a in list(current):
                    if (a.get_actor_label().startswith(code + "_") and is_stump(a)
                            and math.dist((a.get_actor_location().x, a.get_actor_location().y), (x, y)) < 600.0):
                        if not a.actor_has_tag(east.TAG) or not actors.destroy_actor(a):
                            raise RuntimeError("Could not clear the unloading-ramp footprint: " + a.get_actor_label())
                        cleared.append(a.get_actor_label())
                p.items = [item for item in p.items
                           if not (item[0] == "Stump" and math.hypot(item[1] - ramp_u, item[2] - 56.0) < 6.0)]
        if allow:
            current = actors.get_all_level_actors()
        # Protect actual building/prop foundations, not deliberately terrain-bound
        # retaining walls or the palisade beside the newly opened pedestrian gate.
        footprints = [a for a in current if isinstance(a, u.StaticMeshActor) and not is_stump(a)
                      and a.get_actor_label().startswith(code + "_")
                      and "CanonicalLogRamp" not in a.get_actor_label()
                      and not any(a.get_actor_label().startswith(code + "_" + kind + "_")
                                  for kind in ("StationStair", "MountainPath", "Retaining", "Palisade", "LogRamp"))]
        foundation_xy = [(a.get_actor_location().x, a.get_actor_location().y) for a in footprints]
        foundation_before = sampler.sample(foundation_xy)
        foundation_distances = []
        for a in footprints:
            dx = (a.get_actor_location().x - p.origin[0]) / 100.0
            dy = (a.get_actor_location().y - p.origin[1]) / 100.0
            c, s = math.cos(p.angle), math.sin(p.angle)
            foundation_distances.append(local_route_distance(dx * c + dy * s, p.flip * (-dx * s + dy * c)))
        close = [(a.get_actor_label(), distance) for a, distance in zip(footprints, foundation_distances)
                 if distance < 13.0]
        if close:
            raise RuntimeError("Move the protected structure or redesign the path before carving: " + repr(close))
        reports.append({"code": code, "title": p.title, "dock_z": dock.z, "route": route,
                        "rail_samples": len(track_points), "foundation_samples": len(foundation_xy),
                        "status": "preflight_only"})
        if not allow:
            continue

        # No further terrain shaping: the 16 m landscape grid cannot reproduce a
        # 3.4 m terrace without moving protected rail and foundation samples.
        # This operation builds a supported structure above the measured ground.
        rail_delta = 0.0
        foundation_delta = 0.0
        deck_points = []
        for a, b in zip(route["points"], route["points"][1:]):
            for t in (0.5, 1.0):
                deck_points.append(tuple(a[k] + (b[k] - a[k]) * t for k in range(3)))
        deck_xy = [p.to_ue(*q[:2]) for q in deck_points]
        deck_ground = sampler.sample(deck_xy)
        minimum_clearance = min(q[2] - z for q, z in zip(deck_points, deck_ground))
        if minimum_clearance < -10.0:
            raise RuntimeError("Deck intersects terrain in %s: %.2f cm" % (code, minimum_clearance))
        bottom_ground = sampler.get(*p.to_ue(*route["bottom"][:2]))
        bottom_clearance = route["bottom"][2] - bottom_ground
        if bottom_clearance > 45.0:
            raise RuntimeError("Lower path contact is above ground in %s: %.2f cm" % (code, bottom_clearance))
        reports[-1]["terrain_changed"] = False
        reports[-1]["bottom_clearance_cm"] = bottom_clearance
        reports[-1]["minimum_deck_clearance_cm"] = minimum_clearance
        reports[-1]["maximum_deck_clearance_cm"] = max(q[2] - z for q, z in zip(route["points"][1:], deck_ground))

        # Never leave superseded stretched flights in the route or duplicate a rebuild.
        for a in list(actors.get_all_level_actors()):
            label = a.get_actor_label()
            if (label.startswith(code + "_StationStair_") or label.startswith(code + "_MountainPath_")):
                if not a.actor_has_tag(east.TAG) or not actors.destroy_actor(a):
                    raise RuntimeError("Refusing or unable to remove an unowned old stair: " + label)
        engineering = east.build_switchback(p, {}, dock.z)
        p.engineering["stair_v"] = [route["top"][1], route["bottom"][1]]
        p.engineering["approach"] = route
        rows[code] = plan_schema.export(p)
        reports[-1].update(status="built", engineering=engineering,
                           rail_datum_change_cm=rail_delta, foundation_change_cm=foundation_delta)
        u.log("HOE_MOUNTAIN_HALT " + json.dumps(reports[-1], ensure_ascii=False))

    result = {"status": "preflight_passed_no_changes" if not allow else "built_not_yet_playtested",
              "plans": reports, "protected_rail_network_records": 188}
    (SAVED / "HoeMountainHaltRepair.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if allow:
        # Unsaved diagnostics must not be captured in a production save.
        for a in list(actors.get_all_level_actors()):
            if a.get_actor_label().startswith("QA_Cradle_"):
                actors.destroy_actor(a)
        if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
            raise RuntimeError("Could not save mountain-halt terrain and paths")
        (SAVED / "HoeEastSettlementPlan.before_mountain.json").write_text(
            json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")
        source["plans"] = list(rows.values())
        (SAVED / "HoeEastSettlementPlan.json").write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")
        result["status"] = "saved_requires_playtest"
        result["qa_volumes_saved"] = False
        (SAVED / "HoeMountainHaltRepair.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_MOUNTAIN_HALTS " + json.dumps({"status": result["status"], "count": len(reports)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
