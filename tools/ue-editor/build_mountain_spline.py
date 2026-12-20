#!/usr/bin/env python3
"""Replace the three owned mountain paths with walkable spline construction.

Only HoeEastFill MountainPath/StationStair actors and the three local corridors
are touched. The railway's 188 records and all protected height samples are guarded.
"""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_cradle_sketch as cradle
import build_east_settlements as east
import build_west_nature as nature
import cradle_sketch as cs
import dress_borpassazh_level as base
import east_settlement_plan as plan_schema
import mountain_spline
import mountain_walkway_meshes as walkway
import west_meshes as wm
import importlib
mountain_spline = importlib.reload(mountain_spline)
walkway = importlib.reload(walkway)

CODES = mountain_spline.CODES
MESHES = ("SM_West_MountainStair", "SM_West_MountainLanding", "SM_West_MountainCobble",
          "SM_West_MountainTunnel", "SM_West_MountainTunnelPortal", "SM_West_MountainChamber",
          "SM_West_MountainRailLeft", "SM_West_MountainRailRight", "SM_West_MountainSupport",
          "SM_West_MountainFooting")


def transform(at, yaw=0.0, pitch=0.0, scale=(1.0, 1.0, 1.0)):
    return u.Transform(u.Vector(*at), u.Rotator(roll=0.0, pitch=pitch, yaw=yaw), u.Vector(*scale))


def offset_xy(x, y, yaw, amount):
    a = math.radians(yaw)
    return x - math.cos(a) * amount, y - math.sin(a) * amount


def prepare_hole_material(land):
    """A dedicated hole material leaves the production ground shader untouched."""
    old = base.MAT_DIR
    base.MAT_DIR = wm.ROOT + "/Materials"
    try:
        mat = base._new_material("M_Hoe_LandscapeHole")
        mat.set_editor_property("blend_mode", u.BlendMode.BLEND_MASKED)
        mat.set_editor_property("two_sided", True)
        color = base._expr(mat, u.MaterialExpressionConstant3Vector, -300, 0,
                           constant=u.LinearColor(0.10, 0.095, 0.075, 1.0))
        mask = base._expr(mat, u.MaterialExpressionLandscapeVisibilityMask, -300, 250)
        if not base.mel.connect_material_property(color, "", u.MaterialProperty.MP_BASE_COLOR):
            raise RuntimeError("Could not connect hole-material base colour")
        if not base.mel.connect_material_property(mask, "", u.MaterialProperty.MP_OPACITY_MASK):
            raise RuntimeError("Could not connect landscape visibility mask")
        base.mel.recompile_material(mat)
        if not base.eal.save_loaded_asset(mat, False):
            raise RuntimeError("Could not save landscape hole material")
    finally:
        base.MAT_DIR = old
    for proxy in u.HoeWorldBuilderLibrary.landscape_family(land):
        proxy.modify()
        proxy.set_editor_property("landscape_hole_material", mat)
    return mat.get_path_name()


def carve_exterior(p, route):
    """Small local height adjustments only outside genuine landscape holes."""
    carves = []
    current = []
    for segment in route["segments"] + [None]:
        exterior = segment is not None and segment["mode"] == "exterior"
        if exterior:
            if not current:
                current = [segment["a"]]
            current.append(segment["b"])
        elif current:
            if len(current) >= 2:
                line = u.HoeCarveLine()
                nature.put(line, points=[u.Vector(*p.to_ue(*q[:2]), q[2] - 35.0) for q in current],
                           half_width_cm=450.0, slope_cm=650.0)
                carves.append(line)
            current = []
    if not carves:
        return 0
    sketch = cs.Sketch()
    grid = cradle.grid(sketch, production=True)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not u.HoeWorldBuilderLibrary.shape_landscape(world, cradle.LAYER_ASSET, grid, carves, []):
        raise RuntimeError("Could not shape the exterior spline corridor for " + p.code)
    return len(carves)


