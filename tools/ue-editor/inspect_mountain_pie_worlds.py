#!/usr/bin/env python3
"""Read-only comparison of authority and client Character movement and collision."""
import json
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
report_path = SAVED / "HoeMountainPIEWorlds.json"


def xyz(v):
    return [v.x, v.y, v.z]


def decode_hit(hit):
    row = {}
    for key in ("blocking_hit", "distance", "impact_point", "impact_normal", "location", "normal"):
        try:
            value = getattr(hit, key)
            row[key] = xyz(value) if isinstance(value, u.Vector) else value
        except Exception:
            pass
    try:
        values = hit.to_tuple()
        for index, value in enumerate(values):
            if isinstance(value, u.Vector):
                row["vector_" + str(index)] = xyz(value)
            if isinstance(value, u.PrimitiveComponent):
                row["component"] = value.get_path_name()
                row["actor"] = value.get_owner().get_path_name()
            elif isinstance(value, u.Actor):
                row["actor"] = value.get_path_name()
    except Exception as exc:
        row["decode_error"] = repr(exc)
    return row


def describe_world(world):
    pawn = u.GameplayStatics.get_player_character(world, 0)
    if pawn is None:
        return {"world": world.get_path_name(), "pawn": None}
    loc = pawn.get_actor_location()
    movement = pawn.get_movement_component()
    controller = pawn.get_controller()
    start = u.Vector(loc.x, loc.y, loc.z)
    end = u.Vector(loc.x, loc.y, loc.z - 350.0)
    trace = u.SystemLibrary.line_trace_multi(world, start, end, u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                               False, [pawn], u.DrawDebugTrace.NONE, True)
    hits = trace[1] if isinstance(trace, tuple) and len(trace) == 2 and isinstance(trace[0], bool) else trace
    floors = []
    for hit in hits or []:
        floors.append(decode_hit(hit))
    forward = pawn.get_actor_forward_vector()
    f_end = u.Vector(loc.x + forward.x * 250, loc.y + forward.y * 250, loc.z)
    f_trace = u.SystemLibrary.line_trace_multi(world, start, f_end, u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                False, [pawn], u.DrawDebugTrace.NONE, True)
    f_hits = f_trace[1] if isinstance(f_trace, tuple) and len(f_trace) == 2 and isinstance(f_trace[0], bool) else f_trace
    forward_hits = []
    for hit in f_hits or []:
        forward_hits.append(decode_hit(hit))
    try:
        floor = movement.current_floor
        floor_result = {"walkable": floor.walkable_floor, "line_trace": floor.line_trace,
                        "floor_dist": floor.floor_dist, "line_dist": floor.line_dist,
                        "hit": decode_hit(floor.hit_result)}
    except Exception as exc:
        floor_result = {"error": repr(exc), "value": repr(movement.current_floor)}
    return {"world": world.get_path_name(), "pawn": pawn.get_path_name(),
            "location": xyz(loc), "velocity": xyz(movement.velocity),
            "pending_input": xyz(movement.get_pending_input_vector()),
            "last_input": xyz(movement.get_last_input_vector()),
            "movement_mode": str(movement.movement_mode), "is_falling": movement.is_falling(),
            "locally_controlled": pawn.is_locally_controlled(),
            "controller": controller.get_path_name() if controller else None,
            "control_rotation": [controller.get_control_rotation().pitch, controller.get_control_rotation().yaw] if controller else None,
            "floor_hits": floors, "forward_hits": forward_hits, "current_floor": floor_result,
            "walkable_floor_angle": movement.get_walkable_floor_angle(),
            "max_step_height": movement.get_editor_property("max_step_height"),
            "movement_properties": [name for name in dir(movement) if "floor" in name.lower()]}


result = {"worlds": []}
try:
    for index in (0, 1):
        world = u.find_object(None, "/Game/HOE/Maps/UEDPIE_%d_Province_West.Province_West" % index)
        if world:
            result["worlds"].append(describe_world(world))
except Exception as exc:
    result["error"] = repr(exc)
report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_MOUNTAIN_PIE_WORLDS " + json.dumps(result, ensure_ascii=False))
