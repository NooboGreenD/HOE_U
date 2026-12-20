#!/usr/bin/env python3
"""Measure real station streets and destinations before removing the bad stair routes."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east

if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Stop PIE before access inspection")
source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
rows = {p["code"]: p for p in source["plans"]}
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if any(str(d.get_editor_property("label")).startswith(code + "_") for code in ("EF_E01B", "EF_E02B", "EF_E03B"))])
heights = east.Heights(east.find_land())
result = []
for code in ("EF_E01B", "EF_E02B", "EF_E03B"):
    p = east.restore(rows[code])
    station = next(a for a in actors.get_all_level_actors() if isinstance(a, u.HoeStationHub)
                   and str(a.get_editor_property("station_title")) == p.title)
    dock = u.MathLibrary.transform_location(station.get_actor_transform(), u.Vector(-2000, 545, 0))
    points = {"station_dock": (p.origin[0], p.origin[1]), "street_entry": p.to_ue(-20, 34),
              "cross_street": p.to_ue(-20, 21.5), "old_lower_stub": p.to_ue(-22.5, 108)}
    for kind, u0, v0, yaw in p.items:
        if kind in ("LogRamp", "Cabin", "OpenShed", "SignalBox", "Lookout", "Barrack", "TollBooth"):
            points["%s_%.1f_%.1f" % (kind, u0, v0)] = p.to_ue(u0, v0)
    samples = heights.sample(list(points.values()))
    result.append({"code": code, "title": p.title, "dock_z": dock.z,
                   "points": [{"name": name, "xy": list(xy), "ground_z": z,
                               "relative_to_dock_m": (z - dock.z) / 100.0}
                              for (name, xy), z in zip(points.items(), samples)]})
(SAVED / "HoeStationAccessMeasurements.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_STATION_ACCESS_MEASURED " + json.dumps(result, ensure_ascii=False))
