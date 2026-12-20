"""Reload the saved recovery point after the rejected E03B terrain mutation."""
import json
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
MAP = "/Game/HOE/Maps/Province_West"
worlds = u.get_editor_subsystem(u.UnrealEditorSubsystem)
if worlds.get_game_world():
    raise RuntimeError("Stop PIE before rollback")
world = worlds.get_editor_world()
if not world or world.get_path_name().split(".")[0] != MAP:
    raise RuntimeError("Wrong editor world for E03B rollback")
if not u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(MAP):
    raise RuntimeError("Could not reload the saved E03B recovery point")
(SAVED / "HoeMountainSurfaceRepairRequest.json").write_text(json.dumps({"code": "EF_E03B", "allow_repair": False}, indent=2), encoding="utf-8")
result = {"status": "saved_recovery_reloaded", "code": "EF_E03B", "discarded_unsaved_attempt": True}
(SAVED / "HoeMountainSurfaceRepair.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_E03B_SURFACE " + json.dumps(result, ensure_ascii=False))
