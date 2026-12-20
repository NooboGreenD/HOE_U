#!/usr/bin/env python3
"""Remove only the unsaved local Cradle QA volume; never save the main map."""
import json
from pathlib import Path
import unreal as u

editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
if editor.get_game_world():
    raise RuntimeError("Stop PIE before removing the editor QA volume")
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
removed = []
for actor in list(actors.get_all_level_actors()):
    if actor.get_actor_label() == "QA_Cradle_E04_TMP":
        removed.append(actor.get_path_name())
        actors.destroy_actor(actor)
report = {"status": "removed_unsaved_volume", "removed": removed, "main_map_saved": False}
Path(u.Paths.project_saved_dir(), "HoeCradleQAVolumeCleanup.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
