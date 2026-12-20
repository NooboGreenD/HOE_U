#!/usr/bin/env python3
"""Read-only integrity audit for the Cradle province tiles and rail data.

Usage: python -B tools/world/cradle_audit.py

This command reads project data only. It does not import Unreal, write reports,
modify assets, or run either world builder.
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import cradle_sketch as cradle  # noqa: E402
import east_terrain as east_terrain  # noqa: E402

TILES = ROOT / "docs" / "assets" / "maps" / "provinces"
RAIL_JSON = TILES / "cradle_rail_network.json"
ATLAS_JSON = ROOT / "docs" / "world_atlas.json"
PROVINCES_JSON = TILES / "provinces.json"
RAIL_DOC = ROOT / "docs" / "28_cradle_rail_network.md"
EXPECTED = {f"E{i:02d}" for i in range(1, 16)}


def read_json(path: Path):
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def point_segment_distance(point, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    length_sq = dx * dx + dy * dy
    if length_sq <= 1e-12:
        return math.dist(point, a)
    t = max(0.0, min(1.0, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / length_sq))
    return math.dist(point, (a[0] + t * dx, a[1] + t * dy))


def nearest_route_distance(point, lines) -> float:
    best = math.inf
    for line in lines:
        points = line.get("pts", [])
        for a, b in zip(points, points[1:]):
            best = min(best, point_segment_distance(point, a, b))
    return best


def e09_boundary_deltas(sketch, terrain):
    """Compare adjacent height samples across the E09 raster edge before/after feathering."""
    width, height = sketch.gw, sketch.gh
    cache = {}

    def sample(index):
        if index not in cache:
            i, j = index % width, index // width
            x, y = sketch.x0 + i * cradle.STEP, sketch.y0 + j * cradle.STEP
            base = sketch.natural(x, y, index)
            map_point = terrain.p.to_map(x, y)
            target = terrain.ground(x, y) if terrain.coast(*map_point) > -36.0 else east_terrain.DEPTH
            weight = cradle.e09_blend_weight(sketch.e09_distance[index] * cradle.STEP, cradle.E09_BLEND_CM)
            cache[index] = base, cradle.blend_e09_height(base, target, weight)
        return cache[index]

    raw, blended = [], []
    for j in range(height):
        for i in range(width):
            index = j * width + i
            if sketch.code[index] != "E09":
                continue
            for ni, nj in ((i + 1, j), (i, j + 1)):
                if ni >= width or nj >= height:
                    continue
                neighbor = nj * width + ni
                if sketch.code[neighbor] == "E09":
                    continue
                a_raw, a_blended = sample(index)
                b_raw, b_blended = sample(neighbor)
                raw.append(abs(a_raw - b_raw))
                blended.append(abs(a_blended - b_blended))
    max_interior_cm = max(
        (distance * cradle.STEP for distance, code in zip(sketch.e09_distance, sketch.code) if code == "E09"),
        default=0.0,
    )
    return raw, blended, max_interior_cm


def doc_route_counts(path: Path) -> Counter:
    """Count named routes in the documentation table without treating its header as data."""
    counts = Counter()
    in_lines = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.startswith("## "):
            in_lines = raw.startswith("## 2.")
            continue
        if not in_lines or not raw.startswith("|") or raw.startswith("|---"):
            continue
        if "**Линия**" in raw or "**Маршрут**" in raw:
            continue
        # The fourth column of the table names the route kind.
        cols = [col.strip() for col in raw.strip().strip("|").split("|")]
        if len(cols) >= 3 and cols[0].lower() not in {"линия", "route"}:
            kind = cols[2].lower()
            counts["sea" if "морской" in kind else "rail"] += 1
    return counts


def audit() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    provinces = read_json(PROVINCES_JSON)
    atlas = read_json(ATLAS_JSON)
    tile_records = {item["id"]: item for item in provinces.get("provinces", [])}
    atlas_records = {item["id"]: item for item in atlas.get("provinces", [])}

    missing_records = sorted(EXPECTED - tile_records.keys())
    missing_atlas = sorted(EXPECTED - atlas_records.keys())
    if missing_records:
        errors.append("provinces.json missing: " + ", ".join(missing_records))
    if missing_atlas:
        errors.append("world_atlas.json missing: " + ", ".join(missing_atlas))

    tile_files = {path.stem for path in TILES.glob("E[0-9][0-9].png")}
    missing_tiles = sorted(EXPECTED - tile_files)
    if missing_tiles:
        errors.append("province PNGs missing: " + ", ".join(missing_tiles))

    expected_relief = EXPECTED - {"E09"}  # E09 has its dedicated detailed generator.
    missing_relief = sorted(expected_relief - set(cradle.RELIEF))
    extra_relief = sorted(set(cradle.RELIEF) - expected_relief)
    missing_biomes = sorted(EXPECTED - set(cradle.BIOMES))
    extra_biomes = sorted(set(cradle.BIOMES) - EXPECTED - {"E09"})
    if missing_relief or extra_relief:
        errors.append(f"RELIEF key mismatch; missing={missing_relief}, extra={extra_relief}")
    if missing_biomes or extra_biomes:
        errors.append(f"BIOMES key mismatch; missing={missing_biomes}, extra={extra_biomes}")
    if "E09" not in cradle.BIOMES:
        errors.append("BIOMES has no E09 profile for the shared-continent seam")

    # Decoding the source masks also verifies that each province has real land
    # pixels and that the runtime sketch can classify the same global tile set.
    e09_terrain = east_terrain.Terrain()
    e09_grid = e09_terrain.grid
    sketch = cradle.Sketch((e09_grid.x0, e09_grid.y0, e09_grid.x0 + e09_grid.size[0], e09_grid.y0 + e09_grid.size[1]))
    land_pixels: dict[str, int] = {}
    for code, (_ox, _oy, width, height, rows) in sketch.tiles.items():
        pixels = sum(1 for row in rows for x in range(width) if row[x * 4 + 3] > 127)
        land_pixels[code] = pixels
        if code in EXPECTED and pixels == 0:
            errors.append(f"{code}.png has no opaque land pixels")
    for code in sorted(EXPECTED):
        if code not in sketch.tiles:
            errors.append(f"sketch did not load tile {code}")

    raw_seam, blended_seam, e09_core_radius_cm = e09_boundary_deltas(sketch, e09_terrain)
    if not raw_seam:
        errors.append("E09 has no adjacent province-mask boundary samples")
    elif max(blended_seam) >= max(raw_seam):
        errors.append("E09 feather does not reduce the maximum adjacent boundary height delta")
    elif max(blended_seam) > 3000.0:
        warnings.append(f"E09 feathered seam still reaches {max(blended_seam) / 100:.1f} m between 96 m samples")
    if e09_core_radius_cm <= cradle.E09_BLEND_CM:
        errors.append("E09 feather leaves no full-weight core using the specialized terrain sampler")

    network = read_json(RAIL_JSON)
    lines = network.get("lines", [])
    stations = network.get("stations", [])
    ids = [line.get("id") for line in lines]
    duplicates = sorted(item for item, count in Counter(ids).items() if item is None or count > 1)
    if duplicates:
        errors.append("rail line IDs missing or duplicated: " + ", ".join(map(str, duplicates)))

    source_w, source_h = provinces.get("source_size", (0, 0))
    valid_kinds = {"main", "branch", "sea"}
    for line in lines:
        line_id = line.get("id", "<no-id>")
        pts = line.get("pts", [])
        if line.get("kind") not in valid_kinds:
            errors.append(f"{line_id}: invalid kind {line.get('kind')!r}")
        if len(pts) < 2:
            errors.append(f"{line_id}: fewer than two route points")
            continue
        if any(len(p) != 2 or not all(math.isfinite(float(v)) for v in p) for p in pts):
            errors.append(f"{line_id}: malformed or non-finite point")
            continue
        if source_w and source_h and any(not (0 <= p[0] < source_w and 0 <= p[1] < source_h) for p in pts):
            errors.append(f"{line_id}: point outside source map bounds {source_w}x{source_h}")

    station_names = [station.get("name") for station in stations]
    duplicate_stations = sorted(name for name, count in Counter(station_names).items() if name is None or count > 1)
    if duplicate_stations:
        errors.append("station names missing or duplicated: " + ", ".join(map(str, duplicate_stations)))

    stations_by_province: Counter[str] = Counter()
    for station in stations:
        name = station.get("name", "<no-name>")
        point = station.get("pt")
        if not isinstance(point, list) or len(point) != 2 or not all(math.isfinite(float(v)) for v in point):
            errors.append(f"{name}: malformed station coordinate")
            continue
        # Route JSON uses ref-04 coordinates; province masks use the stitched
        # canvas at the scale declared by provinces.json.
        tile = sketch.province_at(point[0] * provinces.get("scale", 1), point[1] * provinces.get("scale", 1))
        if tile is None:
            warnings.append(f"{name}: station point does not fall on a province mask")
        else:
            stations_by_province[tile] += 1
        distance = nearest_route_distance(point, lines)
        if distance > 3.0:
            warnings.append(f"{name}: nearest route is {distance:.1f} ref-04 px away")

    provinces_without_stations = sorted(code for code in EXPECTED if stations_by_province[code] == 0)
    if provinces_without_stations:
        warnings.append("no JSON station classified inside: " + ", ".join(provinces_without_stations))

    kinds = Counter(line.get("kind") for line in lines)
    documented = doc_route_counts(RAIL_DOC)
    if documented["rail"] != kinds["main"] + kinds["branch"] or documented["sea"] != kinds["sea"]:
        warnings.append(
            "route-count representation differs: docs table has "
            f"{documented['rail']} rail / {documented['sea']} sea rows; JSON has "
            f"{kinds['main'] + kinds['branch']} rail polylines "
            f"({kinds['main']} main + {kinds['branch']} branch) / {kinds['sea']} sea. "
            "Confirm whether named routes are intentionally split into polylines."
        )

    print("Cradle read-only data audit")
    print(f"  Province tiles: {len(EXPECTED)} expected; {len(EXPECTED & tile_files)} present")
    print(f"  Rail JSON: {len(lines)} polylines ({kinds['main']} main, {kinds['branch']} branch, {kinds['sea']} sea)")
    print(f"  Stations: {len(stations)}; per-province counts: " + ", ".join(f"{code}={stations_by_province[code]}" for code in sorted(EXPECTED)))
    print(f"  Opaque tile land pixels: {sum(land_pixels.get(code, 0) for code in EXPECTED):,}")
    if blended_seam:
        print(f"  E09 edge samples: {len(raw_seam)} adjacent pairs; max |height delta| {max(raw_seam) / 100:.1f} m raw -> {max(blended_seam) / 100:.1f} m feathered (radius {cradle.E09_BLEND_CM / 100000:.1f} km)")
        print(f"  E09 full-weight terrain core: max interior distance {e09_core_radius_cm / 100000:.2f} km")
    for warning in warnings:
        print("WARNING: " + warning)
    for error in errors:
        print("ERROR: " + error)
    if errors:
        print(f"FAIL: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"PASS: no structural errors; {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(audit())
