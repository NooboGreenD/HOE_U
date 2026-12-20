#!/usr/bin/env python3
"""Read-only geometry, floor-collision and landscape-visibility audit of mountain routes."""
import json
import math
from pathlib import Path
import sys
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Audit requires Province_West editor world without PIE")
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    land = east.find_land()
    reports = []
    for row in source["plans"]:
        if row["code"] not in ("EF_E01B", "EF_E02B", "EF_E03B"):
            continue
        p = east.restore(row)
        route = row["engineering"]["approach"]
        mask_points, mask_refs = [], []
        floor_checks = []
        for i, segment in enumerate(route["segments"]):
            if segment["mode"] == "tunnel":
                q = segment["a"]
                mask_points.append(u.Vector2D(*p.to_ue(*q[:2])))
                mask_refs.append({"segment": i, "point": "a"})
        values = list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, mask_points))
        runs = []
        current = []
        for segment in route["segments"] + [None]:
            if segment is not None and segment["mode"] == "tunnel":
                current.append(segment["index"])
            elif current:
                vals = [values[j] for j, ref in enumerate(mask_refs) if ref["segment"] in current]
                runs.append({"segments": current, "mask_samples": vals, "cut_samples": sum(v == 255 for v in vals)})
                current = []
        # Floor traces use the authored route elevation, never move a pawn.
        for i, q in enumerate(route["points"]):
            x, y = p.to_ue(*q[:2])
            start, end = u.Vector(x, y, q[2] + 85.0), u.Vector(x, y, q[2] - 85.0)
            hit = u.SystemLibrary.line_trace_single(world, start, end, u.TraceTypeQuery.ECC_VISIBILITY,
                                                    False, [], u.DrawDebugTrace.NONE, True)
            if not hit:
                floor_checks.append({"point": i, "z": q[2], "hit": False})
            else:
                parts = hit.to_dict()
                location = parts["impact_point"]
                actor = parts["hit_actor"]
                floor_checks.append({"point": i, "z": q[2], "hit": True,
                    "impact_z": location.z, "offset_cm": location.z - q[2],
                    "actor": actor.get_actor_label() if actor else None})
        reports.append({"code": row["code"], "route_mode": route["mode"], "width_m": route["deck_width_m"],
            "tunnel_runs": runs, "missing_floor_points": [q for q in floor_checks if not q["hit"]],
            "floor_offset_range_cm": [min((q["offset_cm"] for q in floor_checks if q["hit"]), default=None),
                                      max((q["offset_cm"] for q in floor_checks if q["hit"]), default=None)],
            "floor_checks": floor_checks})
    report = {"status": "measured_read_only", "plans": reports}
    (SAVED / "HoeMountainSplineAudit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "plans": [{"code": p["code"], "tunnel_runs": p["tunnel_runs"],
        "missing_floor_count": len(p["missing_floor_points"]), "floor_offset_range_cm": p["floor_offset_range_cm"]}
        for p in reports]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
