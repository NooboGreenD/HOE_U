"""Force a saved-map reload, then run the read-only masonry verification."""
from pathlib import Path
import unreal as u

script = Path(__file__).resolve().with_name("verify_stone_viaducts.py")
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
if not levels.load_level("/Game/HOE/Maps/Province_West"):
    raise RuntimeError("Could not reload the saved viaduct map")
exec(compile(script.read_text(encoding="utf-8"), str(script), "exec"), {"__file__": str(script), "__name__": "__main__"})
