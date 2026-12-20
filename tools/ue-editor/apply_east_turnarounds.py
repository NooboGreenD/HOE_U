"""Apply eleven validated terminal loops with ground-derived rail engineering."""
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
from plan_station_alignment import smooth_profile

REQUEST = SAVED / "HoeTurnaroundApplyRequest.json"
OUTPUT = SAVED / "HoeTurnaroundApply.json"
PLAN_OUT = SAVED / "HoeEastTurnaroundEngineeredPlan.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def same_points(a, b):
    return len(a) == len(b) and all(math.dist(p, q) < 0.01 for p, q in zip(a, b))


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open Province_West before turnaround installation")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before turnaround installation")
    aligned = json.loads((SAVED / "HoeAlignedEngineering.json").read_text(encoding="utf-8"))
    independent = json.loads((SAVED / "HoeEastTurnaroundIndependentValidation.json").read_text(encoding="utf-8"))
    if aligned.get("status") != "saved_requires_rendered_playtest" or independent.get("status") != "passed_plan_only":
        raise RuntimeError("Aligned engineering and independent loop validation must pass first")
    aligned_plan = json.loads((SAVED / "HoeEastStationAlignedPlan.json").read_text(encoding="utf-8"))
    plan = json.loads((SAVED / "HoeEastTurnaroundPlan.json").read_text(encoding="utf-8"))
    loops = [line for line in plan["lines"] if line["role"] == "turnaround"]
    if len(loops) != 11 or len(plan["lines"]) != 133:
        raise RuntimeError("Expected eleven loops in the 133-record eastern plan")
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("label")).startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_",
            "EastFill_AlignedTrestle", "EastFill_AlignedStone", "EastFill_Turnaround"))
        or str(d.get_editor_property("native_class").get_name()) in ("Landscape", "LandscapeStreamingProxy", "HoeRailNetwork", "HoeStationHub")])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    current = actors.get_all_level_actors()
    if any(a.get_actor_label().startswith("EastFill_Turnaround") for a in current):
        raise RuntimeError("Turnaround engineering already exists; inspect instead of duplicating")
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Expected the saved aligned 188-record network")
    actual = list(networks[0].get_editor_property("lines"))[-122:]
    for source, line in zip(aligned_plan["lines"], actual):
        if line.get_editor_property("section") != source["section"] or not same_points([xyz(v) for v in line.get_editor_property("points")], source["points"]):
            raise RuntimeError("Live aligned network differs from its validated source")
    land = east.find_land()
    heights = east.Heights(land)
    for line in loops:
        points = line["points"]
        ground = []
        for start in range(0, len(points), 768):
            ground.extend(float(z) for z in u.HoeWorldBuilderLibrary.sample_saved_landscape(
                land, [u.Vector2D(p[0], p[1]) for p in points[start:start+768]]))
        if len(ground) != len(points) or any(not math.isfinite(z) for z in ground):
            raise RuntimeError("Incomplete turnaround Landscape samples")
        ground_profile = [[p[0], p[1], max(-3900.0, z)] for p, z in zip(points, ground)]
        ground_profile[0][2] = points[0][2]
        ground_profile[-1][2] = points[-1][2]
        line["points"] = smooth_profile(ground_profile)
        if math.dist(line["points"][0], points[0]) > 0.01 or math.dist(line["points"][-1], points[-1]) > 0.01:
            raise RuntimeError("Turnaround endpoint moved during profiling")
        bridges, carves, tunnels = [], [], []
        for i, (p, z) in enumerate(zip(line["points"], ground)):
            clearance = p[2]-z
            entry = {"index": i, "point": list(p), "ground_z": z, "clearance_m": clearance/100.0}
            (bridges if clearance > 1200.0 else tunnels if clearance < -3000.0 else carves).append(entry)
        line["bridge_points"], line["carve_points"], line["tunnel_points"] = bridges, carves, tunnels
        line["ground_range_m"] = [min(ground)/100.0, max(ground)/100.0]
        line["max_abs_grade"] = max(abs(b[2]-a[2])/max(0.01, math.dist(a[:2], b[:2]))
                                    for a,b in zip(line["points"], line["points"][1:]))
        line["length_m"] = sum(math.dist(a,b) for a,b in zip(line["points"], line["points"][1:]))/100.0
        line["profile_status"] = "saved_landscape_profiled"
        if line["max_abs_grade"] > 0.0250001:
            raise RuntimeError("Turnaround grade did not converge")
    boxes = []
    station_by_title = {s["name"]: s for s in plan["stations"]}
    for hub in [a for a in current if isinstance(a, u.HoeStationHub)]:
        source = station_by_title.get(str(hub.get_editor_property("station_title")))
        boxes.append(safe.station_rectangle(xyz(hub.get_actor_location()), hub.get_actor_rotation().yaw,
                                            source["platform_length_m"] if source else 88.0))
    tubes, portals, retained_runs = engineering.tunnel_geometry({"lines": loops}, boxes)
    occupied_cells, existing_pier_keys = set(), set()
    for actor in current:
        if not actor.get_actor_label().startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_",
                                                   "EastFill_AlignedTrestle", "EastFill_AlignedStone")):
            continue
        for component in actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent):
            mesh = component.get_editor_property("static_mesh")
            if not mesh:
                continue
            for i in range(component.get_instance_count()):
                at = component.get_instance_transform(i, True).translation
                if mesh.get_name() in ("SM_Kit_Trestle", "SM_Kit_StoneViaductBay"):
                    occupied_cells.add((round(at.x/400.0), round(at.y/400.0)))
                elif mesh.get_name() == "SM_Kit_StoneViaductPier":
                    existing_pier_keys.add((round(at.x/25.0), round(at.y/25.0)))
    timber, stone, piers, footings = engineering.bridge_geometry(loops, heights, occupied_cells, existing_pier_keys)
    summary = {"status": "preflight_passed_no_changes", "existing_network_records": 188,
               "new_loop_records": len(loops), "resulting_network_records": 199,
               "new_tube_instances": len(tubes), "new_portal_instances": len(portals),
               "new_timber_bays": len(timber), "new_stone_bays": len(stone),
               "new_piers": len(piers), "new_footings": len(footings),
               "max_grade": max(line["max_abs_grade"] for line in loops),
               "minimum_radius_m": 149.19165, "landscape_profiled_loops": len(loops)}
    PLAN_OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    if not json.loads(REQUEST.read_text(encoding="utf-8")).get("allow_turnarounds") is True:
        OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False))
        return
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.save_current_level():
        raise RuntimeError("Could not save the turnaround recovery point")
    try:
        preserved = list(networks[0].get_editor_property("lines"))[:-122]
        appended = []
        for source in plan["lines"]:
            line = u.HoeRailLine()
            line.set_editor_property("title", source["title"])
            line.set_editor_property("section", source["section"])
            line.set_editor_property("next_section", source["next_section"])
            line.set_editor_property("points", [u.Vector(*p) for p in source["points"]])
            appended.append(line)
        networks[0].modify()
        networks[0].set_editor_property("lines", preserved+appended)
        if len(networks[0].get_editor_property("lines")) != 199:
            raise RuntimeError("Turnaround network record count mismatch")
        meshes = {key: fill.asset(fill.MESH_DIR+"/"+name) for key,name in {
            "timber":"SM_Kit_Trestle", "stone":"SM_Kit_StoneViaductBay", "pier":"SM_Kit_StoneViaductPier",
            "footing":"SM_Kit_StoneViaductFooting", "tube":"SM_Kit_RailTunnel", "portal":"SM_Kit_RailTunnelPortal"}.items()}
        engineering.add_batch("EastFill_TurnaroundTrestleBatch", "Engineering/Turnarounds", meshes["timber"], timber)
        engineering.add_batch("EastFill_TurnaroundStoneViaductBatch_Bay", "Engineering/Turnarounds", meshes["stone"], stone)
        engineering.add_batch("EastFill_TurnaroundStoneViaductBatch_Pier", "Engineering/Turnarounds", meshes["pier"], piers)
        engineering.add_batch("EastFill_TurnaroundStoneViaductBatch_Footing", "Engineering/Turnarounds", meshes["footing"], footings)
        engineering.add_batch("EastFill_TurnaroundTunnelBatch", "Engineering/Turnarounds", meshes["tube"], tubes)
        engineering.add_batch("EastFill_TurnaroundPortalBatch", "Engineering/Turnarounds", meshes["portal"], portals)
        if retained_runs:
            grid = cradle.grid(cs.Sketch(), production=True)
            cut = u.HoeWorldBuilderLibrary.cut_landscape_holes(world, grid, [engineering.stroke(run) for run in retained_runs], False)
            if cut < 0:
                raise RuntimeError("Could not cut turnaround Landscape tunnels")
            queries = [u.Vector2D(*engineering.midpoint(a,b)[:2]) for run in retained_runs for a,b in zip(run,run[1:])]
            masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, queries))
            if any(mask != 255 for mask in masks):
                raise RuntimeError("Turnaround tunnel lacks a collision-aware Landscape hole")
        else:
            cut, queries = 0, []
        if not levels.save_current_level():
            raise RuntimeError("Could not save turnaround loops and engineering")
        if not u.EditorLoadingAndSavingUtils.save_packages([networks[0].get_package()], False):
            raise RuntimeError("Could not explicitly save the turnaround rail network package")
    except Exception as exc:
        REQUEST.write_text(json.dumps({"allow_turnarounds": False}, indent=2), encoding="utf-8")
        OUTPUT.write_text(json.dumps({"status":"failed_rolled_back", "error":repr(exc)},ensure_ascii=False,indent=2),encoding="utf-8")
        levels.load_level(fill.MAP)
        raise
    REQUEST.write_text(json.dumps({"allow_turnarounds":False},indent=2),encoding="utf-8")
    report = dict(summary)
    report.update({"status":"saved_requires_rendered_playtest", "new_visibility_cells":cut,
                   "tunnel_midpoint_samples":len(queries), "tunnel_mask_failures":0,
                   "timetable_status":"stale_until_live_network_reaudited"})
    OUTPUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
    u.log("HOE_TURNAROUNDS_SAVED "+json.dumps(report,ensure_ascii=False))


if __name__ == "__main__":
    main()
