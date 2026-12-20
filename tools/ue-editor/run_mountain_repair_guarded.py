#!/usr/bin/env python3
"""Run the mountain repair once, restoring its saved recovery point on failure."""
import importlib
import json
import sys
import traceback
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import repair_mountain_halts as repair

SAVED = Path(__file__).resolve().parents[2] / "HOE/Saved"


def main():
    try:
        importlib.reload(repair)
        repair.main()
    except Exception as exc:
        error = {"status": "failed_rolled_back", "error": str(exc), "traceback": traceback.format_exc()}
        # The repair saves immediately before its first mutation. Reloading this
        # same level drops every unsaved landscape/actor change from the attempt.
        if not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
            u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(repair.east.MAP)
        (SAVED / "HoeMountainHaltRepair.json").write_text(json.dumps(error, ensure_ascii=False, indent=2), encoding="utf-8")
        (SAVED / "HoeMountainHaltRequest.json").write_text(json.dumps({"allow_build": False}, indent=2), encoding="utf-8")
        u.log_error("HOE_MOUNTAIN_HALTS " + json.dumps({"status": error["status"], "error": str(exc)}, ensure_ascii=False))
        return
    request = SAVED / "HoeMountainHaltRequest.json"
    request.write_text(json.dumps({"allow_build": False}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
