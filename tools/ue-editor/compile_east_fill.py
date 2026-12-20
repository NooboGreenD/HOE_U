"""Request one Live Coding compile in the already running editor."""
import json
import os
import unreal

world = unreal.EditorLevelLibrary.get_editor_world()
unreal.SystemLibrary.execute_console_command(world, "LiveCoding.Compile")
path = os.path.join(unreal.Paths.project_saved_dir(), "HoeEastFillCompileRequested.json")
with open(path, "w", encoding="utf-8") as handle:
    json.dump({"requested": True}, handle, indent=2)
unreal.log("HOE_EAST_COMPILE_REQUESTED")
