#!/usr/bin/env python3
"""Unsaved four-branch diagnostic graph for the E04 planting filters."""
import json
from pathlib import Path
import unreal as u

editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
if editor.get_game_world():
    raise RuntimeError("Stop PIE before the filter diagnostic")
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
volume = next((a for a in actors.get_all_level_actors() if a.get_actor_label() == "QA_Cradle_E04_TMP"), None)
if not volume:
    raise RuntimeError("Create the temporary Cradle volume first")
volume.set_actor_location(u.Vector(7920479.1479, -3204357.3816, -2300.0), False, True)
path = "/Game/HOE/World/Cradle/PCG_Cradle_QA_TMP"
eal = u.EditorAssetLibrary
if eal.does_asset_exist(path):
    graph = eal.load_asset(path)
    for node in list(graph.get_editor_property("nodes")):
        graph.remove_node(node)
else:
    graph = u.AssetToolsHelpers.get_asset_tools().create_asset("PCG_Cradle_QA_TMP", path.rsplit("/", 1)[0], u.PCGGraph, u.PCGGraphFactory())
graph.set_editor_property("use_hierarchical_generation", False)
biome = eal.load_asset("/Game/HOE/World/Cradle/BM_Cradle_Nature")
variants = {
    "Original": {},
    "NoClear": {"min_clear_cm": 0.0},
    "NoBiome": {"biomes": 0},
    "OpenAll": {"biomes": 0, "min_clear_cm": 0.0, "max_slope": 1000.0},
}
nodes = {}
for row, (title, overrides) in enumerate(variants.items()):
    node, settings = graph.add_node_of_type(u.HoePlantingSettings)
    properties = dict(map=biome, biomes=8, place=u.HoePlantingPlace.ANYWHERE, step_cm=135.0, salt=1700,
                      fill=0.65, min_clear_cm=90.0, min_scale=0.65, max_scale=1.4, tilt=2.5,
                      follow_slope=0.75, max_slope=0.85, footprint_cm=0.0, on_server=False)
    properties.update(overrides)
    for key, value in properties.items():
        settings.set_editor_property(key, value)
    node.set_editor_property("node_title", title)
    node.set_node_position(300, row * 200)
    graph.add_edge(graph.get_input_node(), "In", node, "In")
    nodes[title] = node.get_path_name()
volume.get_editor_property("pcg_component").set_graph(graph)
report = {"status": "unsaved_diagnostic", "volume": volume.get_path_name(), "graph": graph.get_path_name(), "nodes": nodes}
Path(u.Paths.project_saved_dir(), "HoeCradleFilterTest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
