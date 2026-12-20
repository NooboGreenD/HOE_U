#!/usr/bin/env python3
"""Discard only the unsaved failed settlement attempt by reloading its saved map."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[2]
saved = root / "HOE/Saved"
with (saved / "HoeEastSettlementRequest.json").open(encoding="utf-8") as f:
    request = json.load(f)
report = saved / ("HoeEastSettlementBuild_" + "_".join(request["provinces"]) + ".json")
if report.exists():
    raise RuntimeError("A completed build report exists; refusing to discard it: " + str(report))
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
partial = [a.get_actor_label() for a in actors.get_all_level_actors()
           if any(a.get_actor_label().startswith("EF_" + code) for code in request["provinces"])]
u.log("HOE_EAST_SETTLEMENT_ROLLBACK " + json.dumps({"provinces": request["provinces"], "unsaved_actors": len(partial)}))
if not u.get_editor_subsystem(u.LevelEditorSubsystem).load_level("/Game/HOE/Maps/Province_West"):
    raise RuntimeError("Could not reload the saved production map")
u.log("HOE_EAST_SETTLEMENT_ROLLBACK_RELOADED")
