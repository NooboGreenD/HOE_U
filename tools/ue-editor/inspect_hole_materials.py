"""Read-only audit of the production Landscape hole material assignments."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Stop PIE before material audit")
land = east.find_land()
family = u.HoeWorldBuilderLibrary.landscape_family(land)
rows = []
for proxy in family:
    hole = proxy.get_editor_property("landscape_hole_material")
    material = proxy.get_editor_property("landscape_material")
    rows.append({"label": proxy.get_actor_label(), "path": proxy.get_path_name(),
                 "hole_material": hole.get_path_name() if hole else None,
                 "landscape_material": material.get_path_name() if material else None})
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
landscape_descs = [d for d in descs if "Landscape" in str(d.get_editor_property("native_class"))]
g = cradle.grid(cs.Sketch(), production=True)
report = {"status": "read_only", "root": land.get_actor_label(), "root_path": land.get_path_name(),
          "root_location": [land.get_actor_location().x, land.get_actor_location().y, land.get_actor_location().z],
          "root_scale": [land.get_actor_scale3d().x, land.get_actor_scale3d().y, land.get_actor_scale3d().z],
          "grid": {k: getattr(g, k) for k in ("coarse_x", "coarse_y", "upsample", "quad_cm", "proxy_components")},
          "grid_origin": [g.origin.x, g.origin.y], "loaded_family_count": len(family),
          "hole_material_counts": {name: sum(r["hole_material"] == name for r in rows) for name in set(r["hole_material"] for r in rows)},
          "landscape_descriptors": len(landscape_descs),
          "descriptor_classes": sorted(set(str(d.get_editor_property("native_class")) for d in landscape_descs)),
          "family": rows}
(SAVED / "HoeLandscapeHoleMaterials.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in report.items() if k != "family"}, ensure_ascii=False))
