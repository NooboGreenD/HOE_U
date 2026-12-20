#!/usr/bin/env python3
"""Measure current terrain beneath/above the eastern railway; read-only."""
import json
import math
import sys
from collections import Counter
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != east.MAP:
        raise RuntimeError("Open Province_West before engineering inspection")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before engineering inspection")
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    networks = [a for a in actors.get_all_level_actors() if isinstance(a, u.HoeRailNetwork)
                and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Expected the verified 188-record railway")
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    prefixes = ("EastFill_TrestleBatch_", "EastFill_Tunnel_", "EastFill_Portal_")
    load = [d.get_editor_property("guid") for d in descs
            if str(d.get_editor_property("label")).startswith(prefixes)]
    u.WorldPartitionBlueprintLibrary.load_actors(load)
    current = actors.get_all_level_actors()
    heights = east.Heights(east.find_land())
    batches = [a for a in current if a.get_actor_label().startswith("EastFill_TrestleBatch_")
               and a.actor_has_tag("HoeEastFill")]
    rows = []
    for batch in batches:
        for component in batch.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent):
            for index in range(component.get_instance_count()):
                t = component.get_instance_transform(index, True)
                q = xyz(t.translation)
                rows.append({"batch": batch.get_actor_label(), "component": component.get_name(),
                             "index": index, "rail": q,
                             "rotation": [t.rotation.rotator().pitch, t.rotation.rotator().yaw, t.rotation.rotator().roll]})
    ground = heights.sample([(r["rail"][0], r["rail"][1]) for r in rows])
    for r, z in zip(rows, ground):
        r["ground_z"] = z
        r["clearance_m"] = (r["rail"][2] - z) / 100.0
    counts = Counter("stone_candidate" if r["clearance_m"] >= 18.0 else
                     "timber" if r["clearance_m"] > 0.0 else "buried_or_invalid" for r in rows)
    plan = json.loads((SAVED / "HoeEastFillReady.json").read_text(encoding="utf-8"))
    queries, refs = [], []
    for line in plan["lines"]:
        if line["role"] not in ("main", "platform", "turnaround"):
            continue
        for i, p in enumerate(line["points"]):
            queries.append((p[0], p[1]))
            refs.append((line["section"], i, p[2]))
    samples = heights.sample(queries)
    line_depths = {}
    for (section, index, rail_z), ground_z in zip(refs, samples):
        line_depths.setdefault(section, []).append((index, (rail_z - ground_z) / 100.0))
    thresholds = [12.0, 15.0, 18.0, 24.0, 30.0]
    tunnel_counts = {str(t): sum(1 for values in line_depths.values() for _, depth in values if depth <= -t)
                     for t in thresholds}
    deepest = sorted(({"section": section, "index": index, "depth_m": -depth}
                      for section, values in line_depths.items() for index, depth in values), reverse=True,
                     key=lambda r: r["depth_m"])[:40]
    report = {"status": "measured_read_only", "network_records": 188,
              "trestle_instances": len(rows), "trestle_batches": len(batches),
              "trestle_classification": dict(counts),
              "tunnel_depth_sample_counts": tunnel_counts, "deepest_current_samples": deepest,
              "stone_candidates": [r for r in rows if r["clearance_m"] >= 18.0]}
    (SAVED / "HoeRailEngineeringMeasurements.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "network_records", "trestle_instances", "trestle_batches",
                     "trestle_classification", "tunnel_depth_sample_counts")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
