#!/usr/bin/env python3
"""Explicit integration test for the three HOE editor controllers on Province_Ashwood only."""
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
EXPECTED_MAP = "/Game/HOE/Maps/Province_Ashwood"
PREFIX = "HoeBPT_"


def camel_name(name):
    head, *tail = name.split("_")
    return head + "".join(part[:1].upper() + part[1:] for part in tail)


def get(actor, name):
    try:
        return actor.get_editor_property(name)
    except Exception:
        return actor.get_editor_property(camel_name(name))


def put(actor, **values):
    for key, value in values.items():
        try:
            actor.set_editor_property(key, value)
        except Exception:
            actor.set_editor_property(camel_name(key), value)


def invoke(actor, name):
    camel = camel_name(name)
    pascal = camel[:1].upper() + camel[1:]
    for candidate in (name, camel, pascal):
        method = getattr(actor, candidate, None)
        if method is not None:
            return method()
    return actor.call_method(pascal)


def v(x, y, z=0.0):
    return u.Vector(x, y, z)


def close(a, b, tolerance=0.01):
    return math.dist((a.x, a.y, a.z), (b.x, b.y, b.z)) <= tolerance


world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if EXPECTED_MAP not in world.get_path_name():
    raise RuntimeError("Refusing controller test outside Province_Ashwood: " + world.get_path_name())
if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Stop PIE before controller tests")
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
if not u.EditorLoadingAndSavingUtils.save_packages([world.get_package()], False):
    raise RuntimeError("Could not save the Province_Ashwood recovery point")
existing = actors.get_all_level_actors()
old = [a for a in existing if a.get_actor_label().startswith(PREFIX)]
for actor in old:
    if actor.get_class().get_name() == "BP_SettlementController_C":
        invoke(actor, "clear_settlement")
for actor in old:
    if actor.get_class().get_name() == "BP_StationController_C":
        hub = get(actor, "managed_station")
        if hub is not None and hub.get_editor_property("station_title") == "HoeBPT Station":
            actors.destroy_actor(hub)
for actor in old:
    actors.destroy_actor(actor)
existing = actors.get_all_level_actors()
landscape = next((a for a in existing if isinstance(a, u.Landscape)), None)
if landscape is None:
    raise RuntimeError("Province_Ashwood has no Landscape")

center_z = float(u.HoeWorldBuilderLibrary.sample_saved_landscape(landscape, [u.Vector2D(60000, 60000)])[0])
if not math.isfinite(center_z):
    raise RuntimeError("Test position is outside Landscape")
center = v(60000, 60000, center_z + 100.0)
report = {"status": "running", "world": world.get_path_name(), "checks": {}}

