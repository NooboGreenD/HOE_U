#!/usr/bin/env python3
"""Remove decorative mountain-railing collision without changing visible geometry."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE)]
import build_kit_meshes as kit
import west_meshes as west
import dress_borpassazh_level as base
import mountain_walkway_meshes as walkway

if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Stop PIE before changing a static mesh")
mesh = walkway.rail()
dyn, slots = base.to_dynamic(mesh)
base.MESH_DIR = west.MESH_DIR
materials = {slot: base.eal.load_asset(base.MAT_DIR + "/" + values[0]) for slot, values in base.SURFACES.items()}
materials.update({slot: base.eal.load_asset(base.MAT_DIR + "/" + values[0]) for slot, values in kit.SURFACES.items()})
materials.update({slot: base.eal.load_asset(west.ROOT + "/Materials/" + values[0]) for slot, values in west.SURFACES.items()})
if any(materials.get(slot) is None for slot in slots):
    raise RuntimeError("Existing mountain-rail material is missing")
sm = base.write_static_mesh("SM_West_MountainRail", dyn, materials, slots, "none")
base.set_simple_collision(sm, "none", mesh)
if not u.EditorAssetLibrary.save_loaded_asset(sm, False):
    raise RuntimeError("Could not save the mountain rail collision fix")
report = {"mesh": sm.get_path_name(), "visual_vertices": sum(len(part[0]) for part in mesh.parts.values()),
          "collision": "none", "changed_route_geometry": False,
          "affected_batches": [a.get_actor_label() for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
                               if "MountainPath_Rail" in a.get_actor_label()]}
(ROOT / "HOE/Saved/HoeMountainRailCollision.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_MOUNTAIN_RAIL_COLLISION " + json.dumps(report, ensure_ascii=False))
