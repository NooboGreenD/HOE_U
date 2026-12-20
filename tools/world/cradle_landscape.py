#!/usr/bin/env python3
"""Inputs and preflight checks for the production E01–E15 Landscape migration."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import cradle_sketch as cs
import east_terrain as et

CODES = tuple(f"E{i:02d}" for i in range(1, 16))
LEGACY_CEILING_CM = 150 * 32767 / 128


def prepare():
    east = et.Terrain()
    g = east.grid
    sketch = cs.Sketch((g.x0, g.y0, g.x0 + g.size[0], g.y0 + g.size[1]))

    def specialized(x, y):
        return east.ground(x, y) if east.coast(*east.p.to_map(x, y)) > -36 else et.DEPTH

    h = sketch.heights(specialized, integrate_e09=True, preserve_e09_shore=True)
    return sketch, east, h


def audit(s, h):
    """Measure all administrative land boundaries on the common 96 m source grid."""
    if len(h) != s.gw * s.gh or not all(math.isfinite(z) for z in h):
        raise ValueError("Incomplete or non-finite heightfield")
    pts = defaultdict(list)
    pairs = defaultdict(list)
    for k, code in enumerate(s.code):
        if code is None:
            continue
        pts[code].append(k)
        for v in (k + 1 if (k + 1) % s.gw else len(h), k + s.gw):
            if v < len(h) and s.code[v] and s.code[v] != code:
                pairs["/".join(sorted((code, s.code[v])))].append((abs(h[k] - h[v]), k, v))
    if set(pts) != set(CODES):
        raise ValueError("Missing provinces: " + repr(set(CODES) - set(pts)))
    if any(s.detail_weights[k] != 1 for k in pts["E09"]):
        raise ValueError("E09 must retain its detailed profile out to its boundary")

    def xy(k):
        return s.x0 + k % s.gw * cs.STEP, s.y0 + k // s.gw * cs.STEP

    region, probes = {}, {}
    for code in CODES:
        indices = pts[code]
        core = max(indices, key=lambda k: s.e09_distance[k] if code == "E09" else s.coast[k])
        values = [h[k] for k in indices]
        region[code] = {"land_samples": len(values), "min_m": min(values) / 100, "max_m": max(values) / 100,
                        "above_old_limit": sum(z > LEGACY_CEILING_CM for z in values)}
        probes[code] = list(xy(core))
    seams, seam_probes = {}, {}
    for name, values in sorted(pairs.items()):
        values.sort()
        seams[name] = {"count": len(values), "p95_m": values[int(0.95 * (len(values) - 1))][0] / 100, "max_m": values[-1][0] / 100}
        chosen = (values[0], values[len(values) // 2], values[-1])
        seam_probes[name] = [[xy(a), xy(b)] for _, a, b in chosen]
    reached = {"E01"}
    for _ in CODES:
        for pair in seams:
            a, b = pair.split("/")
            if a in reached or b in reached:
                reached.update((a, b))
    if reached != set(CODES):
        raise ValueError("Disconnected provincial mask adjacency: " + repr(set(CODES) - reached))
    if any(d["p95_m"] > 100 or d["max_m"] > 180 for d in seams.values()):
        raise ValueError("Sharp source boundary: " + repr({k: d for k, d in seams.items() if d["p95_m"] > 100 or d["max_m"] > 180}))

    e01 = {"west_crest": (96, 108), "gorge": (175, 135), "east_crest": (233, 122), "southern_foothills": (182, 338)}
    e01_points = {name: {"xy_cm": s.tile_ue("E01", tile), "source_m": h[s.cell(*s.tile_ue("E01", tile))] / 100} for name, tile in e01.items()}
    assert min(e01_points[p]["source_m"] for p in ("west_crest", "east_crest")) > LEGACY_CEILING_CM / 100
    assert e01_points["gorge"]["source_m"] < 300
    assert e01_points["southern_foothills"]["source_m"] < 350
    return {"origin_cm": [s.x0, s.y0], "span_cm": list(s.size), "coarse_samples": [s.gw, s.gh],
            "world_height_range_m": [min(h) / 100, max(h) / 100], "provinces": region, "source_seams": seams,
            "e01_landforms": e01_points, "province_probes_cm": probes, "seam_probes_cm": seam_probes}


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("report", type=Path, help="new JSON report; never overwritten")
    out = args.parse_args().report
    s, _, h = prepare()
    r = audit(s, h)
    with out.open("x", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(f"PASS {len(r['provinces'])} provinces, {len(r['source_seams'])} land borders, range {r['world_height_range_m']} m")
    print("E01", {name: round(record["source_m"], 1) for name, record in r["e01_landforms"].items()})
    print("Max source border jumps (m/96m)", {name: round(d["max_m"], 1) for name, d in sorted(r["source_seams"].items(), key=lambda item: -item[1]["max_m"])[:8]})


if __name__ == "__main__":
    main()
