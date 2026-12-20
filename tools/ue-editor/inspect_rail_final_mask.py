"""Read-only final weightmap/collision inspection at the active visual probe."""
import json
import sys
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(ROOT / "tools/world"), str(ROOT / "tools/ue-editor")]
import build_east_settlements as east

probe = json.loads((SAVED / "HoeRailVisualProbe.json").read_text(encoding="utf-8"))
x, y = probe["xy"]
z = probe["z"]
land = east.find_land()
report = {"xy": [x, y], "source_mask": list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, [u.Vector2D(x, y)])),
          "components": [], "collisions": []}
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
trace = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, z + 200), u.Vector(x, y, z - 200),
    u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, True)
hit = trace[1] if isinstance(trace, tuple) else trace
report["floor_hit"] = bool(hit)
report["floor_actor"] = next((a.get_actor_label() for a in hit.to_tuple() if isinstance(a, u.Actor)), None) if hit else None
for proxy in u.HoeWorldBuilderLibrary.landscape_family(land):
    for component in proxy.get_components_by_class(u.LandscapeComponent):
        origin, extent = component.get_world_location(), u.Vector(100800, 100800, 1000000)
        if abs(origin.x - x) > extent.x + 1 or abs(origin.y - y) > extent.y + 1:
            continue
        item = {"name": component.get_name(), "refPath": component.get_path_name(), "proxy": proxy.get_actor_label()}
        try:
            item["final_visibility"] = component.editor_get_paint_layer_weight_by_name_at_location(u.Vector(x, y, z), "Visibility")
        except Exception as exc:
            item["final_visibility_error"] = repr(exc)
        report["components"].append(item)
    for collision in proxy.get_components_by_class(u.LandscapeHeightfieldCollisionComponent):
        origin, extent = collision.get_world_location(), u.Vector(100800, 100800, 1000000)
        if abs(origin.x - x) > extent.x + 1 or abs(origin.y - y) > extent.y + 1:
            continue
        report["collisions"].append({"name": collision.get_name(), "refPath": collision.get_path_name(), "proxy": proxy.get_actor_label()})
(SAVED / "HoeRailFinalMaskProbe.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
