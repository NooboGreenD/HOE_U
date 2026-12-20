#!/usr/bin/env python3
"""Measure actual protected foundations against the saved mountain route; read-only."""
import json
import math
import sys
from pathlib import Path
import unreal as u

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path[:0] = [str(here), str(root / "tools/world")]
import build_east_settlements as east
import mountain_approach

source = json.loads((root / "HOE/Saved/HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
rows = []
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
codes = ("EF_E01B", "EF_E02B", "EF_E03B")
load = [d.get_editor_property("guid") for d in descs if any(str(d.get_editor_property("label")).startswith(c + "_") for c in codes)]
u.WorldPartitionBlueprintLibrary.load_actors(load)
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
land = east.find_land()
for row in source["plans"]:
    if row["code"] not in codes:
        continue
    p = east.restore(row)
    route = row["engineering"]["approach"]
    dock = next(a for a in actors if isinstance(a, u.HoeStationHub) and str(a.get_editor_property("station_title")) == p.title)
    dock_z = u.MathLibrary.transform_location(dock.get_actor_transform(), u.Vector(-2000, 545, 0)).z
    for a in actors:
        label = a.get_actor_label()
        if not isinstance(a, u.StaticMeshActor) or not label.startswith(p.code + "_"):
            continue
        if "CanonicalLogRamp" in label:
            continue
        if any(label.startswith(p.code + "_" + kind + "_")
               for kind in ("StationStair", "MountainPath", "Retaining", "Palisade", "LogRamp")):
            continue
        component = a.get_component_by_class(u.StaticMeshComponent)
        mesh = component.get_editor_property("static_mesh") if component else None
        if mesh and "Stump" in mesh.get_name():
            continue
        pos = a.get_actor_location()
        dx, dy = (pos.x - p.origin[0]) / 100, (pos.y - p.origin[1]) / 100
        c, s = math.cos(p.angle), math.sin(p.angle)
        uv = (dx * c + dy * s, p.flip * (-dx * s + dy * c))
        nearest = min(east.st.segment_distance(uv, [a[:2], b[:2]])
                      for a, b in zip(route["points"], route["points"][1:]))
        height = east.Heights(land).get(pos.x, pos.y)
        rows.append({"code": p.code, "label": label, "world": [pos.x, pos.y, pos.z], "local_uv": uv,
                     "ground_z": height, "actor_z": pos.z, "route_distance_m": nearest,
                     "mesh": mesh.get_path_name() if mesh else None})
out = root / "HOE/Saved/HoeMountainFoundationDiagnostic.json"
out.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"count": len(rows), "report": str(out)}, ensure_ascii=False))
