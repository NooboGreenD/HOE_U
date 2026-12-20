#!/usr/bin/env python3
"""Read-only reflection of real keyboard-input APIs exposed by Unreal Python."""
import json
from pathlib import Path
import unreal as u
out = Path(__file__).resolve().parents[2] / "HOE/Saved/HoeMountainInput.json"
result = {}
try:
    server = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
    world = u.find_object(None, server.get_path_name().replace("UEDPIE_0_", "UEDPIE_1_", 1))
    pc = u.GameplayStatics.get_player_controller(world, 0)
    pawn = u.GameplayStatics.get_player_character(world, 0)
    result["pc_methods"] = [n for n in dir(pc) if any(t in n for t in ("input", "key", "control", "move", "local"))]
    result["pawn_methods"] = [n for n in dir(pawn) if any(t in n for t in ("input", "move", "jump"))]
    result["enhanced_classes"] = [n for n in dir(u) if "EnhancedInput" in n or n == "InputActionValue"]
    for name in result["enhanced_classes"]:
        cls = getattr(u, name)
        result[name] = [n for n in dir(cls) if any(t in n.lower() for t in ("inject", "input", "value", "local"))]
    gi = u.GameplayStatics.get_game_instance(world)
    result["game_instance_methods"] = [n for n in dir(gi) if "local" in n or "player" in n]
    try:
        result["local_players"] = [lp.get_path_name() for lp in gi.get_editor_property("local_players")]
        lp = gi.get_editor_property("local_players")[0]
        result["local_player_methods"] = [n for n in dir(lp) if "subsystem" in n or "input" in n]
    except Exception as exc:
        result["local_players_error"] = repr(exc)
    for method in ("inject_input_for_action", "inject_input_vector_for_action", "start_continuous_input_injection_for_action"):
        result[method + "_doc"] = getattr(u.EnhancedInputLocalPlayerSubsystem, method).__doc__
    for name in ("IA_MoveForward", "IA_MoveRight"):
        try:
            action = pawn.get_editor_property(name)
            result[name] = action.get_path_name() if action else None
        except Exception as exc:
            result[name + "_error"] = repr(exc)
    result["input_events"] = [n for n in dir(u.InputEvent) if n.startswith("IE_")] if hasattr(u, "InputEvent") else []
    result["movement_properties"] = [n for n in dir(pawn.get_movement_component()) if any(t in n for t in ("input", "mode", "network", "update", "velocity"))]
    rot = pc.get_control_rotation()
    result["control_rotation"] = [rot.pitch, rot.yaw, rot.roll]
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_MOUNTAIN_INPUT saved")
except Exception as exc:
    result["error"] = repr(exc)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log_error("HOE_MOUNTAIN_INPUT " + repr(exc))
