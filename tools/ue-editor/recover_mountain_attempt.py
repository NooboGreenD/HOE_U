#!/usr/bin/env python3
"""Discard only the unsaved failed mountain-shaping attempt and audit its rail datum.

The preceding script saved a recovery point before touching terrain. Reload that
exact production level; do not save or compile any dirty diagnostic package.
"""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east  # noqa: E402


def xyz(q):
    return [float(q.x), float(q.y), float(q.z)]


def main():
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    worlds = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    if worlds.get_game_world():
        raise RuntimeError("Stop PIE before recovering the failed terrain attempt")
    world = worlds.get_editor_world()
    if not world or world.get_path_name().split(".")[0] != east.MAP:
        raise RuntimeError("Open the saved production Province_West recovery point first")
    if not levels.load_level(east.MAP):
        raise RuntimeError("Could not reload the saved mountain recovery point")
    world = worlds.get_editor_world()
    if not world or world.get_path_name().split(".")[0] != east.MAP:
        raise RuntimeError("Wrong world after recovery reload")
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    land = east.find_land()
    heights = east.Heights(land)
    desc_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = desc_value[1] if isinstance(desc_value, tuple) else desc_value
    wanted = [d.get_editor_property("guid") for d in descs
              if str(d.get_editor_property("native_class").get_name()) in ("HoeRailNetwork", "HoeStationHub")]
    u.WorldPartitionBlueprintLibrary.load_actors(wanted)
    current = actors.get_all_level_actors()
    network = next((a for a in current if isinstance(a, u.HoeRailNetwork)
                    and a.get_actor_label() == "RailNetwork_West"), None)
    if network is None or len(network.get_editor_property("lines")) != 188:
        raise RuntimeError("188-record railway not restored")
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    rows = {r["code"]: r for r in source["plans"]}
    stations = {str(a.get_editor_property("station_title")): a for a in current if isinstance(a, u.HoeStationHub)}
    result = {"status": "saved_recovery_reloaded", "rail_records": 188, "mountain_path_actors": 0, "plans": []}
    for code in ("EF_E01B", "EF_E02B", "EF_E03B"):
        p = east.restore(rows[code])
        dock = u.MathLibrary.transform_location(stations[p.title].get_actor_transform(), u.Vector(-2000, 545, 0))
        rail_samples = []
        for rail in network.get_editor_property("lines"):
            if "обратно" in str(rail.get_editor_property("title")).lower():
                continue
            points = [u.MathLibrary.transform_location(network.get_actor_transform(), q)
                      for q in rail.get_editor_property("points")]
            if not points or min(math.hypot(q.x - dock.x, q.y - dock.y) for q in points) > 50:
                continue
            local = [q for q in points if math.hypot(q.x - dock.x, q.y - dock.y) <= 180000]
            ground = heights.sample([(q.x, q.y) for q in local])
            rail_samples += [{"world": xyz(q), "ground_z": z, "rail_ground_delta_cm": q.z - z,
                              "distance_to_dock_m": math.hypot(q.x - dock.x, q.y - dock.y) / 100}
                             for q, z in zip(local, ground)]
        local_track_xy = [p.to_ue(-25 + k * 5, -5.45) for k in range(11)]
        local_track_z = heights.sample(local_track_xy)
        stale = [a.get_actor_label() for a in actors.get_all_level_actors()
                 if a.get_actor_label().startswith(code + "_MountainPath_")]
        result["mountain_path_actors"] += len(stale)
        result["plans"].append({"code": code, "dock_z": dock.z,
                                "local_track_ground_delta_cm": [z - dock.z for z in local_track_z],
                                "rail_samples": rail_samples, "stale_paths": stale})
    (SAVED / "HoeMountainRecoveryInspection.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_MOUNTAIN_RECOVERY " + json.dumps({"status": result["status"], "rail_records": 188,
          "mountain_path_actors": result["mountain_path_actors"]}))


if __name__ == "__main__":
    main()
