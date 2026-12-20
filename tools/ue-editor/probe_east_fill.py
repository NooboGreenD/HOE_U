"""Read-only connectivity probe for the open HOE editor."""
import json
import os
import unreal

world = unreal.EditorLevelLibrary.get_editor_world()
payload = {
    "status": "ok",
    "world": world.get_path_name() if world else None,
    "project_dir": unreal.Paths.project_dir(),
}
path = os.path.join(unreal.Paths.project_saved_dir(), "HoeEastFillProbe.json")
with open(path, "w", encoding="utf-8") as handle:
    json.dump(payload, handle, ensure_ascii=False, indent=2)
unreal.log("HOE_EAST_FILL_PROBE " + json.dumps(payload, ensure_ascii=False))
