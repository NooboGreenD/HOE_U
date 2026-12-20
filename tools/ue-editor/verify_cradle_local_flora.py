#!/usr/bin/env python3
"""Read-only PIE audit of nearby PCG flora, excluding unrelated distant provinces."""
import json
import math
import sys
from collections import Counter
from pathlib import Path
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
if not world:
    raise RuntimeError("PIE game world is not available")
player = u.GameplayStatics.get_player_controller(world, 0)
pawn = player.get_controlled_pawn() if player else None
if not pawn:
    raise RuntimeError("PIE player pawn is not available")
at = pawn.get_actor_location()
expected = sys.argv[1] if len(sys.argv) > 1 else "E04"
expected_meshes = {
    "E01": {"SM_Ashwood_Larch_A", "SM_Ashwood_Larch_B", "SM_Ashwood_Larch_C"},
    "E02": {"SM_West_Meadow"},
    "E04": {"SM_West_Meadow", "SM_West_Reeds", "SM_West_ReedPatch"},
    "E05": {"SM_West_Spruce_A", "SM_West_Spruce_B", "SM_West_Spruce_C"},
    "E07": {"SM_West_Meadow"},
    "E11": {"SM_West_Meadow"},
    "E12": {"SM_West_Meadow"},
    "E14": {"SM_West_Meadow"},
    "E15": {"SM_West_Meadow"},
}
near = Counter()
visible = Counter()
solid = Counter()
partitions_near = set()
min_distance = {}
component_count = 0
for actor in u.GameplayStatics.get_all_actors_of_class(world, u.PCGPartitionActor):
    for component in actor.get_components_by_class(u.InstancedStaticMeshComponent):
        mesh = component.get_editor_property("static_mesh")
        count = component.get_instance_count()
        if not mesh or not count:
            continue
        component_count += 1
        name = mesh.get_name()
        is_visible = component.is_visible() and not component.get_editor_property("hidden_in_game")
        profile = str(component.get_collision_profile_name())
        for index in range(count):
            result = component.get_instance_transform(index, True)
            transform = result[1] if isinstance(result, tuple) else result
            point = transform.translation
            distance = math.dist((point.x, point.y), (at.x, at.y))
            if name not in min_distance or distance < min_distance[name]:
                min_distance[name] = distance
            if distance > 15000.0:
                continue
            near[name] += 1
            partitions_near.add(actor.get_actor_label())
            if is_visible:
                visible[name] += 1
            if profile != "NoCollision":
                solid[name] += 1
expected_present = {name: near.get(name, 0) for name in sorted(expected_meshes.get(expected, set()))}
report = {
    "status": "passed" if expected_present and all(expected_present.values()) else "missing_expected_local_flora",
    "province": expected,
    "world": world.get_path_name(),
    "player_cm": [at.x, at.y, at.z],
    "radius_cm": 15000,
    "expected_local_meshes": expected_present,
    "nearby_pcg_instances": dict(sorted(near.items())),
    "nearby_visible_instances": dict(sorted(visible.items())),
    "nearby_collision_instances": dict(sorted(solid.items())),
    "nearby_partition_count": len(partitions_near),
    "nearest_partition_labels": sorted(partitions_near)[:20],
    "minimum_instance_distance_cm": dict(sorted(min_distance.items())),
    "generated_pcg_components": component_count,
}
path = Path(u.Paths.project_saved_dir(), "HoeCradleLocalFlora_%s.json" % expected)
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_CRADLE_LOCAL_FLORA " + json.dumps(report, ensure_ascii=False))
