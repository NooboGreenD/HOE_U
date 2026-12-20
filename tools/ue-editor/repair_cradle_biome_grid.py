#!/usr/bin/env python3
"""Repair only BM_Cradle_Nature with the production landscape's 16 m quad pitch."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import cradle_sketch as cs
import build_cradle_nature as cradle
import build_west_nature as nature
import dress_borpassazh_level as base

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split(".")[0] != cradle.MAP:
    raise RuntimeError("Open Province_West in editor mode before repairing the biome grid")
if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Stop PIE before repairing the biome grid")
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
    raise RuntimeError("The verified 188-record railway is not loaded")
plans = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))["plans"]
if len(plans) != 28:
    raise RuntimeError("All 28 settlement plans are required")

sketch = cs.Sketch()
heights = sketch.heights()
forest, kinds, water = cradle.cover_and_biomes(sketch, heights)
blocks = cradle.obstacles(sketch, networks[0], plans)
nature.AREA = sketch
grid = nature.grid()
grid.set_editor_property("upsample", cs.UPSAMPLE * 2)
grid.set_editor_property("quad_cm", cs.QUAD / 2)
biome = base.eal.load_asset(cradle.MAP_ASSET)
if not biome:
    raise RuntimeError("BM_Cradle_Nature is missing")
old = {"origin": str(biome.get_editor_property("origin")),
       "cell_cm": biome.get_editor_property("cell_cm"),
       "size_x": biome.get_editor_property("size_x"), "size_y": biome.get_editor_property("size_y")}
if not u.HoeWorldBuilderLibrary.fill_biome_map(world, biome, grid, forest, blocks, kinds, water):
    raise RuntimeError("Cannot refill BM_Cradle_Nature at the correct pitch")
new = {"origin": str(biome.get_editor_property("origin")),
       "cell_cm": biome.get_editor_property("cell_cm"),
       "size_x": biome.get_editor_property("size_x"), "size_y": biome.get_editor_property("size_y")}
if new["cell_cm"] != cs.QUAD / 2 or new["size_x"] != (sketch.gw - 1) * cs.UPSAMPLE * 2 + 1 or new["size_y"] != (sketch.gh - 1) * cs.UPSAMPLE * 2 + 1:
    raise RuntimeError("Repaired biome dimensions do not match the Cradle landscape")
base_xy = (8741248.8, -3470643.0)
offsets = [(0, 0), (15000, 0), (0, 15000), (0, -15000), (50000, 50000),
           (-50000, 50000), (50000, -50000), (-50000, -50000), (150000, 0), (0, -150000)]
samples = []
for dx, dy in offsets:
    x, y = base_xy[0] + dx, base_xy[1] + dy
    z = biome.get_ground_z(x, y)
    samples.append({"xy_cm": [x, y], "province": sketch.province_at(*sketch.to_canvas(x, y)), "ground_cm": z})
if not any(row["province"] == "E05" and abs(row["ground_cm"]) > 0.01 for row in samples):
    raise RuntimeError("E05 still has no valid biome heights")
if not base.eal.save_loaded_asset(biome, False):
    raise RuntimeError("Cannot save the repaired BM_Cradle_Nature")
report = {"status": "saved", "asset": cradle.MAP_ASSET, "old_grid": old, "new_grid": new,
          "samples": samples, "graph_rebuilt": False, "settlement_or_rail_changes": False,
          "runtime_status": "not_playtested"}
(SAVED / "HoeCradleBiomeGridRepair.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_CRADLE_BIOME_GRID_REPAIRED " + json.dumps(report, ensure_ascii=False))
print(json.dumps(report, ensure_ascii=False, indent=2))
