#!/usr/bin/env python3
"""Read-only PIE inspection: find a generated E05 spruce stand and its collision layer."""
import json
import math
from pathlib import Path
from collections import Counter
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
if not world:
    raise RuntimeError("PIE is not running")
pc = u.GameplayStatics.get_player_controller(world, 0)
pawn = pc.get_controlled_pawn() if pc else None
at = pawn.get_actor_location() if pawn else None
rows = []
components = []
actors = {a.get_actor_label(): a for a in u.GameplayStatics.get_all_actors_of_class(world, u.PCGPartitionActor)}
for actor in actors.values():
    for component in actor.get_components_by_class(u.InstancedStaticMeshComponent):
        mesh = component.get_editor_property("static_mesh")
        if not mesh or mesh.get_name() not in {"SM_West_Spruce_A", "SM_West_Spruce_B", "SM_West_Spruce_C"}:
            continue
        for index in range(component.get_instance_count()):
            result = component.get_instance_transform(index, True)
            transform = result[1] if isinstance(result, tuple) else result
            point = transform.translation
            distance = math.dist((point.x, point.y), (at.x, at.y))
            if distance > 150000:
                continue
            rows.append({"x": point.x, "y": point.y, "z": point.z, "distance_m": distance / 100,
                         "mesh": mesh.get_name(), "actor": actor.get_actor_label(),
                         "component": component.get_name(), "visible": component.is_visible(),
                         "hidden_in_game": component.get_editor_property("hidden_in_game"),
                         "collision": str(component.get_collision_profile_name()),
                         "instances": component.get_instance_count()})
rows.sort(key=lambda row: row["distance_m"])
for row in rows:
    actor = actors[row["actor"]]
    for component in actor.get_components_by_class(u.InstancedStaticMeshComponent):
        mesh = component.get_editor_property("static_mesh")
        if not mesh or not mesh.get_name().startswith("SM_West_Spruce_"):
            continue
        for index in range(component.get_instance_count()):
            result = component.get_instance_transform(index, True)
            transform = result[1] if isinstance(result, tuple) else result
            point = transform.translation
            if math.dist((point.x, point.y), (row["x"], row["y"])) > 4500:
                continue
            key = (row["actor"], component.get_name())
            if key not in {(c["actor"], c["component"]) for c in components}:
                components.append({"actor": key[0], "component": key[1], "mesh": mesh.get_name(),
                                   "visible": component.is_visible(), "hidden_in_game": component.get_editor_property("hidden_in_game"),
                                   "collision": str(component.get_collision_profile_name()),
                                   "instances": component.get_instance_count(),
                                   "mobility": str(component.get_editor_property("mobility"))})
report = {"status": "read_only", "player": [at.x, at.y, at.z], "nearby_spruces": rows[:12], "components": components[:30]}
Path(u.Paths.project_saved_dir(), "HoeCradleE05Inspection.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"nearest": rows[:2], "components": len(components)}, ensure_ascii=False))