def cut_tunnels(p, route, grid):
    strokes = []
    current = []
    for segment in route["segments"] + [None]:
        tunnel = segment is not None and segment["mode"] == "tunnel"
        if tunnel:
            if not current:
                current = [segment["a"]]
            current.append(segment["b"])
        elif current:
            if len(current) >= 2:
                stroke = u.HoeTrackStroke()
                stroke.set_editor_property("points", [u.Vector2D(*p.to_ue(*q[:2])) for q in current])
                # The production Landscape has 16 m vertices. A 3.3 m stroke can
                # miss them entirely, leaving render/collision triangles over the arch.
                # Cut every neighbouring vertex that can own such a triangle.
                stroke.set_editor_property("half_width_cm", max(330.0, grid.quad_cm * 0.95))
                stroke.set_editor_property("strength", 1.0)
                strokes.append(stroke)
            current = []
    changed = u.HoeWorldBuilderLibrary.cut_landscape_holes(
        u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(), grid, strokes, False) if strokes else 0
    if changed < 0:
        raise RuntimeError("Landscape visibility cutting failed for " + p.code)
    return {"runs": len(strokes), "changed_mask_cells": changed}


def restore_legacy_tunnels(p, grid):
    """Close only visibility cuts belonging to the superseded approach."""
    old = p.engineering.get("approach", {})
    strokes, current = [], []
    for segment in old.get("segments", []) + [None]:
        tunnel = segment is not None and segment.get("mode") == "tunnel"
        if tunnel:
            if not current:
                current = [segment["a"]]
            current.append(segment["b"])
        elif current:
            if len(current) >= 2:
                stroke = u.HoeTrackStroke()
                stroke.set_editor_property("points", [u.Vector2D(*p.to_ue(*q[:2])) for q in current])
                stroke.set_editor_property("half_width_cm", max(330.0, grid.quad_cm * 0.95))
                stroke.set_editor_property("strength", 1.0)
                strokes.append(stroke)
            current = []
    changed = u.HoeWorldBuilderLibrary.cut_landscape_holes(
        u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(), grid, strokes, True) if strokes else 0
    if changed < 0:
        raise RuntimeError("Could not restore the superseded tunnel mask for " + p.code)
    return {"runs": len(strokes), "restored_mask_cells": changed}


def shape_village_and_route(p, route):
    """Shape the approach first, then its measured inhabited terrace.

    Two crossed diagonal carves cover the surveyed 40 x 40 m square. Their
    10 m feather is local; neither the railway bed nor the station is a target.
    """
    carves, current = [], []
    for segment in route["segments"] + [None]:
        exterior = segment is not None and segment["mode"] == "exterior"
        if exterior:
            if not current:
                current = [segment["a"]]
            current.append(segment["b"])
        elif current:
            if len(current) >= 2:
                line = u.HoeCarveLine()
                nature.put(line, points=[u.Vector(*p.to_ue(*q[:2]), q[2] - 35.0) for q in current],
                           half_width_cm=450.0, slope_cm=650.0)
                carves.append(line)
            current = []
    level = float(p.engineering["village_level_cm"])
    half = math.hypot(20.0, 20.0) * 50.0  # 14.142 m: two diagonals cover the square
    for diagonal in ([(40.0, 20.0), (80.0, 60.0)], [(40.0, 60.0), (80.0, 20.0)]):
        line = u.HoeCarveLine()
        nature.put(line, points=[u.Vector(*p.to_ue(*q), level) for q in diagonal],
                   half_width_cm=half, slope_cm=1000.0)
        carves.append(line)
    strokes = [nature.stroke([p.to_ue(*q) for q in pts], half * 100.0, 0.95)
               for pts, half in p.engineering["village"]["streets"]]
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    grid = cradle.grid(cs.Sketch(), production=True)
    if not u.HoeWorldBuilderLibrary.shape_landscape(world, cradle.LAYER_ASSET, grid, carves, strokes):
        raise RuntimeError("Could not shape the inhabited terrace for " + p.code)
    return {"exterior_carves": len(carves) - 2, "terrace_diagonals": 2, "street_strokes": len(strokes)}


def make_hamlet(p):
    spec = p.engineering["village"]
    h = east.st.Plan(p.code + "_Hamlet", p.title + " — жилой квартал", "wayside", 1, 0)
    h.place(p.origin, p.angle, p.flip)
    h.items = [tuple(i) for i in spec["items"]]
    h.streets = [([tuple(q) for q in pts], half) for pts, half in spec["streets"]]
    half = math.hypot(20.0, 20.0) / 2.0
    h.pads = [([(40.0, 20.0), (80.0, 60.0)], half, spec["slope_m"]),
              ([(40.0, 60.0), (80.0, 20.0)], half, spec["slope_m"])]
    h.levels = [float(spec["level_cm"])]
    h.level = h.levels[0]
    h.water = -4500.0
    bad = h.check()
    if bad:
        raise RuntimeError(p.code + " hamlet plan: " + "; ".join(bad))
    return h


