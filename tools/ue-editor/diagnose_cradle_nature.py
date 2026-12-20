#!/usr/bin/env python3
"""Read-only diagnostics for Cradle nature in the editor and the current PIE world."""
import json
import math
import sys
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/world")]
import cradle_sketch as cs

saved = Path(u.Paths.project_saved_dir())
editor_subsystem = u.get_editor_subsystem(u.UnrealEditorSubsystem)
editor_world = editor_subsystem.get_editor_world()
game_world = editor_subsystem.get_game_world()
worlds = []
candidates = [editor_world, game_world]
for index in range(4):
    path = "/Game/HOE/Maps/UEDPIE_%d_Province_West.UEDPIE_%d_Province_West" % (index, index)
    try:
        candidates.append(u.load_object(None, path))
    except Exception:
        pass
for world in candidates:
    if world and world.get_path_name() not in [w.get_path_name() for w in worlds]:
        worlds.append(world)

biome = u.load_object(None, "/Game/HOE/World/Cradle/BM_Cradle_Nature.BM_Cradle_Nature")
if not biome:
    raise RuntimeError("BM_Cradle_Nature is missing")

def get(obj, name):
    try:
        value = obj.get_editor_property(name)
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        if isinstance(value, (u.Vector, u.Vector2D, u.Rotator)):
            return str(value)
        if isinstance(value, u.Array):
            return {"length": len(value)}
        return str(value)
    except Exception as exc:
        return "unavailable: " + str(exc)

report = {
    "status": "diagnostic",
    "biome": {key: get(biome, key) for key in
              ("origin", "cell_cm", "size_x", "size_y", "min_z", "step_z", "packed_heights",
               "packed_forest", "packed_clear", "packed_biome")},
    "worlds": [],
}
sketch = cs.Sketch()
base_xy = (8741248.8, -3470643.0)
offsets = [(0, 0), (15000, 0), (-15000, 0), (0, 15000), (0, -15000),
           (50000, 50000), (-50000, 50000), (50000, -50000), (-50000, -50000),
           (150000, 0), (-150000, 0), (0, 150000), (0, -150000)]
report["samples"] = []
for dx, dy in offsets:
    x, y = base_xy[0] + dx, base_xy[1] + dy
    report["samples"].append({"xy_cm": [x, y], "province": sketch.province_at(*sketch.to_canvas(x, y)),
                              "biome_ground_cm": biome.get_ground_z(x, y)})

for world in worlds:
    player = u.GameplayStatics.get_player_controller(world, 0)
    pawn = player.get_controlled_pawn() if player else None
    row = {"world": world.get_path_name(),
           "net_mode": str(world.get_net_mode()) if hasattr(world, "get_net_mode") else "not_exposed",
           "is_dedicated_server": u.SystemLibrary.is_dedicated_server(world),
           "player_cm": str(pawn.get_actor_location()) if pawn else None, "volumes": []}
    for volume in u.GameplayStatics.get_all_actors_of_class(world, u.PCGVolume):
        if not volume.get_actor_label().startswith("Nature_Cradle"):
            continue
        pcg = volume.get_editor_property("pcg_component")
        row["volumes"].append({
            "path": volume.get_path_name(), "location": str(volume.get_actor_location()),
            "scale": str(volume.get_actor_scale3d()), "graph": pcg.get_graph().get_path_name() if pcg.get_graph() else None,
            "properties": {key: get(pcg, key) for key in
                           ("activated", "is_component_partitioned", "generation_trigger", "seed", "is_local_component",
                            "bActivated", "bIsComponentPartitioned", "GenerationTrigger")}})
    report["worlds"].append(row)

try:
    settings = u.get_default_object(u.LevelEditorPlaySettings)
    names = [name for name in dir(settings) if any(word in name.lower() for word in ("net", "server", "client", "pie"))]
    report["play_settings"] = {name: get(settings, name) for name in names if not name.startswith("_")}
except Exception as exc:
    report["play_settings_error"] = str(exc)

path = saved / "HoeCradleNatureDiagnostics.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
