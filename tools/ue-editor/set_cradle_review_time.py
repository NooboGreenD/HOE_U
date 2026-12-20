#!/usr/bin/env python3
"""Set daytime on the authoritative PIE world for visual QA; no persistent changes."""
import json
from pathlib import Path
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
if not world:
    raise RuntimeError("PIE is not running")
clocks = u.GameplayStatics.get_all_actors_of_class(world, u.HoeWorldClock)
if len(clocks) != 1 or not clocks[0].has_authority():
    raise RuntimeError("Authoritative world clock is unavailable")
# Execute with the authoritative world context: the editor console uses the client world.
u.SystemLibrary.execute_console_command(world, "hoe.Time 12")
player = u.GameplayStatics.get_player_controller(world, 0)
rotation = player.get_control_rotation() if player else u.Rotator()
rotation.pitch = -24.0
if player:
    player.set_control_rotation(rotation)
report = {"status": "qa_time_command_sent", "requested_hour": 12, "authority": clocks[0].has_authority(),
          "world": world.get_path_name(), "camera_pitch": rotation.pitch}
Path(u.Paths.project_saved_dir(), "HoeCradleReviewTime.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_CRADLE_REVIEW_TIME " + json.dumps(report, ensure_ascii=False))