try:
    network = actors.spawn_actor_from_class(u.HoeRailNetwork, v(0, 0, 0))
    network.set_actor_label(PREFIX + "Network")
    rail_class = u.load_class(None, "/Game/HOE/Editor/Tools/BP_RailPathController.BP_RailPathController_C")
    station_class = u.load_class(None, "/Game/HOE/Editor/Tools/BP_StationController.BP_StationController_C")
    settlement_class = u.load_class(None, "/Game/HOE/Editor/Tools/BP_SettlementController.BP_SettlementController_C")
    if not all((rail_class, station_class, settlement_class)):
        raise RuntimeError("Controller Blueprint classes did not load")

    rail = actors.spawn_actor_from_class(rail_class, center)
    rail.set_actor_label(PREFIX + "Rail")
    if bool(rail.is_spatially_loaded):
        raise RuntimeError("Rail controller must remain loaded with the editor map")
    put(rail, target_network=network, line_title="HoeBPT loop", section=0, next_section=0,
        sample_spacing_cm=1000.0, minimum_radius_cm=14000.0, maximum_grade=0.012)
    radius = 20000.0
    points = [v(radius * math.cos(i * math.tau / 32), radius * math.sin(i * math.tau / 32), 0.0) for i in range(32)]
    spline = get(rail,"rail_spline")
    spline.set_spline_points(points, u.SplineCoordinateSpace.LOCAL, False)
    spline.set_closed_loop(True, False)
    for i in range(len(points)):
        spline.set_spline_point_type(i, u.SplinePointType.CURVE, False)
    spline.update_spline()
    invoke(rail, "build_preview")
    if not invoke(rail, "is_preview_valid"):
        raise RuntimeError("Rail preview failed: " + get(rail, "last_report"))
    before_networks = len([a for a in actors.get_all_level_actors() if isinstance(a, u.HoeRailNetwork)])
    invoke(rail, "apply_to_network")
    invoke(rail, "apply_to_network")
    lines = network.get_editor_property("lines")
    after_networks = len([a for a in actors.get_all_level_actors() if isinstance(a, u.HoeRailNetwork)])
    if len(lines) != 1 or before_networks != after_networks:
        raise RuntimeError("Rail apply created duplicates")
    if len(lines[0].get_editor_property("points")) < 100:
        raise RuntimeError("Rail sampling lost spline resolution")
    rail_dock = spline.get_location_at_distance_along_spline(spline.get_spline_length() * 0.2, u.SplineCoordinateSpace.WORLD)
    saved_dock = network.get_actor_transform().transform_location(lines[0].get_editor_property("points")[0])
    if not close(saved_dock, spline.get_location_at_spline_point(0, u.SplineCoordinateSpace.WORLD)):
        raise RuntimeError("Saved line does not match spline coordinates")
    report["checks"]["rail"] = {"idempotent": True, "line_count": len(lines),
        "points": len(lines[0].get_editor_property("points")), "report": get(rail,"last_report")}

    station = actors.spawn_actor_from_class(station_class, center)
    station.set_actor_label(PREFIX + "Station")
    if bool(station.is_spatially_loaded):
        raise RuntimeError("Station controller must remain loaded with the editor map")
    put(station, rail_path=rail, station_title="HoeBPT Station", dock_distance_cm=spline.get_spline_length() * 0.2,
        b_home_station=False, platform_side=1)
    invoke(station, "create_or_update_station")
    hub = get(station, "managed_station")
    if hub is None:
        raise RuntimeError(get(station, "last_report"))
    if bool(hub.is_spatially_loaded):
        raise RuntimeError("Managed station must match its controller loading mode")
    invoke(station, "align_to_rail")
    hubs = [a for a in actors.get_all_level_actors() if isinstance(a, u.HoeStationHub) and a.get_editor_property("station_title") == "HoeBPT Station"]
    dock = hub.get_actor_transform().transform_location(v(-2000, 545, 0))
    tangent = spline.get_tangent_at_distance_along_spline(spline.get_spline_length() * 0.2, u.SplineCoordinateSpace.WORLD)
    tangent.z = 0.0
    tangent_length = math.hypot(tangent.x, tangent.y)
    tangent = v(tangent.x / tangent_length, tangent.y / tangent_length, 0.0)
    forward = hub.get_actor_forward_vector()
    parallel = abs(forward.x * tangent.x + forward.y * tangent.y)
    if len(hubs) != 1 or not close(dock, rail_dock) or abs(parallel - 1.0) > 0.0001:
        raise RuntimeError("Station alignment or idempotence failed")
    report["checks"]["station"] = {"count": len(hubs), "dock_error_cm": math.dist(
        (dock.x, dock.y, dock.z), (rail_dock.x, rail_dock.y, rail_dock.z)), "parallel_dot": parallel,
        "report": get(station,"last_report")}

    settlement = actors.spawn_actor_from_class(settlement_class, center)
    settlement.set_actor_label(PREFIX + "Settlement")
    if bool(settlement.is_spatially_loaded):
        raise RuntimeError("Settlement controller must remain loaded with the editor map")
    put(settlement, settlement_title="HoeBPT Hamlet", random_seed=8128, building_count=10,
        outer_radius_cm=11000.0, inner_radius_cm=4500.0, max_ground_delta_cm=600.0,
        landscape=landscape, b_flatten_building_pads=False)
    invoke(settlement, "preview_settlement")
    if get(settlement, "preview_placement_count") != 10:
        raise RuntimeError("Settlement preview failed: " + get(settlement, "last_report"))
    if get(settlement, "generated_actors"):
        raise RuntimeError("Preview changed the level")
    invoke(settlement, "generate_settlement")
    generated = get(settlement, "generated_actors")
    if len(generated) != 10:
        raise RuntimeError(get(settlement, "last_report"))
    hash1 = get(settlement, "last_plan_hash")
    transforms1 = [(a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z,
                    a.get_actor_rotation().yaw, a.static_mesh_component.static_mesh.get_name()) for a in generated]
    invoke(settlement, "generate_settlement")
    generated2 = get(settlement, "generated_actors")
    transforms2 = [(a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z,
                    a.get_actor_rotation().yaw, a.static_mesh_component.static_mesh.get_name()) for a in generated2]
    owned = [a for a in actors.get_all_level_actors() if a.actor_has_tag("HoeSettlementGenerated")]
    if len(generated2) != 10 or len(owned) != 10 or transforms1 != transforms2 or hash1 != get(settlement,"last_plan_hash"):
        raise RuntimeError("Settlement regeneration is not deterministic or created duplicates")
    if any(bool(a.is_spatially_loaded) for a in generated2):
        raise RuntimeError("Generated buildings must match their controller loading mode")
    rail_clearances = []
    for a in generated2:
        p = a.get_actor_location()
        nearest = float("inf")
        for line in network.get_editor_property("lines"):
            pp = line.get_editor_property("points")
            for q in pp:
                nearest = min(nearest, math.hypot(p.x - q.x, p.y - q.y))
        rail_clearances.append(nearest)
    if min(rail_clearances) < 4500.0:
        raise RuntimeError("Settlement reached test railway")
    report["checks"]["settlement"] = {"count": len(generated2), "seed": 8128, "hash": hash1,
        "deterministic": True, "minimum_center_to_rail_sample_cm": min(rail_clearances),
        "report": get(settlement,"last_report")}

    if not u.EditorLoadingAndSavingUtils.save_packages([world.get_package()], False):
        raise RuntimeError("Could not save Province_Ashwood test package")
    report["status"] = "passed_requires_reload_and_rendered_review"
except Exception as exc:
    report["status"] = "failed"
    report["error"] = str(exc)
    (SAVED / "HoeBlueprintControllerTest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_BP_CONTROLLER_TEST " + json.dumps(report, ensure_ascii=False))
    raise
(SAVED / "HoeBlueprintControllerTest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_BP_CONTROLLER_TEST " + json.dumps(report, ensure_ascii=False))
print(json.dumps(report, ensure_ascii=False))
