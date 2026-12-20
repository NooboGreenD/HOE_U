#!/usr/bin/env python3
"""Read-only verification of the saved eastern rail import after a map reload."""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import station_meshes as station_mesh

SAVED = ROOT / "HOE/Saved"
MAP = "/Game/HOE/Maps/Province_West"
TAG = "HoeEastFill"
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
issues = []
if world is None or world.get_path_name().split(".")[0] != MAP:
    raise RuntimeError("Province_West is not the loaded production world")
with (SAVED / "HoeEastFillInspection.json").open(encoding="utf-8") as f:
    inspection = json.load(f)
with (SAVED / "HoeEastFillReady.json").open(encoding="utf-8") as f:
    plan = json.load(f)
with (SAVED / "HoeEastFillBuild.json").open(encoding="utf-8") as f:
    build = json.load(f)


def xyz(v):
    return [v.x, v.y, v.z]


def angles(v):
    return [v.roll, v.pitch, v.yaw]


def record(line):
    return {"title": str(line.get_editor_property("title")),
            "section": line.get_editor_property("section"),
            "next_section": line.get_editor_property("next_section"),
            "points": [xyz(p) for p in line.get_editor_property("points")]}


def same_line(a, b):
    return (a["title"] == b["title"] and a["section"] == b["section"] and
            a["next_section"] == b["next_section"] and len(a["points"]) == len(b["points"]) and
            all(math.dist(p, q) <= 0.01 for p, q in zip(a["points"], b["points"])))


def close(a, b, tolerance=0.1):
    return len(a) == len(b) and all(abs(x - y) <= tolerance for x, y in zip(a, b))


# Engineering actors are spatially loaded, unlike the intentionally always-loaded hubs.
# Load their existing descriptors for inspection; never spawn or modify actors here.
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descriptors = value[1] if isinstance(value, tuple) else value
load = [d.get_editor_property("guid") for d in descriptors
        if str(d.get_editor_property("label")).startswith(("EastFill_TrestleBatch_", "EastFill_Tunnel_", "EastFill_Portal_", "EastFill_Platform_"))]
u.WorldPartitionBlueprintLibrary.load_actors(load)
current = actors.get_all_level_actors()
networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
if len(networks) != 1:
    raise RuntimeError("Expected exactly one loaded RailNetwork_West")
lines = [record(line) for line in networks[0].get_editor_property("lines")]
expected_old = inspection["rail_networks"][0]["lines"]
expected_new = plan["lines"]
if len(lines) != 188:
    issues.append("Expected 188 line records, got %d" % len(lines))
for index, (actual, expected) in enumerate(zip(lines, expected_old + expected_new)):
    if not same_line(actual, expected):
        issues.append("Line record %d differs: %s" % (index, expected["title"]))

hubs = [a for a in current if isinstance(a, u.HoeStationHub)]
by_label = {}
for hub in hubs:
    by_label.setdefault(hub.get_actor_label(), []).append(hub)
old_hubs = []
for old in inspection["station_hubs"]:
    found = by_label.get(old["label"], [])
    if len(found) != 1:
        issues.append("Old station %s is missing or duplicated" % old["label"])
        continue
    hub = found[0]
    loc, rot = xyz(hub.get_actor_location()), angles(hub.get_actor_rotation())
    actual = {"label": old["label"], "title": str(hub.get_editor_property("station_title")),
              "home": hub.get_editor_property("home_station"), "location": loc, "rotation": rot,
              "platform": str(hub.get_editor_property("platform_model")),
              "canopy": str(hub.get_editor_property("canopy_mesh"))}
    old_hubs.append(actual)
    for key in ("title", "home", "platform", "canopy"):
        if actual[key] != old[key]:
            issues.append("Old station %s changed %s" % (old["label"], key))
    for key in ("location", "rotation"):
        if not close(actual[key], old[key], 0.02):
            issues.append("Old station %s changed %s" % (old["label"], key))

new_hubs = [a for a in hubs if a.actor_has_tag(TAG) and a.get_actor_label().startswith("EastFill_Station_")]
if len(new_hubs) != 28:
    issues.append("Expected 28 new station hubs, got %d" % len(new_hubs))
