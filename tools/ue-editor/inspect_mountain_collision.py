#!/usr/bin/env python3
"""Read-only collision traces around a stuck mountain-route player in client PIE."""
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"

def point(v):
    return [v.x, v.y, v.z]

def hits(world, start, end, ignored):
    rows = []
    result = u.SystemLibrary.line_trace_multi(world, start, end, u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                              False, ignored, u.DrawDebugTrace.NONE, True)
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], bool):
        result = result[1]
    for hit in result or []:
        h = hit.to_tuple()
        actor = next((obj for obj in h if isinstance(obj, u.Actor)), None)
        component = next((obj for obj in h if isinstance(obj, u.PrimitiveComponent)), None)
        rows.append({"actor": actor.get_actor_label() if actor else None,
                     "actor_path": actor.get_path_name() if actor else None,
                     "class": actor.get_class().get_name() if actor else None,
                     "component": component.get_name() if component else None,
                     "location": point(h[4]), "normal": point(h[5])})
    return rows

result = {}
try:
    server_world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
    world = u.find_object(None, server_world.get_path_name().replace("UEDPIE_0_", "UEDPIE_1_", 1)) if server_world else None
    if world is None:
        world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    pawn = None
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    latest = max(SAVED.glob("HoeMountainWalk_EF_*.json"), key=lambda p: p.stat().st_mtime)
    code = latest.stem[len("HoeMountainWalk_"):].replace("_reverse", "")
    row = next(r for r in source["plans"] if r["code"] == code)
    walk = json.loads(latest.read_text(encoding="utf-8"))
    q = row["engineering"]["approach"]["points"][walk["waypoints_reached"] + 1]
    angle, flip, origin = row["angle"], row["flip"], row["origin"]
    v = q[1] * flip
    target = u.Vector(origin[0] + 100 * (q[0] * math.cos(angle) - v * math.sin(angle)),
                      origin[1] + 100 * (q[0] * math.sin(angle) + v * math.cos(angle)), q[2])
    loc = u.Vector(*walk["actual_end_cm"])
    d = u.Vector(target.x - loc.x, target.y - loc.y, 0)
    length = math.hypot(d.x, d.y)
    direction = u.Vector(d.x / length, d.y / length, 0)
    result["pawn"] = point(loc)
    result["target"] = point(target)
    result["horizontal_distance"] = length
    result["forward"] = []
    for height in (15, 55, 95, 150, 200):
        start = u.Vector(loc.x, loc.y, loc.z + height)
        result["forward"].append({"height": height, "hits": hits(world, start, start + direction * 500, [])})
    sweep = u.SystemLibrary.capsule_trace_single(world, loc, u.Vector(target.x, target.y, loc.z), 35.0, 90.0,
                                                  u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, True)
    hit = sweep[1] if isinstance(sweep, tuple) else sweep
    h = hit.to_tuple()
    actor = next((obj for obj in h if isinstance(obj, u.Actor)), None)
    component = next((obj for obj in h if isinstance(obj, u.PrimitiveComponent)), None)
    result["capsule_sweep"] = {"actor": actor.get_actor_label() if actor else None,
                               "component": component.get_name() if component else None,
                               "hit": [point(v) for v in h if isinstance(v, u.Vector)]} if hit is not None else None
    result["floor"] = []
    for distance in (-50, 0, 50, 100, 150, 200, 300):
        xy = u.Vector(loc.x + direction.x * distance, loc.y + direction.y * distance, loc.z + 400)
        result["floor"].append({"distance": distance, "hits": hits(world, xy, u.Vector(xy.x, xy.y, loc.z - 300), [])})
    (SAVED / "HoeMountainCollision.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_MOUNTAIN_COLLISION saved")
except Exception as exc:
    result["error"] = repr(exc)
    (SAVED / "HoeMountainCollision.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log_error("HOE_MOUNTAIN_COLLISION " + repr(exc))
