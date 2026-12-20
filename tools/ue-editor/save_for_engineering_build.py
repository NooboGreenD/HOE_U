"""Save the production recovery point before a required cold C++ build."""
import json
from pathlib import Path
import unreal as u
root = Path(__file__).resolve().parents[2]
worlds = u.get_editor_subsystem(u.UnrealEditorSubsystem)
world = worlds.get_editor_world()
if worlds.get_game_world():
    raise RuntimeError("Stop PIE before the engineering build")
if not world or world.get_path_name().split(".")[0] != "/Game/HOE/Maps/Province_West":
    raise RuntimeError("Wrong production world")
ok = u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root / "HOE/Saved/HoeEngineeringBuildRecovery.json").write_text(json.dumps({"saved": bool(ok), "world": world.get_path_name()}, indent=2), encoding="utf-8")
if not ok:
    raise RuntimeError("Could not save production recovery point")
print("ENGINEERING_RECOVERY_SAVED")
