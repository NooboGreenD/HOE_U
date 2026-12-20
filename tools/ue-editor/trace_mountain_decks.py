#!/usr/bin/env python3
"""Compare collision on a stair centerline against the previously tested edge line."""
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
plan = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
row = next(r for r in plan["plans"] if r["code"] == "EF_E01B")
angle, flip, origin = row["angle"], row["flip"], row["origin"]
c, s = math.cos(angle), math.sin(angle)
def to_world(u0, v):
    v *= flip
    return u.Vector(origin[0] + 100 * (u0 * c - v * s), origin[1] + 100 * (u0 * s + v * c), 0)
server = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
world = u.find_object(None, server.get_path_name().replace("UEDPIE_0_", "UEDPIE_1_", 1))
result = []
for v in (45.5, 51.0):
    for u0 in (-22.5, -15.75, -9.0, 18.0):
        xy = to_world(u0, v)
        trace = u.SystemLibrary.line_trace_multi(world, u.Vector(xy.x, xy.y, 62000), u.Vector(xy.x, xy.y, 59800),
                                                u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, True)
        if isinstance(trace, tuple) and len(trace) == 2 and isinstance(trace[0], bool):
            trace = trace[1]
        hits = []
        for hit in trace or []:
            h = hit.to_tuple()
            actor = next((obj for obj in h if isinstance(obj, u.Actor)), None)
            hits.append({"actor": actor.get_actor_label() if actor else None, "z": h[4].z})
        result.append({"u": u0, "v": v, "hits": hits})
(SAVED / "HoeMountainDeckTrace.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_MOUNTAIN_DECK_TRACE saved")
