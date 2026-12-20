#!/usr/bin/env python3
"""Rollback only the known partial first EastFill attempt in the open editor."""
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
current = actors.get_all_level_actors()
network = next(a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West")
with (SAVED / "HoeEastFillInspection.json").open(encoding="utf-8") as f:
    inspection = json.load(f)
with (SAVED / "HoeEastFillReady.json").open(encoding="utf-8") as f:
    plan = json.load(f)
old_count = len(inspection["rail_networks"][0]["lines"])
lines = list(network.get_editor_property("lines"))
if len(lines) != old_count + len(plan["lines"]):
    raise RuntimeError("Unexpected partial network size; refusing rollback")
for line, source in zip(lines[old_count:], plan["lines"]):
    points = line.get_editor_property("points")
    if (str(line.get_editor_property("title")) != source["title"] or
            line.get_editor_property("section") != source["section"] or
            line.get_editor_property("next_section") != source["next_section"] or
            len(points) != len(source["points"])):
        raise RuntimeError("Unexpected appended line; refusing rollback")
owned = [a for a in current if a.actor_has_tag("HoeEastFill") or a.get_actor_label().startswith("EastFill_")]
if len(owned) != 1 or owned[0].get_actor_label() != "EastFill_Station_00_E03":
    raise RuntimeError("Unexpected partial actor set: " + str([a.get_actor_label() for a in owned]))
owned_labels = [a.get_actor_label() for a in owned]
for actor in owned:
    actors.destroy_actor(actor)
network.modify()
network.set_editor_property("lines", lines[:old_count])
report = {"rolled_back_lines": len(plan["lines"]), "destroyed_owned_actors": owned_labels,
          "remaining_lines": old_count, "saved": False}
with (SAVED / "HoeEastFillRecovery.json").open("w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
u.log("HOE_EAST_FILL_RECOVERY " + json.dumps(report, ensure_ascii=False))
