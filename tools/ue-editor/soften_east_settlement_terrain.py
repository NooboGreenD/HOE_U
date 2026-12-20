#!/usr/bin/env python3
"""Broaden only the existing E01-E03 settlement earthworks, without rebuilding actors."""
import json
import math
import sys
from pathlib import Path

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_cradle_sketch as cradle  # noqa: E402
import build_east_settlements as east  # noqa: E402
import build_west_nature as nature  # noqa: E402
import cradle_sketch as cs  # noqa: E402

CODES = ("EF_E01A", "EF_E01B", "EF_E02A", "EF_E02B", "EF_E03A", "EF_E03B")


def carve(points, z, half, slope):
    line = u.HoeCarveLine()
    nature.put(line, points=[u.Vector(x, y, h) for (x, y), h in zip(points, z)] if isinstance(z, list)
               else [u.Vector(x, y, z) for x, y in points], half_width_cm=half, slope_cm=slope)
    return line


def line_middle(points):
    if len(points) == 1:
        return points[0]
    return tuple((a + b) * 0.5 for a, b in zip(points[0], points[-1]))


def broad_slope(sampler, line, target, half, original):
    """Use the measured local relief, capped to avoid continent-scale regrading."""
    cx, cy = line_middle(line)
    radius = half + max(original, 5000.0)
    ring = [(cx + radius * math.cos(k * math.tau / 12), cy + radius * math.sin(k * math.tau / 12)) for k in range(12)]
    heights = sampler.sample(ring)
    delta = max(abs(h - target) for h in heights)
    return min(45000.0, max(original, 9000.0, delta * 2.2)), delta


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != east.MAP:
        raise RuntimeError("Open Province_West before softening settlement terrain")
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    rows = {row["code"]: row for row in source["plans"]}
    missing = [code for code in CODES if code not in rows]
    if missing:
        raise RuntimeError("Missing settlement plans: " + ", ".join(missing))
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    stations = {str(a.get_editor_property("station_title")): a for a in actors.get_all_level_actors()
                if isinstance(a, u.HoeStationHub)}
    land = east.find_land()
    networks = [a for a in actors.get_all_level_actors() if isinstance(a, u.HoeRailNetwork)
                and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("The verified railway must be loaded")
    network = networks[0]
    sketch = cs.Sketch()
    grid = cradle.grid(sketch, production=True)
    if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
        raise RuntimeError("Could not save the terrain recovery point")
    reports = []
    for code in CODES:
        p = east.restore(rows[code])
        if p.title not in stations:
            raise RuntimeError("Missing station hub " + p.title)
        dock = u.MathLibrary.transform_location(stations[p.title].get_actor_transform(), u.Vector(-2000, 545, 0))
        sampler = east.Heights(land)
        control = east.required_points(p)
        before = sampler.sample(control)
        east.set_levels(p, sampler, dock.z)
        ordered = list(zip(p.pads, p.levels))
        if p.engineering:
            ordered = ordered[1:] + ordered[:1]
        carves = []
        pad_rows = []
        for (pts, half_m, slope_m), z in ordered:
            line = [p.to_ue(*q) for q in pts]
            if len(line) == 1:
                line.append((line[0][0] + 10.0, line[0][1]))
            half = half_m * 100.0
            slope, delta = broad_slope(sampler, line, z, half, slope_m * 100.0)
            carves.append(carve(line, z, half, slope))
            pad_rows.append({"half_width_cm": half, "old_slope_cm": slope_m * 100.0,
                             "new_slope_cm": slope, "nearby_relief_cm": delta})
        if p.engineering:
            stair_v = p.engineering.get("stair_v", [])
            if stair_v:
                su = p.engineering["stair_u"]
                low_xy = p.to_ue(su, stair_v[1])
                p.stair_low_z = sampler.get(*low_xy)
                stair_line = [p.to_ue(su, stair_v[0]), low_xy]
                carves.append(carve(stair_line, [p.levels[0], p.stair_low_z], 300.0, 4500.0))
            ulo, uhi = p.engineering.get("track_u", p.engineering["station_u"])
            # Follow both real adjoining rail grades for 1.8 km. A short horizontal
            # station-only carve produced a conical mound at the mountain halts.
            adjoining = []
            for rail in network.get_editor_property("lines"):
                title = str(rail.get_editor_property("title"))
                points = [u.MathLibrary.transform_location(network.get_actor_transform(), q)
                          for q in rail.get_editor_property("points")]
                if "обратно" in title.lower() or not points:
                    continue
                if min(math.hypot(q.x - dock.x, q.y - dock.y) for q in points) > 50.0:
                    continue
                local = [q for q in points if math.hypot(q.x - dock.x, q.y - dock.y) <= 180000.0]
                if len(local) >= 2:
                    adjoining.append(local)
            if len(adjoining) < 2:
                raise RuntimeError("Expected two real rail approaches for " + code)
            for rail_points in adjoining:
                carves.append(carve([(q.x, q.y) for q in rail_points], [q.z for q in rail_points], 750.0, 26000.0))
            if p.engineering.get("level_streets_to_dock"):
                for pts, half_m in p.streets:
                    if len(pts) >= 2:
                        carves.append(carve([p.to_ue(*q) for q in pts], p.levels[0], half_m * 100.0, 11000.0))
        strokes = [nature.stroke([p.to_ue(*q) for q in pts], half * 100, 0.95) for pts, half in p.streets]
        strokes += [nature.stroke(line, 320, 0.95) for line in p.links]
        if not u.HoeWorldBuilderLibrary.shape_landscape(world, cradle.LAYER_ASSET, grid, carves, strokes):
            raise RuntimeError("Terrain softening failed for " + code)
        after = east.Heights(land).sample(control)
        core_delta = max(abs(a - b) for a, b in zip(before, after))
        track_xy = [p.to_ue(ulo + (uhi - ulo) * k / 12, -5.45) for k in range(13)] if p.engineering else []
        track_z = east.Heights(land).sample(track_xy) if track_xy else []
        track_error = max((abs(z - p.levels[0]) for z in track_z), default=0.0)
        if track_error > 300.0:
            raise RuntimeError("%s railway datum changed by %.1f cm" % (code, track_error))
        reports.append({"code": code, "title": p.title, "pads": pad_rows,
                        "max_control_height_change_cm": core_delta,
                        "max_track_datum_error_cm": track_error,
                        "max_broadened_slope_cm": max(row["new_slope_cm"] for row in pad_rows)})
        u.log("HOE_EAST_TERRAIN_SOFTENED " + json.dumps(reports[-1], ensure_ascii=False))
    if not u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("Could not save softened terrain")
    report = {"status": "saved", "plans": reports, "actors_rebuilt": False,
              "railway_datum_preserved": True, "visual_status": "requires_new_captures"}
    (SAVED / "HoeEastTerrainSoftening.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_EAST_TERRAIN_SOFTENING_SAVED")


if __name__ == "__main__":
    main()
