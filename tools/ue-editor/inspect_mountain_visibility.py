"""Read-only diagnostics of Landscape coordinates and real corridor collision."""
import json
import math
from pathlib import Path
import sys
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Read-only audit requires editor world without PIE")
land = east.find_land()
grid = cradle.grid(cs.Sketch(), production=True)
loc, scale = land.get_actor_location(), land.get_actor_scale3d()
info = None
root = land.get_editor_property("section_base") if hasattr(land, "get_editor_property") else None
result = {"landscape": {"path": land.get_path_name(), "location": [loc.x, loc.y, loc.z],
    "scale": [scale.x, scale.y, scale.z], "section_base": [root.x, root.y] if root else None,
    "grid": {"origin": [grid.origin.x, grid.origin.y], "quad_cm": grid.quad_cm,
             "coarse": [grid.coarse_x, grid.coarse_y], "upsample": grid.upsample},
    "hole_material": str(land.get_editor_property("landscape_hole_material")),
    "landscape_coordinate_methods": [n for n in dir(land) if any(s in n.lower() for s in ("extent", "layer", "section"))]},
          "layers": [], "components": [], "routes": [], "stalled_position": {}}
for layer in land.get_editor_property("target_layer_settings"):
    result["layers"].append(str(layer))
proxies = u.HoeWorldBuilderLibrary.landscape_family(land)
for proxy in proxies:
    if proxy.get_actor_label() not in ("Landscape_Cradle_Unified", "LandscapeStreamingProxy_3_1_0", "LandscapeStreamingProxy_4_1_0"):
        continue
    comps = proxy.get_components_by_class(u.LandscapeComponent)
    for comp in comps[:2]:
        result["components"].append({"proxy": proxy.get_actor_label(), "component": comp.get_name(),
            "methods": [n for n in dir(comp) if any(s in n.lower() for s in ("weight", "layer", "section", "visibility", "material"))],
            "section_base": [comp.get_editor_property("section_base_x"), comp.get_editor_property("section_base_y")] if "section_base_x" in dir(comp) else None})
source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
for row in source["plans"]:
    if row["code"] not in ("EF_E01B", "EF_E02B"):
        continue
    p = east.restore(row)
    pts, refs = [], []
    for seg in row["engineering"]["approach"]["segments"]:
        if seg["mode"] != "tunnel":
            continue
        x, y = p.to_ue(*seg["a"][:2])
        local = land.get_actor_transform().inverse_transform_position(u.Vector(x, y, loc.z))
        ix, iy = math.floor(local.x), math.floor(local.y)
        for dx, dy in ((0,0),(1,0),(0,1),(1,1)):
            pts.append(u.Vector2D(x + dx * grid.quad_cm - local.x % 1 * grid.quad_cm,
                                  y + dy * grid.quad_cm - local.y % 1 * grid.quad_cm))
            refs.append({"segment": seg["index"], "center": [x,y], "vertex": [ix+dx, iy+dy]})
    vals = u.HoeWorldBuilderLibrary.sample_landscape_visibility(land, pts)
    result["routes"].append({"code": row["code"], "nearest_vertices": [dict(r, mask=v) for r,v in zip(refs, vals)]})
# Exact obstruction at the last measured capsule position, in the editor collision world.
x, y, z = 6764820.99539256, -3844968.4406359335, 61271.38526377568
traces = []
for height in (-90, -30, 0, 40, 100, 170, 250, 400):
    start = u.Vector(x-800, y+700, z+height)
    end = u.Vector(x+800, y-700, z+height)
    hit = u.SystemLibrary.line_trace_single(world, start, end, u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, True)
    if hit:
        h = hit.to_dict()
        a = h["hit_actor"]
        traces.append({"height": height, "actor": a.get_actor_label() if a else None,
                       "point": [h["impact_point"].x, h["impact_point"].y, h["impact_point"].z]})
result["stalled_position"] = {"position": [x,y,z], "traces": traces}
(SAVED / "HoeMountainVisibilityDiagnostics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"status": "read_only_visibility_diagnostics", "landscape": result["landscape"],
                  "layer_count": len(result["layers"]), "components": result["components"],
                  "stalled_position": result["stalled_position"]}, ensure_ascii=False))
