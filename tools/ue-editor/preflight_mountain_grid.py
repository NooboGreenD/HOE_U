#!/usr/bin/env python3
"""Read-only check of all four landscape vertices beneath mountain-station props."""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import repair_mountain_halts as repair
import importlib
importlib.invalidate_caches()
importlib.reload(repair.mountain_approach)
u.log("HOE_MOUNTAIN_PREFLIGHT_MODULE " + repair.mountain_approach.__file__)


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != repair.east.MAP:
        raise RuntimeError("Open the production Province_West editor world")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before mountain-station preflight")
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    load = [d.get_editor_property("guid") for d in descs
            if any(str(d.get_editor_property("label")).startswith(code + "_") for code in repair.CODES)]
    u.WorldPartitionBlueprintLibrary.load_actors(load)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    stations = {str(a.get_editor_property("station_title")): a for a in actors if isinstance(a, u.HoeStationHub)}
    land = repair.east.find_land()
    sketch = repair.cs.Sketch()
    grid = repair.cradle.grid(sketch, production=True)
    origin, quad = grid.get_editor_property("origin"), grid.get_editor_property("quad_cm")
    result = []
    for code in repair.CODES:
        p = repair.east.restore(next(r for r in source["plans"] if r["code"] == code))
        station = stations[p.title]
        dock = u.MathLibrary.transform_location(station.get_actor_transform(), u.Vector(-2000, 545, 0))
        sampler = repair.east.Heights(land)
        repair.east.set_levels(p, sampler, dock.z)
        route = repair.mountain_approach.design(p, dock.z, sampler.get)
        def distance(u0, v0):
            return min(repair.east.st.segment_distance((u0, v0), [a[:2], b[:2]])
                       for a, b in zip(route["points"], route["points"][1:]))
        def local(x, y):
            dx, dy = (x - p.origin[0]) / 100, (y - p.origin[1]) / 100
            c, s = math.cos(p.angle), math.sin(p.angle)
            return dx * c + dy * s, p.flip * (-dx * s + dy * c)
        footprints = []
        for a in actors:
            label = a.get_actor_label()
            if not isinstance(a, u.StaticMeshActor) or not label.startswith(code + "_"):
                continue
            if "CanonicalLogRamp" in label:
                continue
            if any(label.startswith(code + "_" + kind + "_")
                   for kind in ("StationStair", "MountainPath", "Retaining", "Palisade", "LogRamp")):
                continue
            component = a.get_component_by_class(u.StaticMeshComponent)
            mesh = component.get_editor_property("static_mesh") if component else None
            if mesh and "Stump" in mesh.get_name():
                continue
            pos = a.get_actor_location()
            # These owned props are deliberately relocated by the guarded repair.
            if label.startswith(code + "_CanonicalRepairGantry"):
                pos.x, pos.y = p.to_ue(50.0, 62.0)
            footprints.append((label, pos.x, pos.y))
        vertices = {}
        for label, x, y in footprints:
            ix, iy = math.floor((x - origin.x) / quad), math.floor((y - origin.y) / quad)
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                vx, vy = origin.x + (ix + dx) * quad, origin.y + (iy + dy) * quad
                u0, v0 = local(vx, vy)
                d = distance(u0, v0)
                row = vertices.setdefault((vx, vy), {"world": [vx, vy], "local_uv": [u0, v0],
                                                     "route_distance_m": d, "owners": set()})
                row["owners"].add(label)
        close = []
        for row in vertices.values():
            row["owners"] = sorted(row["owners"])
            if row["route_distance_m"] < 2.75:
                close.append(row)
        result.append({"code": code, "route": route, "protected_vertex_count": len(vertices),
                       "close_vertices": close,
                       "nearest_vertices": sorted(vertices.values(), key=lambda r: r["route_distance_m"])[:8],
                       "close_foundations": [{"label": label, "local_uv": local(x, y), "route_distance_m": distance(*local(x, y))}
                                             for label, x, y in footprints if distance(*local(x, y)) < 13.0]})
    out = SAVED / "HoeMountainGridPreflight.json"
    out.write_text(json.dumps({"status": "failed" if any(r["close_vertices"] or r["close_foundations"] for r in result) else "passed",
                               "plans": result}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"report": str(out), "plans": [{"code": r["code"], "close_vertices": r["close_vertices"],
                       "close_foundations": r["close_foundations"], "legs": r["route"]["leg_count"],
                       "length_m": r["route"]["length_m"]} for r in result]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
