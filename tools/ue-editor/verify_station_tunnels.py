"""Reload Province_West and verify persisted station-safe railway engineering."""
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
import importlib
importlib.reload(safe)

OUTPUT = SAVED / "HoeStationTunnelVerify.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def midpoint(a, b):
    return [(a[i] + b[i]) * 0.5 for i in range(3)]


def main():
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    levels.load_level(fill.MAP)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Province_West did not reload")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("PIE must be stopped")
    prefixes = ("EastFill_Tunnel_", "EastFill_Portal_")
    desc_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = desc_value[1] if isinstance(desc_value, tuple) else desc_value
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
                                                 if str(d.get_editor_property("label")).startswith(prefixes)
                                                 or str(d.get_editor_property("native_class").get_name())
                                                 in ("Landscape", "LandscapeStreamingProxy")])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    by_label = {}
    for actor in actors:
        if actor.get_actor_label().startswith(prefixes):
            by_label.setdefault(actor.get_actor_label(), []).append(actor)
    duplicate_labels = [label for label, rows in by_label.items() if len(rows) != 1]
    if duplicate_labels:
        raise RuntimeError("Duplicate engineering labels: " + repr(duplicate_labels[:12]))
    networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Persisted network is not the verified 188 records")
    plan = json.loads((SAVED / "HoeEastFillReady.json").read_text(encoding="utf-8"))
    actual_lines = networks[0].get_editor_property("lines")
    for source, line in zip(plan["lines"], actual_lines[-len(plan["lines"]):]):
        if line.get_editor_property("section") != source["section"]:
            raise RuntimeError("Rail section changed")
        if any(math.dist(xyz(v), p) > 0.01 for v, p in zip(line.get_editor_property("points"), source["points"])):
            raise RuntimeError("Rail points changed")
    station_by_title = {s["name"]: s for s in plan["stations"]}
    station_rows = []
    rectangles = []
    for hub in [a for a in actors if isinstance(a, u.HoeStationHub)]:
        title = str(hub.get_editor_property("station_title"))
        length = station_by_title.get(title, {}).get("platform_length_m", 88.0)
        rect = safe.station_rectangle(xyz(hub.get_actor_location()), hub.get_actor_rotation().yaw, length)
        rectangles.append({"title": title, "rect": rect})
        station_rows.append({"title": title, "rect": rect, "platform_length_m": length})
    if len(station_rows) != 43:
        raise RuntimeError("Expected 43 protected stations")
    groups = []
    tube_index = 0
    for line in plan["lines"]:
        if line["role"] not in ("main", "platform", "turnaround"):
            continue
        points = line["points"]
        for run_id, group in enumerate(fill.tunnel_runs(line)):
            first, last = max(0, group[0] - 1), min(len(points) - 1, group[-1] + 1)
            original = points[first:last + 1]
            old_tubes = []
            for i in range(first, last):
                length = math.dist(points[i], points[i + 1])
                if length < 100.0:
                    continue
                count = max(1, math.ceil(length / 4000.0))
                old_tubes.extend("EastFill_Tunnel_%04d" % (tube_index + k) for k in range(count))
                tube_index += count
            retained = safe.outside_runs(original, [row["rect"] for row in rectangles])
            affected = len(retained) != 1 or any(math.dist(p, q) > 0.01 for p, q in zip(original, retained[0]))
            expected = []
            expected_portals = []
            if affected:
                missing = [label for label in old_tubes if label in by_label]
                if missing:
                    raise RuntimeError("Superseded tubes survived reload: " + repr(missing[:12]))
                for end in (0, 1):
                    label = "EastFill_Portal_%d_%02d_%d" % (line["section"], run_id, end)
                    if label in by_label:
                        raise RuntimeError("Superseded portal survived reload: " + label)
                for sub, run in enumerate(retained):
                    for end in (0, 1):
                        expected_portals.append("EastFill_Portal_%d_%02d_%d_%d" % (line["section"], run_id, sub, end))
                    for i, (p, q) in enumerate(zip(run, run[1:])):
                        n = max(1, math.ceil(math.dist(p, q) / 4000.0))
                        for k in range(n):
                            expected.append("EastFill_Tunnel_StationSafe_%03d_%02d_%02d_%02d_%02d" % (
                                line["section"], run_id, sub, i, k))
            else:
                expected = old_tubes
                expected_portals = ["EastFill_Portal_%d_%02d_%d" % (line["section"], run_id, end) for end in (0, 1)]
            missing = [label for label in expected + expected_portals if label not in by_label]
            if missing:
                raise RuntimeError("Persisted engineering actors missing: " + repr(missing[:12]))
            groups.append({"original": original, "retained": retained, "affected": affected})
    retained_runs = [run for g in groups for run in (g["retained"] if g["affected"] else [g["original"]])]
    station_queries = []
    for row in station_rows:
        length = row["platform_length_m"] * 100.0
        for x in range(-int(length) + 600, 601, 2000):
            for y in (-250.0, 0.0, 545.0):
                station_queries.append(safe.from_local(float(x), y, 0.0, row["rect"])[:2])
    land = east.find_land()
    station_masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(
        land, [u.Vector2D(*p) for p in station_queries]))
    station_failures = [{"point": p, "mask": m} for p, m in zip(station_queries, station_masks) if m != 0]
    tunnel_queries = [u.Vector2D(*midpoint(a, b)[:2]) for run in retained_runs for a, b in zip(run, run[1:])]
    tunnel_masks = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, tunnel_queries))
    tunnel_failures = [{"point": [q.x, q.y], "mask": m} for q, m in zip(tunnel_queries, tunnel_masks) if m != 255]
    report = {
        "status": "persisted_pass" if not station_failures and not tunnel_failures else "persisted_failed",
        "network_records": 188,
        "stations": len(station_rows),
        "tunnel_actors": len([a for a in actors if a.get_actor_label().startswith("EastFill_Tunnel_")]),
        "portal_actors": len([a for a in actors if a.get_actor_label().startswith("EastFill_Portal_")]),
        "station_visibility_samples": len(station_queries),
        "station_visibility_failures": station_failures,
        "retained_tunnel_midpoint_samples": len(tunnel_queries),
        "retained_tunnel_mask_failures": tunnel_failures,
        "duplicate_labels": duplicate_labels,
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    if report["status"] != "persisted_pass":
        raise RuntimeError("Persisted station tunnel verification failed")


if __name__ == "__main__":
    main()
