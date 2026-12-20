"""Read-only production-state inspection for the Cradle eastern fill."""
import json
import math
import os
import sys
import unreal

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "world"))
import cradle_sketch as cs

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
by_label = {a.get_actor_label(): a for a in actors}
report = {"world": unreal.EditorLevelLibrary.get_editor_world().get_path_name(), "loaded_actor_count": len(actors)}

networks = []
for a in actors:
    if not isinstance(a, unreal.HoeRailNetwork):
        continue
    lines = []
    for line in a.get_editor_property("lines"):
        points = line.get_editor_property("points")
        lines.append({
            "title": line.get_editor_property("title"),
            "section": line.get_editor_property("section"),
            "next_section": line.get_editor_property("next_section"),
            "point_count": len(points),
            "points": [[p.x, p.y, p.z] for p in points],
        })
    networks.append({"label": a.get_actor_label(), "path": a.get_path_name(), "lines": lines})
report["rail_networks"] = networks

hubs = []
for a in actors:
    if not isinstance(a, unreal.HoeStationHub):
        continue
    loc = a.get_actor_location()
    rot = a.get_actor_rotation()
    dock = a.get_dock_location() if hasattr(a, "get_dock_location") else None
    hubs.append({
        "label": a.get_actor_label(), "path": a.get_path_name(),
        "title": a.get_editor_property("station_title"),
        "home": a.get_editor_property("home_station"),
        "location": [loc.x, loc.y, loc.z],
        "rotation": [rot.roll, rot.pitch, rot.yaw],
        "dock": [dock.x, dock.y, dock.z] if dock else None,
        "platform": a.get_editor_property("platform_model"),
        "canopy": a.get_editor_property("canopy_mesh"),
    })
report["station_hubs"] = hubs

report["landscapes"] = []
for a in actors:
    if isinstance(a, unreal.LandscapeProxy):
        loc = a.get_actor_location()
        scale = a.get_actor_scale3d()
        report["landscapes"].append({"label": a.get_actor_label(), "path": a.get_path_name(), "location": [loc.x, loc.y, loc.z], "scale": [scale.x, scale.y, scale.z]})

report["owned_loaded"] = {}
for a in actors:
    for tag in a.tags:
        text = str(tag)
        if text.startswith("HoeCradle") or text.startswith("HoeEast"):
            report["owned_loaded"].setdefault(text, []).append({"label": a.get_actor_label(), "class": a.get_class().get_name(), "path": a.get_path_name()})

sketch = cs.Sketch()
land = by_label.get("Landscape_Cradle_Unified")
with open(os.path.join(ROOT, "docs", "assets", "maps", "provinces", "cradle_rail_network.json"), encoding="utf-8") as handle:
    registry = json.load(handle)
points, refs = [], []
for station in registry["stations"]:
    refs.append(("station", station["name"], station["pt"]))
    points.append(cs.Sketch.to_ue(4 * station["pt"][0], 4 * station["pt"][1]))
for route in registry["lines"]:
    if route["kind"] == "sea":
        continue
    for pt in route["pts"]:
        refs.append(("route", route["id"], pt))
        points.append(cs.Sketch.to_ue(4 * pt[0], 4 * pt[1]))
heights = unreal.HoeWorldBuilderLibrary.sample_saved_landscape(land, [unreal.Vector2D(*p) for p in points]) if land else [float("nan")] * len(points)
samples = []
for (kind, name, ref), (x, y), z in zip(refs, points, heights):
    cx, cy = 4 * ref[0], 4 * ref[1]
    i = max(0, min(sketch.gw - 1, round((x - sketch.x0) / cs.STEP)))
    j = max(0, min(sketch.gh - 1, round((y - sketch.y0) / cs.STEP)))
    samples.append({"kind": kind, "name": name, "ref04": ref, "ue_xy": [x, y], "province": sketch.province_at(cx, cy), "ground_z": z if math.isfinite(z) else None, "coast_cells": sketch.coast[j * sketch.gw + i]})
report["reference_samples"] = samples
path = os.path.join(ROOT, "HOE", "Saved", "HoeEastFillInspection.json")
with open(path, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
unreal.log("HOE_EAST_FILL_INSPECTION " + path)
