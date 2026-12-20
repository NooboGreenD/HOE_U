#!/usr/bin/env python3
"""Read-only E07 terrace measurements from the saved landscape and loaded actors."""
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE" / "Saved"
plans = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))["plans"]
land = next(a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
            if a.get_actor_label() == "Landscape_Cradle_Unified")
actors = list(u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors())
report = {}
for row in plans:
    if row["code"] not in ("EF_E07A", "EF_E07B"):
        continue
    c, s, flip = math.cos(row["angle"]), math.sin(row["angle"]), row["flip"]
    def ue(uv):
        a, b = uv
        b *= flip
        return row["origin"][0] + 100 * (a * c - b * s), row["origin"][1] + 100 * (a * s + b * c)
    coords = [ue((u0, v)) for u0 in (-104, -52, -22.5, 0, 52, 104) for v in (-12, 0, 8, 16, 24, 32, 40, 48, 54, 62, 70, 82, 100)]
    heights = u.HoeWorldBuilderLibrary.sample_saved_landscape(land, [u.Vector2D(x, y) for x, y in coords])
    section = []
    i = 0
    for u0 in (-104, -52, -22.5, 0, 52, 104):
        for v in (-12, 0, 8, 16, 24, 32, 40, 48, 54, 62, 70, 82, 100):
            section.append({"u": u0, "v": v, "z": float(heights[i])})
            i += 1
    objects = []
    for a in actors:
        label = a.get_actor_label()
        if not label.startswith(row["code"] + "_"):
            continue
        if not any(q in label for q in ("Retaining", "StationStair", "Vokzal", "Barn")):
            continue
        origin, extent = a.get_actor_bounds(False)
        loc = a.get_actor_location()
        objects.append({"label": label, "location": [loc.x, loc.y, loc.z],
                        "bounds_min": [origin.x - extent.x, origin.y - extent.y, origin.z - extent.z],
                        "bounds_max": [origin.x + extent.x, origin.y + extent.y, origin.z + extent.z],
                        "scale": [a.get_actor_scale3d().x, a.get_actor_scale3d().y, a.get_actor_scale3d().z]})
    report[row["code"]] = {"samples": section, "actors": objects}
(SAVED / "HoeEastStationTerrainInspection.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_EAST_TERRAIN_INSPECTION " + json.dumps({code: {"samples": len(data["samples"]), "actors": len(data["actors"])} for code, data in report.items()}))
