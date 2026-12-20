"""Read-only search for small inhabited terraces near the three mountain halts."""
import json
import math
import statistics
from pathlib import Path
import sys
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split(".")[0] != east.MAP or u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Survey requires Province_West without PIE")
land = east.find_land()
source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
rows = [r for r in source["plans"] if r["code"] in ("EF_E01B", "EF_E02B", "EF_E03B")]
queries, refs = [], []
for row in rows:
    p = east.restore(row)
    for u0 in range(-280, 281, 20):
        for v in range(40, 321, 20):
            if math.hypot(u0 + 20, v - 34) < 80:
                continue
            # A compact 40 x 40 m inhabited pad, not a whole hillside or railway platform.
            for du, dv in ((-20,-20), (0,-20), (20,-20), (-20,0), (0,0), (20,0), (-20,20), (0,20), (20,20)):
                queries.append(p.to_ue(u0 + du, v + dv))
                refs.append((row["code"], u0, v))
heights = u.HoeWorldBuilderLibrary.sample_saved_landscape(land, [u.Vector2D(*q) for q in queries])
if len(heights) != len(queries) or any(not math.isfinite(z) for z in heights):
    raise RuntimeError("Terrain survey sampling failed")
by_ref = {}
for ref, z in zip(refs, heights):
    by_ref.setdefault(ref, []).append(float(z))
result = {"status": "read_only_candidate_survey", "pad_size_m": [40,40], "search_offset_limit_m": 400,
          "target_max_approach_grade": 0.25, "plans": []}
for row in rows:
    p = east.restore(row)
    station_z = float(u.HoeWorldBuilderLibrary.sample_saved_landscape(land, [u.Vector2D(*p.to_ue(-20,34))])[0])
    candidates = []
    for (code,u0,v), zs in by_ref.items():
        if code != row["code"]:
            continue
        level = statistics.median(zs)
        pad_range = max(zs)-min(zs)
        delta = level-station_z
        distance = math.dist((u0,v),(-20,34))
        straight_grade = abs(delta)/(distance*100)
        # Prefer a naturally level pad, modest station-village offset, then lower required earthworks.
        score = pad_range/100.0 + max(0, straight_grade-0.25)*30 + distance/300.0
        candidates.append({"local_center":[u0,v], "world_center":list(p.to_ue(u0,v)),
                           "level_cm":level, "station_z_cm":station_z, "delta_cm":delta,
                           "pad_range_cm":pad_range, "station_distance_m":distance,
                           "straight_grade":straight_grade, "score":score,
                           "heights_cm":zs})
    candidates.sort(key=lambda c:c["score"])
    result["plans"].append({"code":row["code"], "title":row["title"], "station_z_cm":station_z,
                            "old_terminal":row["engineering"]["approach"]["bottom"],
                            "old_delta_cm":row["engineering"]["approach"]["delta_cm"],
                            "old_length_m":row["engineering"]["approach"]["length_m"],
                            "candidates":candidates[:10]})
(SAVED / "HoeMountainVillageSurvey.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"status":result["status"], "plans":[{"code":r["code"], "best":[{k:c[k] for k in ("local_center","delta_cm","pad_range_cm","station_distance_m","straight_grade")} for c in r["candidates"][:3]]} for r in result["plans"]]}, ensure_ascii=False))
