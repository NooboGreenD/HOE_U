"""Reload the saved world and execute one workspace verification selected on disk."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[2]
request = root / "HOE/Saved/HoeVerifyStageRequest.json"
name = json.loads(request.read_text(encoding="utf-8")).get("script")
allowed = {"verify_stone_viaducts.py", "verify_aligned_engineering.py", "verify_east_turnarounds.py"}
if name not in allowed:
    raise RuntimeError("Select one allowed persisted-map verification script")
if not u.get_editor_subsystem(u.LevelEditorSubsystem).load_level("/Game/HOE/Maps/Province_West"):
    raise RuntimeError("Could not reload the saved world")
script = Path(__file__).resolve().with_name(name)
exec(compile(script.read_text(encoding="utf-8"), str(script), "exec"), {"__file__": str(script), "__name__": "__main__"})
