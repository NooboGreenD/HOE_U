"""Persist the already-built aligned Landscape holes; never rebuild rail meshes."""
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
import rebuild_aligned_engineering as engineering

REQUEST = SAVED / "HoeAlignedLandscapeSaveRequest.json"
OUTPUT = SAVED / "HoeAlignedLandscapeSave.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open saved Province_West before Landscape persistence repair")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before Landscape persistence repair")
    report = json.loads((SAVED / "HoeAlignedEngineering.json").read_text(encoding="utf-8"))
    if report.get("status") != "saved_requires_rendered_playtest":
        raise RuntimeError("Aligned engineering must be saved first")
    old = json.loads((SAVED / "HoeEastFillReady.json").read_text(encoding="utf-8"))
    plan = json.loads((SAVED / "HoeEastEngineeredPlan.json").read_text(encoding="utf-8"))
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("native_class").get_name()) in
        ("Landscape", "LandscapeStreamingProxy", "HoeRailNetwork", "HoeStationHub")])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Unexpected aligned network")
    land = east.find_land()
    family = list(u.HoeWorldBuilderLibrary.landscape_family(land))
    station_by_title = {s["name"]: s for s in plan["stations"]}
    boxes = []
    box_titles = []
    for hub in [a for a in actors if isinstance(a, u.HoeStationHub)]:
        title = str(hub.get_editor_property("station_title"))
        source = station_by_title.get(title)
        boxes.append(safe.station_rectangle(xyz(hub.get_actor_location()), hub.get_actor_rotation().yaw,
                                            source["platform_length_m"] if source else 88.0))
        box_titles.append(title)
    _, _, retained = engineering.tunnel_geometry(plan, boxes)
    old_runs = []
    for line in old["lines"]:
        points = line["points"]
        for group in fill.tunnel_runs(line):
            first, last = max(0, group[0] - 1), min(len(points) - 1, group[-1] + 1)
            old_runs.append(points[first:last + 1])
    station_queries = []
    station_query_refs = []
    for rect, title in zip(boxes, box_titles):
        for x in range(int(rect[2]) + 600, 601, 2000):
            for y in (-250.0, 0.0, 545.0):
                point = safe.from_local(float(x), y, 0.0, rect)[:2]
                station_queries.append(point)
                station_query_refs.append({"station": title, "local": [float(x), y], "world": point})
    tunnel_points = [engineering.midpoint(a, b)[:2] for run in retained for a, b in zip(run, run[1:])]
    tunnel_queries = [u.Vector2D(*p) for p in tunnel_points]
    before_station = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(
        land, [u.Vector2D(*p) for p in station_queries]))
    before_tunnel = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, tunnel_queries))
    failed_station_refs = []
    for ref, mask in zip(station_query_refs, before_station):
        if mask == 0:
            continue
        nearest = min(range(len(tunnel_points)), key=lambda i: math.dist(ref["world"], tunnel_points[i]))
        failed_station_refs.append(dict(ref, mask=mask, nearest_tunnel_midpoint=tunnel_points[nearest],
                                       nearest_tunnel_distance_cm=math.dist(ref["world"], tunnel_points[nearest])))
    summary = {"status": "preflight_passed_no_changes", "landscape_packages": len(family),
               "station_samples": len(before_station), "station_failures_before": sum(v != 0 for v in before_station),
               "tunnel_samples": len(before_tunnel), "tunnel_failures_before": sum(v != 255 for v in before_tunnel),
               "retained_tunnel_runs": len(retained), "failed_station_points": failed_station_refs,
               "failed_tunnel_points": [{"world": list(p), "mask": mask}
                                        for p, mask in zip(tunnel_points, before_tunnel) if mask != 255]}
    if not REQUEST.exists() or json.loads(REQUEST.read_text(encoding="utf-8")).get("allow_save") is not True:
        OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False))
        return
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.save_current_level():
        raise RuntimeError("Could not save Landscape repair recovery point")
    try:
        grid = cradle.grid(cs.Sketch(), production=True)
        failed_points = [p for p, mask in zip(station_queries, before_station) if mask != 0]
        restore_vertices = [[grid.origin.x + round((p[0] - grid.origin.x) / grid.quad_cm) * grid.quad_cm,
                             grid.origin.y + round((p[1] - grid.origin.y) / grid.quad_cm) * grid.quad_cm, 0.0]
                            for p in failed_points]
        restore_strokes = [engineering.stroke([p], half=1.0) for p in restore_vertices]
        restored = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, restore_strokes, True)
        cut = 0
        if restored < 0:
            raise RuntimeError("Could not restore the six station visibility locations")
        station_masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(
            land, [u.Vector2D(*p) for p in station_queries]))
        tunnel_masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, tunnel_queries))
        if any(v != 0 for v in station_masks) or any(v != 255 for v in tunnel_masks):
            detail = {"restore_vertices": restore_vertices,
                      "station_failures_after": [{"ref": ref, "mask": mask} for ref, mask in zip(station_query_refs, station_masks) if mask != 0],
                      "tunnel_failures_after": [{"world": list(p), "mask": mask} for p, mask in zip(tunnel_points, tunnel_masks) if mask != 255]}
            raise RuntimeError("Aligned visibility is still invalid in the live editor: " + json.dumps(detail, ensure_ascii=False))
        if not levels.save_current_level():
            raise RuntimeError("Could not save aligned Landscape repair")
        if not u.EditorLoadingAndSavingUtils.save_packages([a.get_package() for a in family], False):
            raise RuntimeError("Could not explicitly save aligned Landscape packages")
    except Exception as exc:
        REQUEST.write_text(json.dumps({"allow_save": False}, indent=2), encoding="utf-8")
        OUTPUT.write_text(json.dumps({"status": "failed_rolled_back", "error": repr(exc)}, indent=2), encoding="utf-8")
        levels.load_level(fill.MAP)
        raise
    REQUEST.write_text(json.dumps({"allow_save": False}, indent=2), encoding="utf-8")
    summary.update({"status": "saved_requires_reload_verification", "restored_visibility_cells": restored,
                    "new_visibility_cells": cut, "station_failures_after": 0, "tunnel_failures_after": 0})
    OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    u.log("HOE_ALIGNED_LANDSCAPE_SAVE " + json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
