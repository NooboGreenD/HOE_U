#!/usr/bin/env python3
"""Read-only PIE player/movement diagnostics for mountain-route QA."""
import json
from pathlib import Path
import unreal as u

SAVED = Path(__file__).resolve().parents[2] / "HOE/Saved"


def call(obj, name, *args):
    if obj is None:
        return None
    try:
        value = getattr(obj, name)
        value = value(*args) if callable(value) else value
        if hasattr(value, "get_name") and callable(value.get_name):
            return value.get_name()
        if all(hasattr(value, axis) for axis in ("x", "y", "z")):
            return [value.x, value.y, value.z]
        return str(value)
    except Exception as exc:
        return repr(exc)


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
    pawn = u.GameplayStatics.get_player_character(world, 0) if world else None
    movement = u.Pawn.get_movement_component(pawn) if pawn else None
    controller = u.Pawn.get_controller(pawn) if pawn else None
    result = {
        "world": world.get_path_name() if world else None,
        "paused": call(u.GameplayStatics, "is_game_paused", world),
        "pawn": call(pawn, "get_name"),
        "class": call(pawn.get_class() if pawn else None, "get_name"),
        "controller": call(controller, "get_name"),
        "controller_class": call(controller.get_class() if controller else None, "get_name"),
        "locally_controlled": call(pawn, "is_locally_controlled"),
        "movement_class": call(movement.get_class() if movement else None, "get_name"),
        "movement_active": call(movement, "is_active"),
        "movement_mode": call(movement, "movement_mode"),
        "max_walk_speed": call(movement, "get_max_speed"),
        "velocity": call(movement, "velocity"),
        "pending_input": call(pawn, "get_pending_input_vector"),
        "last_input": call(pawn, "get_last_movement_input_vector"),
        "move_input_ignored": call(pawn, "is_move_input_ignored"),
        "movement_pending_input": call(movement, "get_pending_input_vector"),
        "movement_last_input": call(movement, "get_last_input_vector"),
        "movement_input": call(movement, "get_input_vector"),
        "control_input": call(pawn, "get_control_input_vector"),
        "pawn_methods": sorted(name for name in dir(pawn) if any(word in name for word in ("input", "control", "movement"))) if pawn else [],
        "movement_methods": sorted(name for name in dir(movement) if any(word in name for word in ("active", "speed", "movement", "input"))) if movement else [],
    }
    (SAVED / "HoeMountainPlayerInspection.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_MOUNTAIN_PLAYER " + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
