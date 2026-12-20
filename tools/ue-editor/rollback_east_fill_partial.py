#!/usr/bin/env python3
"""Strictly roll back an unfinished additive EastFill pass, without saving the map.

Every appended rail line must still exactly match the prepared plan. Every removed
actor must have both this pass's label prefix and ownership tag. Existing E09 and
all unrelated actors are untouched. A failed guard aborts before any deletion.
"""
import json
import math
from pathlib import Path
from collections import Counter
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
TAG = "HoeEastFill"
PREFIX = "EastFill_"
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
current = actors.get_all_level_actors()
networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
if len(networks) != 1:
    raise RuntimeError("Expected exactly one RailNetwork_West")
network = networks[0]
with (SAVED / "HoeEastFillInspection.json").open(encoding="utf-8") as f:
    inspection = json.load(f)
with (SAVED / "HoeEastFillReady.json").open(encoding="utf-8") as f:
    plan = json.load(f)
expected_old = inspection["rail_networks"][0]["lines"]
lines = list(network.get_editor_property("lines"))
if len(lines) != len(expected_old) + len(plan["lines"]):
    raise RuntimeError("Unexpected rail line count: %d" % len(lines))


def check_line(actual, expected):
    points = actual.get_editor_property("points")
    if (str(actual.get_editor_property("title")) != expected["title"] or
            actual.get_editor_property("section") != expected["section"] or
            actual.get_editor_property("next_section") != expected["next_section"] or
            len(points) != len(expected["points"])):
        return False
    return all(math.dist((p.x, p.y, p.z), q) <= 0.01 for p, q in zip(points, expected["points"]))


for actual, expected in zip(lines, expected_old + plan["lines"]):
    if not check_line(actual, expected):
        raise RuntimeError("Rail line differs from the verified source; refusing rollback")
owned = [a for a in current if a.actor_has_tag(TAG) or a.get_actor_label().startswith(PREFIX)]
if not owned:
    raise RuntimeError("No unfinished EastFill actors found")
for actor in owned:
    label = actor.get_actor_label()
    if not label.startswith(PREFIX) or not actor.actor_has_tag(TAG):
        raise RuntimeError("Foreign or ambiguous actor in partial set: " + label)
    folder = str(actor.get_folder_path())
    if not folder.startswith("East/Fill"):
        raise RuntimeError("Actor outside East/Fill: " + label)
classes = Counter(a.get_class().get_name() for a in owned)
labels = [a.get_actor_label() for a in owned]
for actor in reversed(owned):
    if not actors.destroy_actor(actor):
        raise RuntimeError("Could not destroy owned actor: " + actor.get_actor_label())
network.modify()
network.set_editor_property("lines", lines[:len(expected_old)])
remaining = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG) or a.get_actor_label().startswith(PREFIX)]
if remaining:
    raise RuntimeError("Owned actors remain after rollback")
report = {"status": "partial_pass_rolled_back_not_saved", "rolled_back_lines": len(plan["lines"]),
          "destroyed_owned_actors": len(owned), "destroyed_classes": dict(classes),
          "remaining_lines": len(expected_old), "remaining_owned_actors": 0,
          "first_labels": labels[:40]}
with (SAVED / "HoeEastFillPartialRollback.json").open("w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
u.log("HOE_EAST_FILL_PARTIAL_ROLLBACK " + json.dumps(report, ensure_ascii=False))
