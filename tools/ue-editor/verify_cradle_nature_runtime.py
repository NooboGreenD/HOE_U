#!/usr/bin/env python3
"""Read-only PIE audit: actual PCG components and generated instances near the player."""
import json
import math
import sys
from collections import Counter
from pathlib import Path
import unreal as u

saved = Path(u.Paths.project_saved_dir())
subsystem = u.get_editor_subsystem(u.UnrealEditorSubsystem)
world = subsystem.get_game_world()
if not world:
    raise RuntimeError("PIE game world is not available")
available = [world.get_path_name()]
paths = ["/Game/HOE/Maps/Province_West.Province_West"]
paths += ["/Game/HOE/Maps/UEDPIE_%d_Province_West.UEDPIE_%d_Province_West" % (i, i) for i in range(4)]
for index, path in enumerate(paths):
    candidate = u.load_object(None, path)
    if isinstance(candidate, u.World):
        description = candidate.get_path_name()
        if description not in available:
            available.append(description)
        is_client = hasattr(candidate, "get_net_mode") and candidate.get_net_mode() == u.NetMode.NM_CLIENT
        separate_game_world = candidate != world and u.GameplayStatics.get_game_instance(candidate) is not None
        if is_client or separate_game_world:
            world = candidate
player = u.GameplayStatics.get_player_controller(world, 0)
pawn = player.get_controlled_pawn() if player else None
# Simulate mode deliberately has no pawn; the supplied audit coordinate is its generation source.
location = pawn.get_actor_location() if pawn else u.Vector(8741248.8, -3470643.0, 1650.2)
volumes = u.GameplayStatics.get_all_actors_of_class(world, u.PCGVolume)
volume = next((a for a in volumes if a.get_actor_label().startswith("Nature_Cradle")), None)
if not volume:
    raise RuntimeError("Runtime Nature_Cradle volume is missing")
pcg = volume.get_editor_property("pcg_component")
graph = pcg.get_graph()
meshes = Counter()
pcg_meshes = Counter()
pcg_visible_meshes = Counter()
actor_classes = Counter()
components = 0
for actor in u.GameplayStatics.get_all_actors_of_class(world, u.Actor):
    actor_total = 0
    actor_pcg = "PCG" in actor.get_class().get_name() or actor.get_actor_label().startswith("PCG")
    for component in actor.get_components_by_class(u.InstancedStaticMeshComponent):
        count = component.get_instance_count()
        mesh = component.get_editor_property("static_mesh")
        if count and mesh:
            meshes[mesh.get_name()] += count
            actor_total += count
            components += 1
            if actor_pcg or "PCG" in component.get_name():
                pcg_meshes[mesh.get_name()] += count
                try:
                    visible = component.is_visible() and not component.get_editor_property("hidden_in_game")
                except Exception:
                    visible = False
                if visible:
                    pcg_visible_meshes[mesh.get_name()] += count
    if actor_total:
        actor_classes[actor.get_class().get_name()] += actor_total
cradle_meshes = {name: count for name, count in pcg_meshes.items()
                 if name.startswith(("SM_Ashwood_", "SM_West_", "SM_W05_"))}
cradle_visible_meshes = {name: count for name, count in pcg_visible_meshes.items()
                         if name.startswith(("SM_Ashwood_", "SM_West_", "SM_W05_"))}
partitions = u.GameplayStatics.get_all_actors_of_class(world, u.PCGPartitionActor)
partition_rows = []
for partition in partitions:
    at = partition.get_actor_location()
    partition_rows.append({"label": partition.get_actor_label(), "location": [at.x, at.y, at.z],
                           "distance": math.dist((at.x, at.y), (location.x, location.y))})
partition_rows.sort(key=lambda row: row["distance"])
world_actors = []
for actor in u.GameplayStatics.get_all_actors_of_class(world, u.PCGWorldActor):
    at = actor.get_actor_location()
    world_actors.append({"label": actor.get_actor_label(), "location": [at.x, at.y, at.z],
                         "viewport_source": actor.get_editor_property("treat_editor_viewport_as_generation_source")})
report = {"status": "passed" if sum(cradle_meshes.values()) > 0 else "no_generated_instances",
          "world": world.get_path_name(), "available_worlds": available,
          "dedicated_server_world": u.SystemLibrary.is_dedicated_server(world),
          "player_cm": [location.x, location.y, location.z],
          "volume": volume.get_actor_label(), "graph": graph.get_path_name() if graph else None,
          "partitioned": pcg.get_editor_property("is_component_partitioned"),
          "generated_ism_components": components, "world_ism_instances": sum(meshes.values()),
          "instances_by_actor_class": dict(actor_classes.most_common()),
          "pcg_world_actors": world_actors, "pcg_partition_count": len(partitions),
          "nearest_pcg_partitions": partition_rows[:12],
          "pcg_mesh_instances": dict(sorted(pcg_meshes.items())),
          "cradle_mesh_instances": dict(sorted(cradle_meshes.items())),
          "cradle_instance_total": sum(cradle_meshes.values()),
          "cradle_visible_mesh_instances": dict(sorted(cradle_visible_meshes.items())),
          "cradle_visible_instance_total": sum(cradle_visible_meshes.values())}
tag = sys.argv[1] if len(sys.argv) > 1 else "E05"
path = saved / ("HoeCradleNatureRuntime_%s.json" % tag)
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_CRADLE_NATURE_RUNTIME " + json.dumps(report, ensure_ascii=False))