def load_village_meshes(hamlets):
    required = {i[0] for h in hamlets.values() for i in h.items}
    required |= {i[0] + "_In" for h in hamlets.values() for i in h.items if i[0] in east.town.HOUSE}
    skipped = set(east.town.ACTORS) | {"Foe", "Shard"}
    missing_names = sorted(k for k in required if k not in skipped and not k.startswith("Raw") and k not in east.town.PATHS)
    if missing_names:
        raise RuntimeError("No hamlet mesh path for: " + ", ".join(missing_names))
    meshes = {k: u.EditorAssetLibrary.load_asset(east.town.PATHS[k]) for k in required
              if k not in skipped and not k.startswith("Raw")}
    missing = sorted(k for k, v in meshes.items() if v is None)
    if missing:
        raise RuntimeError("Missing hamlet mesh assets: " + ", ".join(missing))
    for kind in sorted(k for k in required if k in east.town.HOUSE):
        east.town.bm.shell(east.town.HOUSE[kind])
    return meshes


def build_route(p, route, assets, ground):
    batches = {name: [] for name in ("Stairs", "Cobble", "Tunnel", "RailLeft", "RailRight", "Support", "Footing")}
    landings, chambers, lights = [], [], []
    for segment in route["segments"]:
        a, b = segment["a"], segment["b"]
        run, rise = segment["run_cm"], segment["rise_cm"]
        ax, ay = p.to_ue(*a[:2])
        length3 = math.sqrt(run * run + (b[2] - a[2]) ** 2)
        pitch = math.degrees(math.atan2(b[2] - a[2], run))
        if segment["surface"] == "stairs":
            x, y = p.to_ue(segment["u"], segment["v"])
            batches["Stairs"].append(transform((x, y, segment["z"]), segment["yaw"], 0.0,
                                               (run / 100.0, 1.0, max(0.001, rise / 100.0))))
        elif segment["surface"] == "cobble":
            batches["Cobble"].append(transform((ax, ay, a[2]), segment["direction_yaw"], pitch,
                                               (length3 / 100.0, 1.0, 1.0)))
        if segment["mode"] == "tunnel":
            batches["Tunnel"].append(transform((ax, ay, a[2]), segment["direction_yaw"], pitch,
                                               (length3 / 100.0, 1.0, 1.0)))
        for key, flag in (("RailLeft", "rail_left"), ("RailRight", "rail_right")):
            if segment[flag] and segment["surface"] in ("stairs", "cobble"):
                batches[key].append(transform((ax, ay, a[2]), segment["direction_yaw"], pitch,
                                              (length3 / 100.0, 1.0, 1.0)))
        if segment["mode"] == "exterior" and segment["surface"] == "stairs" and segment["index"] % 2 == 0:
            dx, dy = b[0] - a[0], b[1] - a[1]
            nx, ny = -dy / (run / 100.0), dx / (run / 100.0)
            for side in (-1.0, 1.0):
                su = (a[0] + b[0]) * 0.5 + side * 1.4 * nx
                sv = (a[1] + b[1]) * 0.5 + side * 1.4 * ny
                sx, sy = p.to_ue(su, sv)
                top = (a[2] + b[2]) * 0.5 - 22.0
                floor = ground(sx, sy)
                if top - floor >= 40.0:
                    height = top - floor + 20.0
                    batches["Support"].append(transform((sx, sy, top), segment["direction_yaw"],
                                                        scale=(1.0, 1.0, height / 100.0)))
                    batches["Footing"].append(transform((sx, sy, floor + 8.0), segment["direction_yaw"]))

    for platform in route["platforms"]:
        px, py = p.to_ue(platform["u"], platform["v"])
        x, y = offset_xy(px, py, platform["yaw"], 200.0)
        if platform["kind"] == "chamber":
            chambers.append(transform((x, y, platform["z"]), platform["yaw"]))
            lights.append((px, py, platform["z"] + 390.0))
        else:
            landings.append(transform((x, y, platform["z"]), platform["yaw"], scale=(4.0, 1.0, 1.0)))
            for key, flag in (("RailLeft", "rail_left"), ("RailRight", "rail_right")):
                if platform[flag]:
                    batches[key].append(transform((x, y, platform["z"]), platform["yaw"],
                                                  scale=(4.0, 1.0, 1.0)))

    # Only the two ends of continuous tunnel runs receive portals.
    segments = route["segments"]
    portals = []
    for i, segment in enumerate(segments):
        if segment["mode"] != "tunnel":
            continue
        segment_pitch = math.degrees(math.atan2(segment["b"][2] - segment["a"][2], segment["run_cm"]))
        for at, yaw, pitch, boundary in ((segment["a"], segment["direction_yaw"], segment_pitch, i == 0 or segments[i - 1]["mode"] != "tunnel"),
                                        (segment["b"], segment["direction_yaw"] + 180.0, -segment_pitch, i + 1 == len(segments) or segments[i + 1]["mode"] != "tunnel")):
            if boundary:
                x, y = p.to_ue(*at[:2])
                portals.append(transform((x, y, at[2]), yaw, pitch))

    def batch(suffix, mesh_name, transforms, collision=True):
        if not transforms:
            return 0
        first = transforms[0].translation
        actor = base.place_instances(assets[mesh_name], p.code + "_MountainPath_" + suffix, "",
                                     [(first.x, first.y, 0.0, 1.0)], collision)
        east.own(actor, p.code)
        component = actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)[0]
        component.clear_instances()
        component.set_collision_profile_name("BlockAll" if collision else "NoCollision")
        component.add_instances(transforms, False, True)
        if component.get_instance_count() != len(transforms):
            raise RuntimeError("HISM count mismatch in " + actor.get_actor_label())
        return len(transforms)

    counts = {}
    for suffix, mesh_name, collision in (("Stairs", "SM_West_MountainStair", True),
                                        ("Cobble", "SM_West_MountainCobble", True),
                                        ("Tunnel", "SM_West_MountainTunnel", True),
                                        ("Chamber", "SM_West_MountainChamber", True),
                                        ("Landing", "SM_West_MountainLanding", True),
                                        ("Portal", "SM_West_MountainTunnelPortal", True),
                                        ("RailLeft", "SM_West_MountainRailLeft", False),
                                        ("RailRight", "SM_West_MountainRailRight", False),
                                        ("Support", "SM_West_MountainSupport", True),
                                        ("Footing", "SM_West_MountainFooting", True)):
        rows = {"Chamber": chambers, "Landing": landings, "Portal": portals}.get(suffix, batches.get(suffix, []))
        counts[suffix.lower()] = batch(suffix, mesh_name, rows, collision)
    for i, at in enumerate(lights):
        light = east.own(base.spawn(u.PointLight, p.code + "_MountainPath_ChamberLight_%02d" % i, "", at), p.code)
        component = light.point_light_component
        component.set_mobility(u.ComponentMobility.MOVABLE)
        component.set_intensity_units(u.LightUnits.CANDELAS)
        component.set_intensity(80.0)
        component.set_light_color(u.LinearColor(1.0, 0.58, 0.25, 1.0))
        component.set_attenuation_radius(950.0)
        component.set_cast_shadows(False)
    counts["lights"] = len(lights)
    return counts


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != east.MAP:
        raise RuntimeError("Open Province_West before spline construction")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before spline construction")
    request = json.loads((SAVED / "HoeMountainSplineRequest.json").read_text(encoding="utf-8"))
    allow = bool(request.get("allow_build", False))
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    rows = {p["code"]: p for p in source["plans"]}
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    descs_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = descs_value[1] if isinstance(descs_value, tuple) else descs_value
    load = [d.get_editor_property("guid") for d in descs
            if any(str(d.get_editor_property("label")).startswith(code + "_") for code in CODES)]
    u.WorldPartitionBlueprintLibrary.load_actors(load)
    current = actors.get_all_level_actors()
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("The verified 188-record railway is not loaded")
    land = east.find_land()
    heights = east.Heights(land)
    stations = {str(a.get_editor_property("station_title")): a for a in current if isinstance(a, u.HoeStationHub)}
    plans, routes, hamlets = {}, {}, {}
    protected_xy = []
    for code in CODES:
        p = east.restore(rows[code])
        if p.title not in stations:
            raise RuntimeError("Missing station " + p.title)
        dock = u.MathLibrary.transform_location(stations[p.title].get_actor_transform(), u.Vector(-2000, 545, 0))
        route = mountain_spline.design(p, heights.get)
        hamlets[code] = make_hamlet(p)
        for a in current:
            label = a.get_actor_label()
            if label.startswith(code + "_") and isinstance(a, u.StaticMeshActor) and not any(
                    label.startswith(code + "_" + prefix) for prefix in ("MountainPath_", "StationStair_", "Retaining_", "Palisade", "Stump", "Hamlet_")):
                protected_xy.append((a.get_actor_location().x, a.get_actor_location().y))
        ulo, uhi = p.engineering.get("track_u", p.engineering["station_u"])
        protected_xy += [p.to_ue(ulo + (uhi - ulo) * k / 16.0, -5.45) for k in range(17)]
        plans[code], routes[code] = p, route
    village_meshes = load_village_meshes(hamlets)
    before = heights.sample(protected_xy)
    summary = [{k: routes[c][k] for k in ("length_m", "delta_cm", "max_grade", "max_flight_rise_cm",
               "tunnel_segments", "cobble_segments", "stair_segments", "landings", "chambers")} | {"code": c} for c in CODES]
    if not allow:
        result = {"status": "preflight_passed_no_changes", "plans": summary, "protected_samples": len(protected_xy),
                  "village_meshes_loaded": len(village_meshes),
                  "villages": [{"code": c, "homes": len(hamlets[c].houses()), "items": len(hamlets[c].items),
                                "pad_size_m": [40.0, 40.0], "level_cm": hamlets[c].levels[0]} for c in CODES]}
        (SAVED / "HoeMountainSplineBuild.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False))
        return
    if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
        raise RuntimeError("Could not save spline recovery point")
    (SAVED / "HoeEastSettlementPlan.before_spline.json").write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")
    hole_material = prepare_hole_material(land)
    assets = walkway.build(only=set(MESHES))
    for actor in list(actors.get_all_level_actors()):
        label = actor.get_actor_label()
        if any(label.startswith(code + "_MountainPath_") or label.startswith(code + "_StationStair_")
               or label.startswith(code + "_Hamlet_") for code in CODES):
            if not actor.actor_has_tag(east.TAG) or not actors.destroy_actor(actor):
                raise RuntimeError("Refusing to remove an unowned old path or hamlet actor " + label)
    east.town.mark = east.own
    grid = cradle.grid(cs.Sketch(), production=True)
    reports = []
    for code in CODES:
        p, route = plans[code], routes[code]
        restored = restore_legacy_tunnels(p, grid)
        shaping = shape_village_and_route(p, route)
        # Re-read modified terrain for foundations and correct support lengths.
        ground = east.Heights(land)
        holes = cut_tunnels(p, route, grid)
        counts = build_route(p, route, assets, ground.get)
        pad_xy = [p.to_ue(60 + du, 40 + dv) for du in (-20, 0, 20) for dv in (-20, 0, 20)]
        pad_heights = ground.sample(pad_xy)
        pad_error = max(abs(z - float(p.engineering["village_level_cm"])) for z in pad_heights)
        if pad_error > 100.0:
            raise RuntimeError("Village terrace did not flatten sufficiently in %s: %.2f cm" % (code, pad_error))
        base.height = ground.get
        east.town.build_plan(hamlets[code], village_meshes, ground.get)
        hamlet_actors = [a for a in actors.get_all_level_actors()
                         if a.actor_has_tag(east.TAG) and a.get_actor_label().startswith(hamlets[code].code + "_")]
        if len(hamlet_actors) < len(hamlets[code].items):
            raise RuntimeError("Hamlet actor count is unexpectedly low for " + code)
        p.engineering["stair_v"] = [route["top"][1], route["bottom"][1]]
        p.engineering["approach"] = route
        p.approach = route
        rows[code] = plan_schema.export(p)
        reports.append({"code": code, "legacy_tunnel_restoration": restored, "shaping": shaping,
                        "holes": holes, "instances": counts, "hamlet_actors": len(hamlet_actors),
                        "hamlet_homes": len(hamlets[code].houses()), "pad_max_error_cm": pad_error})
    after = heights.sample(protected_xy)
    delta = max((abs(a - b) for a, b in zip(before, after)), default=0.0)
    if delta > 2.0 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Protected railway/foundation heights changed by %.3f cm" % delta)
    if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
        raise RuntimeError("Could not save the completed spline paths")
    source["plans"] = list(rows.values())
    (SAVED / "HoeEastSettlementPlan.json").write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {"status": "saved_requires_bidirectional_playtest", "plans": reports, "protected_samples": len(protected_xy),
              "max_protected_height_change_cm": delta, "network_records": 188, "hole_material": hole_material}
    (SAVED / "HoeMountainSplineBuild.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
