"""Save the currently open production map before the authorised eastern fill."""
import json
import os
import unreal

world = unreal.EditorLevelLibrary.get_editor_world()
if not world or not world.get_path_name().endswith("Province_West.Province_West"):
    raise RuntimeError("Expected the existing Province_West editor world")
ok = unreal.EditorLevelLibrary.save_current_level()
payload = {"saved": bool(ok), "world": world.get_path_name()}
path = os.path.join(unreal.Paths.project_saved_dir(), "HoeEastFillPreSave.json")
with open(path, "w", encoding="utf-8") as handle:
    json.dump(payload, handle, ensure_ascii=False, indent=2)
unreal.log("HOE_EAST_PRESAVE " + json.dumps(payload, ensure_ascii=False))
