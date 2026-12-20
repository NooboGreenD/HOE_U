#!/usr/bin/env python3
"""Position the PIE review pawn and camera; this is setup, not a gameplay claim."""
import sys
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
if not world:
    raise RuntimeError("PIE is not running")
player = u.GameplayStatics.get_player_controller(world, 0)
pawn = player.get_controlled_pawn() if player else None
if not player or not pawn:
    raise RuntimeError("No PIE pawn")
yaw = float(sys.argv[1]) if len(sys.argv) > 1 else 180.0
if len(sys.argv) >= 4:
    x, y = map(float, sys.argv[2:4])
    if len(sys.argv) >= 5:
        z = float(sys.argv[4])
    else:
        biome = u.load_object(None, "/Game/HOE/World/Cradle/BM_Cradle_Nature.BM_Cradle_Nature")
        z = biome.get_ground_z(x, y) + 250.0
    if not pawn.set_actor_location(u.Vector(x, y, z), False, True):
        raise RuntimeError("Cannot position the review pawn")
player.set_control_rotation(u.Rotator(0.0, yaw, 0.0))
at = pawn.get_actor_location()
print("HOE_CRADLE_REVIEW_POSITION", at.x, at.y, at.z, "yaw", yaw)
