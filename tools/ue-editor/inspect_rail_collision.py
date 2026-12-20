"""Read-only Landscape collision settings and component audit."""
import json
import sys
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/world"))
import build_east_settlements as east

land = east.find_land()
rows = []
for proxy in u.HoeWorldBuilderLibrary.landscape_family(land):
    rows.append({
        "label": proxy.get_actor_label(),
        "collision_mip_level": proxy.get_editor_property("collision_mip_level"),
        "simple_collision_mip_level": proxy.get_editor_property("simple_collision_mip_level"),
        "components": len(proxy.get_components_by_class(u.LandscapeComponent)),
        "collision_components": len(proxy.get_components_by_class(u.LandscapeHeightfieldCollisionComponent)),
    })
report = {"status": "read_only", "root": land.get_actor_label(), "rows": rows}
(ROOT / "HOE/Saved/HoeRailCollisionSettings.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
