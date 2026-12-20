#!/usr/bin/env python3
"""Verify the production editor map in a new process after saving. No assets are saved here."""
import json
import math
import os
import sys
from pathlib import Path

import unreal as u  # type: ignore

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_cradle_sketch as build  # noqa: E402

LIB = u.HoeWorldBuilderLibrary
SAVED = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))


def sheet_at(world, xy, z):
    p = u.Vector(xy[0], xy[1], z)
    sheet = LIB.map_at_location(world, p)
    if not sheet:
        raise RuntimeError(f"No runtime map sheet at {xy}")
    art = str(sheet.get_editor_property("map_art"))
    texture = u.EditorAssetLibrary.load_asset("/Game/HOE/Art/UI/T_UI_" + art)
    if not texture:
        raise RuntimeError("No texture for " + art)
    origin, size = sheet.get_editor_property("map_origin"), sheet.get_editor_property("map_size")
    uv = [(xy[0] - origin.x) / size.x, (xy[1] - origin.y) / size.y]
    idx = sheet.find_district(p)
    districts = sheet.get_editor_property("districts")
    return {"sheet": art, "actor": sheet.get_actor_label(), "district": str(districts[idx].get_editor_property("id")) if idx >= 0 else None,
            "uv": uv, "texture": texture.get_path_name()}


def trace_z(world, xy, family):
    args = (world, u.Vector(*xy, 400000), u.Vector(*xy, -100000), u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False, [], u.DrawDebugTrace.NONE, True)
    # World-static object query returns all hits, so a bridge deck or dock above the
    # ground cannot hide the underlying Landscape collision from this check.
    trace_objects = getattr(u.SystemLibrary, "line_trace_multi_for_objects", None)
    if trace_objects:
        results = trace_objects(*args[:3], [u.ObjectTypeQuery.OBJECT_TYPE_QUERY1], *args[4:])
    else:
        results = u.SystemLibrary.line_trace_multi(*args)
    if isinstance(results, tuple) and len(results) == 2 and isinstance(results[0], bool):
        results = results[1]
    for hit in results or []:
        values = hit.to_tuple()
        actor = next((value for value in values if isinstance(value, u.LandscapeProxy)), None)
        if actor and actor.get_path_name() in family:
            return values[4].z
    return None


