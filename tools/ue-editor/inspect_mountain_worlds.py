#!/usr/bin/env python3
"""Read-only PIE world and player diagnostics; never moves or possesses an actor."""
import json
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "HOE/Saved/HoeMountainWorlds.json"
result = {"has_get_all_objects": hasattr(u, "get_all_objects_of_class"), "worlds": [], "characters": [], "controllers": []}
try:
    active = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
    result["game_world"] = active.get_path_name() if active else None
    if result["has_get_all_objects"]:
        worlds = u.get_all_objects_of_class(u.World)
        for world in worlds:
            result["worlds"].append({"path": world.get_path_name(), "name": world.get_name(),
                                     "net_mode": str(world.get_net_mode())})
        for cls, key in ((u.Character, "characters"), (u.PlayerController, "controllers")):
            for obj in u.get_all_objects_of_class(cls):
                world = obj.get_world()
                if not world or "PIE" not in world.get_path_name():
                    continue
                row = {"path": obj.get_path_name(), "world": world.get_path_name()}
                if key == "characters":
                    controller = obj.get_controller()
                    movement = obj.get_movement_component()
                    loc = obj.get_actor_location()
                    vel = obj.get_velocity()
                    row.update({"location": [loc.x, loc.y, loc.z], "controller": controller.get_path_name() if controller else None,
                                "locally_controlled": obj.is_locally_controlled(), "role": str(obj.get_actor_role()),
                                "remote_role": str(obj.get_remote_role()), "velocity": [vel.x, vel.y, vel.z],
                                "movement": movement.get_class().get_name() if movement else None,
                                "movement_active": movement.is_active() if movement else None})
                else:
                    pawn = obj.get_pawn()
                    row.update({"local_player": obj.get_local_player().get_path_name() if obj.get_local_player() else None,
                                "pawn": pawn.get_path_name() if pawn else None,
                                "is_local": obj.is_local_controller(),
                                "move_input_ignored": obj.is_move_input_ignored()})
                result[key].append(row)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_MOUNTAIN_WORLDS " + str(OUT))
except Exception as exc:
    result["error"] = repr(exc)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log_error("HOE_MOUNTAIN_WORLDS " + repr(exc))
