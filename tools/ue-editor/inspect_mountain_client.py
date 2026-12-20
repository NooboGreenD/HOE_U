#!/usr/bin/env python3
"""Read-only lookup of the already-running client PIE world by its actual path."""
import json
from pathlib import Path
import unreal as u

OUT = Path(__file__).resolve().parents[2] / "HOE/Saved/HoeMountainClient.json"
result = {"find_object": hasattr(u, "find_object"), "load_object": hasattr(u, "load_object")}
try:
    path = "/Game/HOE/Maps/UEDPIE_1_Province_West.Province_West"
    world = u.find_object(None, path) if result["find_object"] else None
    result["find_result"] = world.get_path_name() if world else None
    if world is None and result["load_object"]:
        world = u.load_object(None, path)
        result["load_result"] = world.get_path_name() if world else None
    result["world_type"] = world.get_class().get_name() if world else None
    if world:
        pawn = u.GameplayStatics.get_player_character(world, 0)
        controller = u.GameplayStatics.get_player_controller(world, 0)
        result["pawn"] = pawn.get_path_name() if pawn else None
        result["controller"] = controller.get_path_name() if controller else None
        if pawn:
            loc = pawn.get_actor_location()
            movement = pawn.get_movement_component()
            result.update({"locally_controlled": pawn.is_locally_controlled(),
                           "location": [loc.x, loc.y, loc.z],
                           "movement_active": movement.is_active() if movement else None})
        if controller:
            result["local_player"] = controller.get_local_player().get_path_name() if controller.get_local_player() else None
            result["move_input_ignored"] = controller.is_move_input_ignored()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_MOUNTAIN_CLIENT " + str(OUT))
except Exception as exc:
    result["error"] = repr(exc)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log_error("HOE_MOUNTAIN_CLIENT " + repr(exc))
