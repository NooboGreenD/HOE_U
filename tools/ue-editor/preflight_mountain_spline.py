#!/usr/bin/env python3
"""Measure the three new mountain splines without changing the editor scene."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east
import mountain_spline
import importlib
mountain_spline = importlib.reload(mountain_spline)


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != east.MAP:
        raise RuntimeError("Open Province_West before mountain-spline preflight")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before mountain-spline preflight")
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    stations = {str(a.get_editor_property("station_title")): a
                for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
                if isinstance(a, u.HoeStationHub)}
    heights = east.Heights(east.find_land())
    reports = []
    for code in mountain_spline.CONTROLS:
        row = next(r for r in source["plans"] if r["code"] == code)
        p = east.restore(row)
        if p.title not in stations:
            raise RuntimeError("Missing loaded station " + p.title)
        dock = u.MathLibrary.transform_location(stations[p.title].get_actor_transform(), u.Vector(-2000, 545, 0))
        route = mountain_spline.design(p, heights.get)
        turns = [{"kind": q["kind"], "turn_degrees": q["turn_degrees"], "at": [q["u"], q["v"], q["z"]]}
                 for q in route["platforms"]]
        reports.append({"code": code, "dock_z": dock.z, "length_m": route["length_m"],
                        "delta_cm": route["delta_cm"], "max_grade": route["max_grade"],
                        "max_flight_rise_cm": route["max_flight_rise_cm"],
                        "segments": len(route["segments"]), "tunnel_segments": route["tunnel_segments"],
                        "cobble_segments": route["cobble_segments"], "stair_segments": route["stair_segments"],
                        "landings": route["landings"], "chambers": route["chambers"], "turns": turns,
                        "top_ground_clearance_cm": route["top"][2] - heights.get(*p.to_ue(*route["top"][:2])),
                        "bottom_ground_clearance_cm": route["bottom"][2] - heights.get(*p.to_ue(*route["bottom"][:2]))})
    result = {"status": "measured_no_changes", "plans": reports}
    (SAVED / "HoeMountainSplinePreflight.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
