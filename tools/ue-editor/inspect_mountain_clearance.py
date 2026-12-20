#!/usr/bin/env python3
"""Read-only local clearance audit for all three mountain switchbacks."""
import importlib
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east
import mountain_approach
importlib.reload(east)
importlib.reload(mountain_approach)


def main():
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    codes = ("EF_E01B", "EF_E02B", "EF_E03B")
    u.WorldPartitionBlueprintLibrary.load_actors([
        d.get_editor_property("guid") for d in descs
        if any(str(d.get_editor_property("label")).startswith(code + "_") for code in codes)])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    land = east.find_land()
    sampler = east.Heights(land)
    report = []
    for code in codes:
        p = east.restore(next(r for r in source["plans"] if r["code"] == code))
        station = next(a for a in actors if isinstance(a, u.HoeStationHub)
                       and str(a.get_editor_property("station_title")) == p.title)
        dock = u.MathLibrary.transform_location(station.get_actor_transform(), u.Vector(-2000, 545, 0))
        route = mountain_approach.design(p, dock.z, sampler.get)
        c, s = math.cos(p.angle), math.sin(p.angle)
        nearby = []
        for a in actors:
            label = a.get_actor_label()
            if not label.startswith(code + "_") or not isinstance(a, u.StaticMeshActor):
                continue
            pos = a.get_actor_location()
            dx, dy = (pos.x - p.origin[0]) / 100.0, (pos.y - p.origin[1]) / 100.0
            lu, lv = dx * c + dy * s, p.flip * (-dx * s + dy * c)
            distance = min(east.st.segment_distance((lu, lv), [(q[0], q[1]), (r[0], r[1])])
                           for q, r in zip(route["points"], route["points"][1:]))
            if distance <= 12.0:
                nearby.append({"actor": label, "local_m": [lu, lv], "distance_m": distance,
                               "actor_z_cm": pos.z, "ground_cm": sampler.get(pos.x, pos.y)})
        report.append({"code": code, "nearby": sorted(nearby, key=lambda r: r["distance_m"])})
    (SAVED / "HoeMountainClearance.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_MOUNTAIN_CLEARANCE " + json.dumps(
        {r["code"]: len(r["nearby"]) for r in report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
