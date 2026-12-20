"""Run the mountain-spline builder once and restore the saved map on failure."""
import json
import traceback
from pathlib import Path
import unreal as u
import build_mountain_spline as build

SAVED = Path(__file__).resolve().parents[2] / "HOE/Saved"
try:
    build.main()
except Exception as exc:
    error = {"status": "failed_rolled_back", "error": str(exc), "traceback": traceback.format_exc()}
    if not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(build.east.MAP)
    (SAVED / "HoeMountainSplineBuild.json").write_text(json.dumps(error, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log_error("HOE_MOUNTAIN_SPLINE " + json.dumps({"status": error["status"], "error": str(exc)}, ensure_ascii=False))
finally:
    (SAVED / "HoeMountainSplineRequest.json").write_text(json.dumps({"allow_build": False}, indent=2), encoding="utf-8")
