#!/usr/bin/env python3
"""Create an unsaved 64 m PCG diagnostic volume at a dry E04 review point."""
import json
import sys
from pathlib import Path
import unreal as u

editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
if editor.get_game_world():
    raise RuntimeError("Stop PIE before creating the diagnostic volume")
world = editor.get_editor_world()
if not world or world.get_path_name().split(".")[0] != "/Game/HOE/Maps/Province_West":
    raise RuntimeError("Open Province_West in editor mode")
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
x = float(sys.argv[1]) if len(sys.argv) > 1 else 7920479.1479
y = float(sys.argv[2]) if len(sys.argv) > 2 else -3204357.3816
biome = u.load_object(None, "/Game/HOE/World/Cradle/BM_Cradle_Nature.BM_Cradle_Nature")
volume = next((old for old in actors.get_all_level_actors() if old.get_actor_label() == "QA_Cradle_E04_TMP"), None)
if not volume:
    volume = actors.spawn_actor_from_class(u.PCGVolume, u.Vector(7920479.1479, -3204357.3816, -3300.0))
    volume.set_actor_label("QA_Cradle_E04_TMP")
volume.set_actor_location(u.Vector(x, y, biome.get_ground_z(x, y) + 1000.0), False, True)
volume.set_actor_scale3d(u.Vector(1, 1, 1))
_, extent = volume.get_actor_bounds(False)
volume.set_actor_scale3d(u.Vector(6400 / (2 * extent.x), 6400 / (2 * extent.y), 4000 / (2 * extent.z)))
pcg = volume.get_editor_property("pcg_component")
pcg.set_editor_property("generation_trigger", u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
pcg.set_editor_property("is_component_partitioned", False)
graph = u.load_object(None, "/Game/HOE/World/Cradle/PCG_Cradle_Nature.PCG_Cradle_Nature")
pcg.set_graph(graph)
nodes = {}
for node in graph.get_editor_property("nodes"):
    title = str(node.get_editor_property("node_title"))
    if title in ("E04Ground", "E04_Reeds", "E04_ReedPatches", "E05Trees"):
        nodes[title] = node.get_path_name()
report = {"status": "unsaved_diagnostic", "volume": volume.get_path_name(), "nodes": nodes,
          "graph_after_set": pcg.get_graph().get_path_name() if pcg.get_graph() else None,
          "xy_cm": [x, y], "biome_ground_cm": biome.get_ground_z(x, y)}
Path(u.Paths.project_saved_dir(), "HoeCradleLocalTest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
