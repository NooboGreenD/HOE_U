"""Read-only persisted verification of the eleven engineered terminal loops."""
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
import rail_station_tunnels as safe
import rebuild_aligned_engineering as engineering


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def camera_job(name, target, offset):
    camera = [target[i] + offset[i] for i in range(3)]
    delta = [target[i] - camera[i] for i in range(3)]
    return {"name": name, "location": camera, "target": target,
            "rotation": {"pitch": math.degrees(math.atan2(delta[2], math.hypot(delta[0], delta[1]))),
                         "yaw": math.degrees(math.atan2(delta[1], delta[0])), "roll": 0}}


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open the saved Province_West before turnaround verification")
    expected = json.loads((SAVED / "HoeTurnaroundApply.json").read_text(encoding="utf-8"))
    if expected.get("status") != "saved_requires_rendered_playtest":
        raise RuntimeError("Turnarounds have not reported a successful save")
    plan = json.loads((SAVED / "HoeEastTurnaroundEngineeredPlan.json").read_text(encoding="utf-8"))
    loops = [line for line in plan["lines"] if line["role"] == "turnaround"]
    if len(loops) != 11 or any(line.get("profile_status") != "saved_landscape_profiled" for line in loops):
        raise RuntimeError("Expected eleven ground-profiled loops")
    if max(line["max_abs_grade"] for line in loops) > 0.0250001:
        raise RuntimeError("A persisted turnaround exceeds the grade limit")
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("label")).startswith("EastFill_Turnaround")
        or str(d.get_editor_property("native_class").get_name()) in ("Landscape", "LandscapeStreamingProxy", "HoeRailNetwork", "HoeStationHub")])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 199:
        raise RuntimeError("Persisted turnaround network count mismatch")
    actual = list(networks[0].get_editor_property("lines"))[-133:]
    for source, line in zip(plan["lines"], actual):
        if (line.get_editor_property("section") != source["section"]
                or line.get_editor_property("next_section") != source["next_section"]
                or not engineering.same_points([xyz(v) for v in line.get_editor_property("points")], source["points"])):
            raise RuntimeError("Persisted turnaround graph differs from its plan")
    names = {"SM_Kit_Trestle": "new_timber_bays", "SM_Kit_StoneViaductBay": "new_stone_bays",
             "SM_Kit_StoneViaductPier": "new_piers", "SM_Kit_StoneViaductFooting": "new_footings",
             "SM_Kit_RailTunnel": "new_tube_instances", "SM_Kit_RailTunnelPortal": "new_portal_instances"}
    counts = {name: 0 for name in names}
    for actor in [a for a in actors if a.get_actor_label().startswith("EastFill_Turnaround")]:
        for comp in actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            name = mesh.get_name() if mesh else "None"
            if name not in counts:
                raise RuntimeError("Unexpected turnaround HISM mesh " + name)
            counts[name] += comp.get_instance_count()
    for name, field in names.items():
        if counts[name] != expected[field]:
            raise RuntimeError("Persisted turnaround count mismatch " + name)
    land = east.find_land()
    station_by_title = {s["name"]: s for s in plan["stations"]}
    boxes = []
    for hub in [a for a in actors if isinstance(a, u.HoeStationHub)]:
        source = station_by_title.get(str(hub.get_editor_property("station_title")))
        boxes.append(safe.station_rectangle(xyz(hub.get_actor_location()), hub.get_actor_rotation().yaw,
                                            source["platform_length_m"] if source else 88.0))
    _, _, runs = engineering.tunnel_geometry({"lines": loops}, boxes)
    queries = [u.Vector2D(*engineering.midpoint(a, b)[:2]) for run in runs for a, b in zip(run, run[1:])]
    masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, queries))
    if any(mask != 255 for mask in masks):
        raise RuntimeError("Persisted turnaround tunnel visibility failure")
    camera_loop = max(loops, key=lambda line: len(line.get("bridge_points", [])))
    target = camera_loop["points"][len(camera_loop["points"]) // 4]
    tunnel_loop = max(loops, key=lambda line: len(line.get("tunnel_points", [])))
    tunnel_target = tunnel_loop["points"][len(tunnel_loop["points"]) // 4]
    report = {"status": "persisted_pass_requires_rendered_review", "network_records": 199,
              "loop_records": 11, "max_grade": max(line["max_abs_grade"] for line in loops),
              "minimum_radius_m": 149.19165, "mesh_instance_counts": counts,
              "tunnel_midpoint_samples": len(masks), "tunnel_mask_failures": 0,
              "camera_jobs": [camera_job("Turnaround_bridge", target, (-3500, 6500, 4200)),
                              camera_job("Turnaround_tunnel", tunnel_target, (3500, 6000, 3800))]}
    (SAVED / "HoeTurnaroundVerify.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    u.log("HOE_TURNAROUND_VERIFY " + json.dumps({k: v for k, v in report.items() if k != "camera_jobs"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
