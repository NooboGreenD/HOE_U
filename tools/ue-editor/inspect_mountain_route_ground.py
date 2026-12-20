#!/usr/bin/env python3
"""Compare saved mountain stair paths with the actual current landscape; read-only."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east


def main():
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before terrain inspection")
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    heights = east.Heights(east.find_land())
    result = []
    for code in repair_codes():
        p = east.restore(next(r for r in source["plans"] if r["code"] == code))
        points = p.engineering["approach"]["points"]
        samples_out = []
        for a, b in zip(points, points[1:]):
            for t in (0.0, 0.5):
                q = tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
                x, y = p.to_ue(*q[:2])
                samples_out.append((q, x, y))
        q = points[-1]
        x, y = p.to_ue(*q[:2])
        samples_out.append((q, x, y))
        ground = heights.sample([(x, y) for q, x, y in samples_out])
        samples = [{"local": q, "world": [x, y, q[2]], "ground_z": z, "route_minus_ground_cm": q[2] - z}
                   for (q, x, y), z in zip(samples_out, ground)]
        actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
        paths = [{"label": a.get_actor_label(),
                  "instances": sum(c.get_instance_count() for c in a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent))}
                 for a in actors if a.get_actor_label().startswith(code + "_MountainPath_")]
        result.append({"code": code, "path_actor_count": len(paths),
                       "path_instance_count": sum(a["instances"] for a in paths), "path_actors": paths,
                       "max_buried_cm": max(0.0, -min(s["route_minus_ground_cm"] for s in samples[1:])),
                       "max_floating_cm": max(0.0, max(s["route_minus_ground_cm"] for s in samples)),
                       "bottom_clearance_cm": samples[-1]["route_minus_ground_cm"], "samples": samples})
    (SAVED / "HoeMountainRouteGround.json").write_text(json.dumps({"plans": result}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps([{k: r[k] for k in ("code", "path_actor_count", "max_buried_cm", "max_floating_cm")} for r in result], ensure_ascii=False))


def repair_codes():
    return ("EF_E01B", "EF_E02B", "EF_E03B")


if __name__ == "__main__":
    main()
