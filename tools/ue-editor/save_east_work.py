"""Save the current production map and its dirty content packages."""
import json
from pathlib import Path
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split(".")[0] != "/Game/HOE/Maps/Province_West":
    raise RuntimeError("Province_West is not the current production map")
if not u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("Unreal could not save all dirty packages")
report = {"status": "saved", "world": world.get_path_name()}
path = Path(u.Paths.project_saved_dir()) / "HoeEastWorkSaved.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_EAST_WORK_SAVED " + json.dumps(report, ensure_ascii=False))
