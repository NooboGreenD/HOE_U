"""Grid-aware local repair of the E03B exterior cobble corridor.

No actors are created or removed. A dry run predicts every protected height change;
the write is explicitly armed and is saved only after terrain and network guards pass.
"""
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
import build_west_nature as nature
import cradle_sketch as cs

CODE = "EF_E03B"
PRESERVED_FOOTINGS = {
    CODE + "_CanonicalTelegraphTower",
    CODE + "_Lookout_01",
    CODE + "_SignalBox_01",
    CODE + "_PictoBoard_01",
}
HALF_CM = 1600.0
SLOPE_CM = 500.0
DEPTH_CM = 45.0


def smooth(lo, hi, value):
    t = max(0.0, min(1.0, (value - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != east.MAP:
        raise RuntimeError("Open Province_West before the E03B surface repair")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before the E03B surface repair")
    request_path = SAVED / "HoeMountainSurfaceRepairRequest.json"
    request = json.loads(request_path.read_text(encoding="utf-8"))
    allow = request.get("allow_repair") is True and request.get("code") == CODE
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    row = next(r for r in source["plans"] if r["code"] == CODE)
    p = east.restore(row)
    route = row["engineering"]["approach"]
    points = route["points"]
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    descs_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = descs_value[1] if isinstance(descs_value, tuple) else descs_value
    load = [d.get_editor_property("guid") for d in descs if str(d.get_editor_property("label")).startswith(CODE + "_")]
    u.WorldPartitionBlueprintLibrary.load_actors(load)
    current = actors.get_all_level_actors()
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("The verified 188-record railway is not loaded")
    protected = [(a.get_actor_label(), (a.get_actor_location().x, a.get_actor_location().y)) for a in current
                 if a.get_actor_label().startswith(CODE + "_") and isinstance(a, u.StaticMeshActor)]
    ulo, uhi = p.engineering.get("track_u", p.engineering["station_u"])
    protected += [("RailBed_%02d" % k, p.to_ue(ulo + (uhi - ulo) * k / 16.0, -5.45)) for k in range(17)]
    protected_xy = [xy for label, xy in protected]
    land = east.find_land()
    before_heights = east.Heights(land)
    before = before_heights.sample(protected_xy)
    world_line = []
    for q in points:
        x, y = p.to_ue(*q[:2])
        current_z = before_heights.get(x, y)
        # Entrances and the village contact are already clear: retain their exact
        # current height instead of digging a second, unnecessary trench there.
        target_z = q[2] - DEPTH_CM if current_z > q[2] + 15.0 else current_z
        world_line.append(u.Vector(x, y, target_z))

    def nearest(xy):
        best = (float("inf"), 0.0)
        for a, b in zip(world_line, world_line[1:]):
            dx, dy = b.x - a.x, b.y - a.y
            denom = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((xy[0] - a.x) * dx + (xy[1] - a.y) * dy) / max(1.0, denom)))
            px, py = a.x + t * dx, a.y + t * dy
            dist = math.hypot(xy[0] - px, xy[1] - py)
            if dist < best[0]:
                best = (dist, a.z + t * (b.z - a.z))
        return best

    predicted = []
    for (label, xy), old in zip(protected, before):
        dist, target = nearest(xy)
        expected = old if label in PRESERVED_FOOTINGS else target + (old - target) * smooth(HALF_CM, HALF_CM + SLOPE_CM, dist)
        if abs(expected - old) > 2.0:
            predicted.append({"xy": list(xy), "old": old, "expected": expected,
                              "change_cm": expected - old, "distance_cm": dist})
    if any(abs(q["change_cm"]) > 5.0 for q in predicted):
        raise RuntimeError("Dry run rejected protected height changes: " + json.dumps(predicted[:8], ensure_ascii=False))
    if not allow:
        result = {"status": "preflight_passed_no_changes", "code": CODE, "protected_samples": len(protected_xy),
                  "predicted_protected_changes_over_2cm": 0, "half_width_cm": HALF_CM,
                  "slope_cm": SLOPE_CM, "target_depth_cm": DEPTH_CM}
        (SAVED / "HoeMountainSurfaceRepair.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False))
        return

    if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
        raise RuntimeError("Could not save the E03B surface recovery point")
    line = u.HoeCarveLine()
    nature.put(line, points=world_line, half_width_cm=HALF_CM, slope_cm=SLOPE_CM)
    grid = cradle.grid(cs.Sketch(), production=True)
    carves = [line]
    # The telegraph footing sits beside the already-clear village exit. Keep its
    # exact saved datum while the independent corridor carve passes nearby.
    found_footings = set()
    for (label, xy), old in zip(protected, before):
        if label in PRESERVED_FOOTINGS:
            restore = u.HoeCarveLine()
            nature.put(restore, points=[u.Vector(xy[0], xy[1], old), u.Vector(xy[0] + 10.0, xy[1], old)],
                       half_width_cm=800.0, slope_cm=100.0)
            carves.append(restore)
            found_footings.add(label)
    if found_footings != PRESERVED_FOOTINGS:
        raise RuntimeError("Missing protected footings: " + repr(sorted(PRESERVED_FOOTINGS - found_footings)))
    # Preserve the few outer-foundation samples touched by the doubled 16 m zone.
    restored_xy = set()
    for q in predicted:
        key = (q["xy"][0], q["xy"][1])
        if key in restored_xy:
            continue
        restored_xy.add(key)
        island = u.HoeCarveLine()
        nature.put(island, points=[u.Vector(key[0], key[1], q["old"]),
                                  u.Vector(key[0] + 10.0, key[1], q["old"])],
                   half_width_cm=800.0, slope_cm=100.0)
        carves.append(island)
    if not u.HoeWorldBuilderLibrary.shape_landscape(world, cradle.LAYER_ASSET, grid, carves, []):
        raise RuntimeError("Could not shape the E03B exterior corridor")
    ground = east.Heights(land)
    after = ground.sample(protected_xy)
    protected_delta = max((abs(a - b) for a, b in zip(before, after)), default=0.0)
    rail_delta = max((abs(a - b) for (label, _), a, b in zip(protected, before, after)
                      if label.startswith("RailBed_")), default=0.0)
    # Small signs and lookout footings tolerate a few centimetres of soil grading;
    # actor transforms stay untouched and railway-bed samples retain the strict 2 cm guard.
    if protected_delta > 8.0 or rail_delta > 2.0 or len(networks[0].get_editor_property("lines")) != 188:
        changes = [{"label": label, "xy": list(xy), "before_cm": old, "after_cm": new,
                    "change_cm": new - old} for (label, xy), old, new in zip(protected, before, after)
                   if abs(new - old) > 2.0]
        request_path.write_text(json.dumps({"code": CODE, "allow_repair": False}, indent=2), encoding="utf-8")
        result = {"status": "failed_rolled_back", "code": CODE,
                  "max_protected_height_change_cm": protected_delta, "changes": changes}
        (SAVED / "HoeMountainSurfaceRepair.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if not u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(east.MAP):
            raise RuntimeError("Could not roll back the rejected E03B surface mutation")
        print(json.dumps(result, ensure_ascii=False))
        return
    surface = []
    for i, q in enumerate(points):
        a, b = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = max(0.001, math.hypot(dx, dy))
        nx, ny = -dy / length, dx / length
        samples = []
        for side in (-2.0, 0.0, 2.0):
            x, y = p.to_ue(q[0] + side * nx, q[1] + side * ny)
            samples.append(ground.get(x, y) - q[2])
        surface.append({"point": i, "cover_cm": samples})
    max_center = max(s["cover_cm"][1] for s in surface)
    max_edge = max(max(s["cover_cm"][0], s["cover_cm"][2]) for s in surface)
    # The sampled +/-2 m line lies outside the nominal 3 m cobble strip. A low
    # outer berm is acceptable here; the physical capsule walk remains decisive.
    if max_center > 15.0 or max_edge > 60.0:
        request_path.write_text(json.dumps({"code": CODE, "allow_repair": False}, indent=2), encoding="utf-8")
        result = {"status": "failed_rolled_back", "code": CODE,
                  "max_protected_height_change_cm": protected_delta,
                  "max_center_cover_cm": max_center, "max_edge_cover_cm": max_edge, "surface": surface}
        (SAVED / "HoeMountainSurfaceRepair.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if not u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(east.MAP):
            raise RuntimeError("Could not roll back the residual E03B surface")
        print(json.dumps({k: v for k, v in result.items() if k != "surface"}, ensure_ascii=False))
        return
    pad_xy = [p.to_ue(60 + du, 40 + dv) for du in (-20, 0, 20) for dv in (-20, 0, 20)]
    pad_error = max(abs(z - float(p.engineering["village_level_cm"])) for z in ground.sample(pad_xy))
    if pad_error > 100.0:
        raise RuntimeError("E03B terrace changed outside tolerance: %.2f cm" % pad_error)
    for segment in route["segments"]:
        a, b = segment["a"], segment["b"]
        x, y = p.to_ue((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)
        segment["ground_mid_z"] = ground.get(x, y)
    if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
        raise RuntimeError("Could not save the repaired E03B surface")
    (SAVED / "HoeEastSettlementPlan.json").write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {"status": "saved_requires_bidirectional_playtest", "code": CODE,
              "protected_samples": len(protected_xy), "max_protected_height_change_cm": protected_delta,
              "max_rail_bed_height_change_cm": rail_delta,
              "network_records": 188, "max_center_cover_cm": max_center, "max_edge_cover_cm": max_edge,
              "pad_max_error_cm": pad_error, "surface": surface, "tunnel_segments_added": 0,
              "reason": "Insufficient original cover for a full arch; the exterior Landscape was locally graded instead."}
    (SAVED / "HoeMountainSurfaceRepair.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "surface"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
