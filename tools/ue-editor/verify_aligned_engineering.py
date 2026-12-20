"""Read-only persisted verification of aligned station branches and review cameras."""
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


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open the saved Province_West before aligned verification")
    expected = json.loads((SAVED / "HoeAlignedEngineering.json").read_text(encoding="utf-8"))
    if expected.get("status") != "saved_requires_rendered_playtest":
        raise RuntimeError("Aligned engineering has not reported a successful save")
    plan = json.loads((SAVED / "HoeEastEngineeredPlan.json").read_text(encoding="utf-8"))
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("label")).startswith(("EastFill_Tunnel_", "EastFill_Portal_", "EastFill_TrestleBatch_",
            "EastFill_StoneViaductBatch_", "EastFill_Aligned"))
        or str(d.get_editor_property("native_class").get_name()) in ("Landscape", "LandscapeStreamingProxy", "HoeRailNetwork", "HoeStationHub")])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Persisted aligned network count mismatch")
    actual = list(networks[0].get_editor_property("lines"))[-122:]
    for source, line in zip(plan["lines"], actual):
        points = [xyz(v) for v in line.get_editor_property("points")]
        if line.get_editor_property("section") != source["section"] or not engineering.same_points(points, source["points"]):
            raise RuntimeError("Persisted rail geometry differs from the aligned plan")
    names = {"SM_Kit_Trestle": "new_timber_bays", "SM_Kit_StoneViaductBay": "new_stone_bays",
             "SM_Kit_StoneViaductPier": "new_piers", "SM_Kit_StoneViaductFooting": "new_footings",
             "SM_Kit_RailTunnel": "new_tube_instances", "SM_Kit_RailTunnelPortal": "new_portal_instances"}
    counts = {name: 0 for name in names}
    old_decks, aligned_decks = set(), set()
    for actor in actors:
        label = actor.get_actor_label()
        if not label.startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_", "EastFill_Aligned")):
            continue
        for comp in actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            name = mesh.get_name() if mesh else "None"
            rows = [comp.get_instance_transform(i, True).translation for i in range(comp.get_instance_count())]
            keys = {tuple(round(v, 1) for v in xyz(p)) for p in rows}
            if name in ("SM_Kit_Trestle", "SM_Kit_StoneViaductBay"):
                (aligned_decks if label.startswith("EastFill_Aligned") else old_decks).update(keys)
            if label.startswith("EastFill_Aligned"):
                if name not in counts:
                    raise RuntimeError("Unexpected aligned mesh " + name)
                counts[name] += len(rows)
    for name, field in names.items():
        if counts[name] != expected[field]:
            raise RuntimeError("Persisted aligned count mismatch %s: %d != %d" % (name, counts[name], expected[field]))
    if old_decks & aligned_decks:
        raise RuntimeError("Old and aligned deck instances overlap")
    land = east.find_land()
    station_by_title = {s["name"]: s for s in plan["stations"]}
    boxes = []
    for hub in [a for a in actors if isinstance(a, u.HoeStationHub)]:
        source = station_by_title.get(str(hub.get_editor_property("station_title")))
        boxes.append(safe.station_rectangle(xyz(hub.get_actor_location()), hub.get_actor_rotation().yaw,
                                            source["platform_length_m"] if source else 88.0))
    _, _, retained_runs = engineering.tunnel_geometry(plan, boxes)
    station_queries = []
    for rect in boxes:
        for x in range(int(rect[2]) + 600, 601, 2000):
            for y in (-250.0, 0.0, 545.0):
                station_queries.append(safe.from_local(float(x), y, 0.0, rect)[:2])
    masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, [u.Vector2D(*p) for p in station_queries]))
    if any(mask != 0 for mask in masks):
        raise RuntimeError("Persisted station visibility mask failure")
    tunnel_queries = [u.Vector2D(*engineering.midpoint(a, b)[:2]) for run in retained_runs for a, b in zip(run, run[1:])]
    tunnel_masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, tunnel_queries))
    if any(mask != 255 for mask in tunnel_masks):
        raise RuntimeError("Persisted aligned tunnel visibility mask failure")
    cameras = []
    for title, offset in (("Житоград", (-17000, 9000, 7500)), ("Новопашня", (-21000, 11000, 9500))):
        hub = next(a for a in actors if isinstance(a, u.HoeStationHub) and str(a.get_editor_property("station_title")) == title)
        transform = hub.get_actor_transform()
        camera = xyz(u.MathLibrary.transform_location(transform, u.Vector(*offset)))
        target = xyz(hub.get_actor_location())
        delta = [target[i] - camera[i] for i in range(3)]
        cameras.append({"name": "Aligned_" + ("Zhitograd" if title == "Житоград" else "Novopashnya"),
            "location": camera, "target": target,
            "rotation": {"pitch": math.degrees(math.atan2(delta[2], math.hypot(delta[0], delta[1]))),
                         "yaw": math.degrees(math.atan2(delta[1], delta[0])), "roll": 0}})
    report = {"status": "persisted_pass_requires_rendered_review", "network_records": 188,
              "aligned_mesh_counts": counts, "old_aligned_deck_overlaps": 0,
              "station_visibility_samples": len(masks), "station_visibility_failures": 0,
              "tunnel_midpoint_samples": len(tunnel_masks), "tunnel_mask_failures": 0, "camera_jobs": cameras}
    (SAVED / "HoeAlignedEngineeringVerify.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    u.log("HOE_ALIGNED_VERIFY " + json.dumps({k: v for k, v in report.items() if k != "camera_jobs"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