def run():
    out_path = SAVED / "Reports" / os.environ.get("HOE_CRADLE_VERIFY_REPORT", "cradle_integration_verify.json")
    if out_path.exists():
        raise RuntimeError("Report already exists: " + str(out_path))
    with (SAVED / "Reports/cradle_integration_build.json").open(encoding="utf-8") as f:
        r = json.load(f)
    with (SAVED / "Reports/cradle_integration_baseline_20261210.json").open(encoding="utf-8") as f:
        old = json.load(f)
    world, _, actors, _ = build.open_production()
    land = build.unique(actors, build.ROOT_LABEL, u.Landscape)
    roots = sorted(a.get_actor_label() for a in actors if isinstance(a, u.Landscape))
    if roots != sorted(["Landscape", "Landscape_Isles", build.ROOT_LABEL]):
        raise RuntimeError("Wrong map roots: " + repr(roots))
    landed = {a.get_path_name() for a in LIB.landscape_family(land)}
    known = {a.get_path_name() for a in actors if isinstance(a, u.Landscape) for a in LIB.landscape_family(a)}
    left = [a.get_path_name() for a in actors if isinstance(a, u.LandscapeProxy) and a.get_path_name() not in known]
    if left or any(a.get_actor_label() in build.WALLS for a in actors):
        raise RuntimeError("Legacy pieces/walls remain after reopen: " + repr(left))
    mesh = build.inspect_landscape(land, *r["components_xy"])
    p0 = build.xyz(land.get_actor_location())
    if math.dist(p0[:2], r["origin_cm"]) > 0.01:
        raise RuntimeError("Integrated origin changed on disk")
    if not u.EditorAssetLibrary.load_asset(build.LAYER_ASSET):
        raise RuntimeError("Cannot reload the dedicated Track layer")
    if land.get_editor_property("landscape_material").get_name() != build.MATERIAL_NAME:
        raise RuntimeError("Terrain material changed on reload")
    center = build.unique(actors, "Districts_Cradle", u.HoeDistrictMap)
    origin, span = center.get_editor_property("map_origin"), center.get_editor_property("map_size")
    if math.dist((origin.x, origin.y), r["origin_cm"]) > 0.01 or math.dist((span.x, span.y), r["span_cm"]) > 0.01:
        raise RuntimeError("MapCradle covers a different rectangle than the Landscape")

    e01 = r["e01_landforms"]
    ends = old["provinces"]["E01"]["run_endpoints_world_cm"]
    n = int(round(math.dist(*ends) / 9600)) + 1
    plateau = [tuple(a + (b - a) * i / (n - 1) for a, b in zip(*ends)) for i in range(n)]
    groups = {
        "provinces": {k: tuple(p) for k, p in r["province_probes_cm"].items()},
        "e01": {k: tuple(v["xy_cm"]) for k, v in e01.items()},
        "old_plateau": dict(enumerate(plateau)),
        "e09_detail": {i: tuple(row[0]) for i, row in enumerate(r["e09_edited_probes_cm"])},
        "seams": {f"{name}:{i}:{j}": tuple(p) for name, pairs in r["seam_probes_cm"].items()
                  for i, pair in enumerate(pairs) for j, p in enumerate(pair)},
    }
    points = list(dict.fromkeys(xy for group in groups.values() for xy in group.values()))
    zs = LIB.sample_saved_landscape(land, [u.Vector2D(*p) for p in points])
    ground = dict(zip(points, zs))
    if len(zs) != len(points) or not all(math.isfinite(z) for z in zs):
        raise RuntimeError("Missing saved height samples")
    check = {"world": world.get_path_name(), "roots": roots, "cradle_proxies": len(landed) - 1, "mesh": mesh,
             "scale": build.xyz(land.get_actor_scale3d()), "map_origin_cm": r["origin_cm"], "map_span_cm": r["span_cm"]}
    check["e01_landforms_m"] = {k: ground[p] / 100 for k, p in groups["e01"].items()}
    heights = [ground[p] for p in plateau]
    check["old_plateau_profile"] = {"length_m": math.dist(*ends) / 100, "distinct_samples_cm": len({round(z) for z in heights}),
                                     "min_m": min(heights) / 100, "max_m": max(heights) / 100,
                                     "samples_m": [round(z / 100, 3) for z in heights]}
    errors = []
    if len({round(z) for z in heights}) < n * 0.8 or max(heights) - min(heights) < 25000:
        errors.append("Legacy E01 plateau remains nearly flat")
    if min(check["e01_landforms_m"][k] for k in ("west_crest", "east_crest")) <= build.pipeline.LEGACY_CEILING_CM / 100:
        errors.append("E01 crests do not exceed the old import ceiling")
    check["seam_sample_deltas_m"] = {name: [abs(ground[tuple(a)] - ground[tuple(b)]) / 100 for a, b in pairs]
                                     for name, pairs in r["seam_probes_cm"].items()}
    check["e09_detail_drifts_cm"] = [abs(ground[p] - r["e09_edited_probes_cm"][i][1]) for i, p in groups["e09_detail"].items()]
    check["runtime_map_samples"] = {code: sheet_at(world, xy, ground[xy]) for code, xy in groups["provinces"].items()}
    for code, d in check["runtime_map_samples"].items():
        good = d["sheet"] == ("MapEast" if code == "E09" else "MapCradle")
        if not good or (code != "E09" and d["district"] != code.lower()) or not all(0 <= t <= 1 for t in d["uv"]):
            errors.append(f"Wrong runtime sheet or district for {code}: {d}")
    def province_of(record):
        if record["sheet"] == "MapEast":
            return "E09"
        return (record["district"] or "").upper() if record["sheet"] == "MapCradle" else record["sheet"]

    checked_seams = correct_seams = 0
    for pair, samples in r["seam_probes_cm"].items():
        for xy_a, xy_b in samples:
            points_at_edge = [tuple(xy_a), tuple(xy_b)]
            labels = {province_of(sheet_at(world, p, ground[p])) for p in points_at_edge}
            checked_seams += 1
            if labels == set(pair.split("/")):
                correct_seams += 1
            else:
                errors.append(f"Wrong district on boundary {pair}: {labels} at {points_at_edge}")
    check["runtime_map_boundary_pairs"] = {"passes": correct_seams, "total": checked_seams}
    check["west_map_sample"] = sheet_at(world, (0, 0), 0)
    sea = build.unique(actors, "Districts_Sea", u.HoeDistrictMap)
    spot = sea.get_editor_property("sea_points")[0]
    check["sea_map_sample"] = sheet_at(world, (spot.x, spot.y), build.cs.SEA)
    if check["west_map_sample"]["sheet"] != "MapWest" or check["sea_map_sample"]["sheet"] != "MapSea":
        errors.append("Existing west/sea sheet no longer resolves")
    probes = set(groups["provinces"].values()) | set(groups["seams"].values()) | set(groups["e01"].values())
    collisions = {xy: trace_z(world, xy, landed) for xy in sorted(probes)}
    missing = [p for p, z in collisions.items() if z is None]
    delta = [abs(z - ground[p]) for p, z in collisions.items() if z is not None]
    check["collision"] = {"probes": len(probes), "hits": len(delta), "max_delta_cm": max(delta, default=None), "misses_cm": missing}
    if missing or max(delta, default=0) > 400:
        errors.append(f"Collision does not match the saved landscape ({len(missing)} missing, max delta {max(delta, default=0):.1f} cm)")
    check["status"] = "FAIL" if errors else "PASS"
    check["errors"] = errors
    with out_path.open("x", encoding="utf-8") as f:
        json.dump(check, f, ensure_ascii=False, indent=2)
    build.log(f"reopen={check['status']} mesh={mesh}, collisions={len(delta)}/{len(probes)}, report={out_path}")
    if errors:
        raise RuntimeError("; ".join(errors))


if __name__ == "__main__":
    run()
