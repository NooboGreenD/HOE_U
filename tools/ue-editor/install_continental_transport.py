#!/usr/bin/env python3
"""Install the reviewed eastern timetable, ticket desks and long station platforms."""
import hashlib
import json
import math
import shutil
import sys
from collections import Counter
from pathlib import Path

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE)]
import build_continental_rolling_stock as rolling  # noqa: E402
import build_kit_meshes as kit  # noqa: E402

MAP = "/Game/HOE/Maps/Province_West"
TAG = "HoeContinentalTransport"
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()


def component(actor, name):
    return next((c for c in actor.get_components_by_class(u.ActorComponent) if c.get_name() == name), None)


def main():
    if not world or world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open Province_West before installing continental transport")
    rolling.build()
    kit.build_map_material("MapEast")
    source = SAVED / "HoeContinentalTimetable.json"
    timetable = json.loads(source.read_text(encoding="utf-8"))
    if timetable.get("status") != "passed" or timetable.get("network_line_count", 0) < 188 or len(timetable.get("routes", [])) != 8:
        raise RuntimeError("The checked eight-service timetable is required")
    destination = ROOT / "HOE/Content/HOE/World/ContinentalTimetable.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)

    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("native_class").get_name()) in
        ("HoeRailNetwork", "HoeStationHub", "HoeE09RailPilot", "HoeTicketOffice", "HoeContinentalDispatcher")])
    current = actors.get_all_level_actors()
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != timetable["network_line_count"]:
        raise RuntimeError("The live network and checked timetable record counts differ")
    live_lines = []
    for index, line in enumerate(networks[0].get_editor_property("lines")):
        points = [(float(p.x), float(p.y), float(p.z)) for p in line.get_editor_property("points")]
        live_lines.append({"index": index, "title": str(line.get_editor_property("title")),
                           "section": line.get_editor_property("section"),
                           "next": line.get_editor_property("next_section"), "points": points,
                           "length_cm": sum(math.dist(a, b) for a, b in zip(points, points[1:]))})
    fingerprint = hashlib.sha256(json.dumps(live_lines, ensure_ascii=False, sort_keys=True,
                                            separators=(",", ":")).encode("utf-8")).hexdigest()
    if not timetable.get("network_fingerprint") or fingerprint != timetable["network_fingerprint"]:
        raise RuntimeError("The live rail geometry differs from the checked timetable; re-audit it")
    pilots = [a for a in current if isinstance(a, u.HoeE09RailPilot)]
    if len(pilots) != 1:
        raise RuntimeError("The existing E09 test pilot is missing")
    pilot = pilots[0]
    pilot.set_editor_property("enabled", False)
    # Include every stop of the E09 ring, not only the three hubs retained by
    # its old test pilot. Four additional E09 stations join the 28 new stops.
    stop_titles = {stop["title"] for route in timetable["routes"] for stop in route["stops"]}
    hubs = [a for a in current if isinstance(a, u.HoeStationHub)
            and (a.get_actor_label().startswith("EastFill_Station_")
                 or str(a.get_editor_property("station_title")) in stop_titles)]
    hubs = list({a.get_actor_label(): a for a in hubs}.values())
    missing = sorted(stop_titles - {str(a.get_editor_property("station_title")) for a in hubs})
    if len(hubs) != 32 or missing:
        raise RuntimeError("Expected 32 scheduled continental stops, got %d; missing %s" % (len(hubs), missing))

    old_dispatchers = [a for a in current if isinstance(a, u.HoeContinentalDispatcher)]
    if len(old_dispatchers) > 1:
        raise RuntimeError("Duplicate continental dispatchers")
    dispatch = old_dispatchers[0] if old_dispatchers else actors.spawn_actor_from_class(u.HoeContinentalDispatcher, u.Vector(0, 0, 0))
    if not dispatch:
        raise RuntimeError("Cannot spawn continental dispatcher")
    dispatch.set_actor_label("Continental_Dispatch")
    dispatch.set_editor_property("rail_network", networks[0])
    dispatch.set_editor_property("timetable_file", "HOE/World/ContinentalTimetable.json")
    dispatch.set_folder_path("East/Transport")

    extended = []
    tickets = []
    for hub in sorted(hubs, key=lambda a: a.get_actor_label()):
        label = hub.get_actor_label()
        parts = label.split("_")
        is_main = len(parts) >= 4 and parts[0] == "EastFill" and parts[2].isdigit() and int(parts[2]) % 2 == 0
        if is_main:
            length = 27500.0
            for name in ("PlatformFloor", "LowerStep", "UpperStep"):
                box = component(hub, name)
                if not isinstance(box, u.BoxComponent):
                    raise RuntimeError("Missing station collision box " + label + "/" + name)
                old = box.get_box_extent()
                box.set_box_extent(u.Vector(length * 0.5, old.y, old.z), update_overlaps=False)
                rel = box.get_relative_location()
                box.set_relative_location(u.Vector(-6000.0, rel.y, rel.z), sweep=False, teleport=False)
            view = component(hub, "PlatformView")
            mesh = view.get_static_mesh() if isinstance(view, u.StaticMeshComponent) else None
            if not mesh:
                hub.set_actor_transform(hub.get_actor_transform(), sweep=False, teleport=False)
                view = component(hub, "PlatformView")
                mesh = view.get_static_mesh() if isinstance(view, u.StaticMeshComponent) else None
            if not mesh:
                raise RuntimeError("Missing platform view for " + label)
            bounds = mesh.get_bounding_box()
            lo, hi = bounds.get_editor_property("min"), bounds.get_editor_property("max")
            ratio = length / (hi.x - lo.x)
            view.set_relative_scale3d(u.Vector(ratio, 1.0, 1.0))
            view.set_relative_location(u.Vector(-19750.0 - lo.x * ratio, 0.0, 0.0), sweep=False, teleport=False)
            extended.append(label)

        ticket_label = "TicketOffice_" + label
        existing = [a for a in actors.get_all_level_actors() if a.get_actor_label() == ticket_label]
        if len(existing) > 1 or (existing and not isinstance(existing[0], u.HoeTicketOffice)):
            raise RuntimeError("Invalid existing ticket desk " + ticket_label)
        desk = existing[0] if existing else actors.spawn_actor_from_class(u.HoeTicketOffice, u.Vector(0, 0, 0))
        if not desk:
            raise RuntimeError("Cannot spawn ticket desk for " + label)
        desk.set_actor_label(ticket_label)
        desk.set_editor_property("station_title", hub.get_editor_property("station_title"))
        desk.set_editor_property("tags", [TAG])
        desk.set_folder_path("East/Transport/TicketOffices")
        if not existing:
            desk.attach_to_actor(hub, "", u.AttachmentRule.KEEP_WORLD, u.AttachmentRule.KEEP_WORLD, u.AttachmentRule.KEEP_WORLD, False)
            desk.set_actor_relative_location(u.Vector(-1050.0, 65.0, 110.0), sweep=False, teleport=False)
            desk.set_actor_relative_rotation(u.Rotator(0, 0, 0), sweep=False, teleport=False)
        material = u.EditorAssetLibrary.load_asset("/Game/HOE/Art/Kit/Materials/M_Kit_MapEast")
        if not material:
            raise RuntimeError("The continent-map material was not created")
        desk.set_editor_property("map_material", material)
        sheet = component(desk, "ContinentMap")
        if sheet:
            sheet.set_material(0, material)
        tickets.append(ticket_label)

    if not levels.save_current_level():
        raise RuntimeError("Could not save installed continental transport")
    current = actors.get_all_level_actors()
    issues = []
    for title in tickets:
        found = [a for a in current if a.get_actor_label() == title]
        if len(found) != 1 or found[0].get_editor_property("station_title") == "":
            issues.append("missing or invalid " + title)
    report = {
        "status": "editor_installed" if not issues else "failed",
        "world": world.get_path_name(),
        "rolling_stock_meshes": 8,
        "routes": len(timetable["routes"]),
        "ticket_offices": len(tickets),
        "main_platforms_extended": len(extended),
        "extended_platforms": extended,
        "dispatcher": dispatch.get_actor_label(),
        "legacy_e09_pilot_enabled": pilot.get_editor_property("enabled"),
        "timetable_content_path": "/Game/HOE/World/ContinentalTimetable.json",
        "issues": issues,
        "runtime_status": "not_playtested",
    }
    (SAVED / "HoeContinentalTransportInstall.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_CONTINENTAL_TRANSPORT_INSTALLED " + json.dumps({k: report[k] for k in ("status", "routes", "ticket_offices", "main_platforms_extended")}, ensure_ascii=False))
    if issues:
        raise RuntimeError("Continental transport installation failed")


if __name__ == "__main__":
    main()
