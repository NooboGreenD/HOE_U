#!/usr/bin/env python3
"""Locate the saved E01B route instances around the measured pedestrian stop."""
import json
import math
from pathlib import Path
import unreal as u

SAVED = Path(__file__).resolve().parents[2] / "HOE/Saved"
loc = json.loads((SAVED / "HoeMountainWalk_EF_E01B.json").read_text(encoding="utf-8"))["actual_end_cm"]
result = []
for actor in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    if not actor.get_actor_label().startswith("EF_E01B_MountainPath_"):
        continue
    for comp in actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent):
        nearest = []
        for i in range(comp.get_instance_count()):
            t = comp.get_instance_transform(i, True)
            p = t.translation
            d = math.dist((p.x, p.y), (loc[0], loc[1]))
            nearest.append({"index": i, "distance_xy": d, "translation": [p.x, p.y, p.z],
                            "rotation_quat": [t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w],
                            "scale": [t.scale3d.x, t.scale3d.y, t.scale3d.z]})
        nearest.sort(key=lambda row: row["distance_xy"])
        result.append({"actor": actor.get_actor_label(),
                       "mesh": comp.get_editor_property("static_mesh").get_path_name(),
                       "nearest": nearest[:5]})
(SAVED / "HoeMountainRails.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_MOUNTAIN_RAILS saved")