station_rows = []
for hub in new_hubs:
    title = str(hub.get_editor_property("station_title"))
    matches = [s for s in plan["stations"] if s["name"] == title]
    if len(matches) != 1:
        issues.append("Unknown or duplicate new station title: " + title)
        continue
    source = matches[0]
    hx, hy = source["heading"]
    dock = source["dock"]
    expected_hub = [dock[0] + hx * 2000 + hy * 545, dock[1] + hy * 2000 - hx * 545, dock[2]]
    actual_dock = xyz(u.MathLibrary.transform_location(hub.get_actor_transform(), u.Vector(-2000, 545, 0)))
    style = plan["station_styles"][source["province"]]
    suffix = station_mesh.name(style)
    row = {"label": hub.get_actor_label(), "title": title, "province": source["province"],
           "rank": source["rank"], "section": source["section"], "hub": xyz(hub.get_actor_location()),
           "dock": actual_dock, "home": hub.get_editor_property("home_station"),
           "spatially_loaded": hub.get_editor_property("is_spatially_loaded"),
           "platform": str(hub.get_editor_property("platform_model")),
           "canopy": str(hub.get_editor_property("canopy_mesh"))}
    station_rows.append(row)
    if not close(row["hub"], expected_hub) or not close(actual_dock, dock):
        issues.append("New station transform mismatch: " + title)
    if row["home"] or row["spatially_loaded"]:
        issues.append("New station flags mismatch: " + title)
    if row["platform"] != "SM_Kit_Platform" + suffix or row["canopy"] != "SM_Kit_Canopy" + suffix:
        issues.append("New station skin mismatch: " + title)

switches = [a for a in current if isinstance(a, u.HoeRailSwitch) and a.actor_has_tag(TAG)]
sections = sorted(a.get_editor_property("section") for a in switches)
expected_sections = sorted({s["section"] for s in plan["stations"]})
if len(switches) != 27 or sections != expected_sections:
    issues.append("Switch sections differ from the plan")
if any(a.get_editor_property("is_spatially_loaded") for a in switches):
    issues.append("A new switch is unexpectedly spatially loaded")

owned = [a for a in current if a.actor_has_tag(TAG) or a.get_actor_label().startswith("EastFill_")]
batches = [a for a in owned if a.get_actor_label().startswith("EastFill_TrestleBatch_")]
trestle_instances = sum(c.get_instance_count() for a in batches for c in a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent))
tubes = [a for a in owned if a.get_actor_label().startswith("EastFill_Tunnel_")]
portals = [a for a in owned if a.get_actor_label().startswith("EastFill_Portal_")]
for key, actual, expected in (("trestle batches", len(batches), build["trestle_batch_actors"]),
                              ("trestle instances", trestle_instances, build["trestle_instances"]),
                              ("tunnel tubes", len(tubes), build["tunnel_tube_actors"]),
                              ("tunnel portals", len(portals), build["tunnel_portal_actors"])):
    if actual != expected:
        issues.append("%s: expected %s, got %s" % (key, expected, actual))
for name in ("SM_Kit_RailTunnel", "SM_Kit_RailTunnelPortal"):
    if not u.EditorAssetLibrary.does_asset_exist("/Game/HOE/Art/Kit/Meshes/" + name):
        issues.append("Missing saved mesh " + name)

report = {"status": "passed" if not issues else "failed", "world": world.get_path_name(),
          "loaded_actor_count": len(current), "total_line_records": len(lines),
          "preserved_old_lines": len(expected_old), "verified_new_lines": len(expected_new),
          "old_station_count_verified": len(old_hubs), "new_station_count": len(new_hubs),
          "new_switch_count": len(switches), "trestle_instances": trestle_instances,
          "trestle_batch_actors": len(batches), "tunnel_tube_actors": len(tubes),
          "tunnel_portal_actors": len(portals), "owned_class_counts": dict(Counter(a.get_class().get_name() for a in owned)),
          "new_stations": sorted(station_rows, key=lambda r: r["label"]), "issues": issues,
          "runtime_status": "not_playtested", "map_dirty_check": "not_available_in_read_only_pass"}
with (SAVED / "HoeEastFillVerification.json").open("w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
u.log("HOE_EAST_FILL_VERIFIED " + json.dumps({k: report[k] for k in
      ("status", "total_line_records", "old_station_count_verified", "new_station_count", "new_switch_count",
       "trestle_instances", "trestle_batch_actors", "tunnel_tube_actors", "tunnel_portal_actors", "issues")}, ensure_ascii=False))
if issues:
    raise RuntimeError("Eastern fill verification failed: " + "; ".join(issues[:8]))
