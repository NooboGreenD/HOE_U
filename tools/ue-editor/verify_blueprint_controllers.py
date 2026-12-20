#!/usr/bin/env python3
"""Read-only persistence checks for HoeBPT objects after reopening Province_Ashwood."""
import json
import math
from pathlib import Path
import unreal as u


def camel_name(name):
    head, *tail = name.split("_")
    return head + "".join(part[:1].upper() + part[1:] for part in tail)


def get(actor, name):
    try:
        return actor.get_editor_property(name)
    except Exception:
        return actor.get_editor_property(camel_name(name))


saved = Path(__file__).resolve().parents[2] / "HOE/Saved"
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
by_label = {a.get_actor_label(): a for a in actors}
issues = []
rail = by_label.get("HoeBPT_Rail")
station = by_label.get("HoeBPT_Station")
settlement = by_label.get("HoeBPT_Settlement")
network = by_label.get("HoeBPT_Network")
if not all((rail, station, settlement, network)):
    issues.append("one or more controllers are missing after reload")
    dock_error = None
else:
    lines = network.get_editor_property("lines")
    if len(lines) != 1 or len(lines[0].get_editor_property("points")) < 100:
        issues.append("saved rail line is incomplete or duplicated")
    hub = get(station, "managed_station")
    if hub is None:
        issues.append("station link did not persist")
        dock_error = None
    else:
        spline = get(rail, "rail_spline")
        expected = spline.get_location_at_distance_along_spline(spline.get_spline_length() * 0.2, u.SplineCoordinateSpace.WORLD)
        dock = hub.get_actor_transform().transform_location(u.Vector(-2000, 545, 0))
        dock_error = math.dist((expected.x, expected.y, expected.z), (dock.x, dock.y, dock.z))
        if dock_error > 0.01:
            issues.append("station dock moved after reload")
    generated = get(settlement, "generated_actors")
    if len(generated) != 10 or any(a is None for a in generated):
        issues.append("settlement actor links did not persist")
    tagged = [a for a in actors if a.actor_has_tag("HoeSettlementGenerated")]
    if len(tagged) != 10:
        issues.append("saved settlement contains duplicates or missing buildings")
    if any(bool(a.is_spatially_loaded) for a in (rail, station, settlement, *generated)):
        issues.append("controller loading modes are inconsistent")
report = {"status": "persisted_pass_requires_rendered_review" if not issues else "failed",
          "world": world.get_path_name(), "rail_records": len(network.get_editor_property("lines")) if network else 0,
          "station_dock_error_cm": dock_error,
          "settlement_buildings": len(get(settlement, "generated_actors")) if settlement else 0,
          "issues": issues, "editor_tool_test": "runtime gameplay is outside this controller test"}
(saved / "HoeBlueprintControllerVerify.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_BP_CONTROLLER_RELOAD " + json.dumps(report, ensure_ascii=False))
print(json.dumps(report, ensure_ascii=False))
if issues:
    raise RuntimeError("Persisted controller verification failed")
