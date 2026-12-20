#!/usr/bin/env python3
"""Legacy East helpers. The old production writer has been retired."""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import cradle_sketch as cs  # noqa: E402
import build_west_nature as nature  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402

MAP = "/Game/HOE/Maps/Province_West"
DIR = "/Game/HOE/World/Cradle"
MAP_ASSET = DIR + "/BM_Cradle_Nature"
GRAPH_ASSET = DIR + "/PCG_Cradle_Nature"
VOLUME_LABEL = "Nature_Cradle"
PROVINCES = ["E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "E10", "E11", "E12", "E13", "E14", "E15"]
BIOME = {code: 1 << index for index, code in enumerate(PROVINCES)}
BARE = 1 << 30
N, A = nature.N, nature.A
M = 100.0


def to_world(p, q):
    c, s = math.cos(p["angle"]), math.sin(p["angle"])
    u0, v = q[0], q[1] * p["flip"]
    return p["origin"][0] + 100 * (u0 * c - v * s), p["origin"][1] + 100 * (u0 * s + v * c)


def in_lake(t, x, y, margin=1.12):
    for (cx, cy), a, b, turn, _ in t.lakes:
        dx, dy = x - cx, y - cy
        u0 = dx * math.cos(turn) + dy * math.sin(turn)
        v = -dx * math.sin(turn) + dy * math.cos(turn)
        if math.hypot(u0 / a, v / b) < margin:
            return True
    return False


def cover_and_biomes(t, heights):
    forest, kinds, water = [], [], []
    # Low, open and cultivated provinces deliberately never receive a forest layer.
    cover = {"E01": 0.72, "E02": 0.0, "E03": 0.58, "E04": 0.0, "E05": 0.52,
             "E06": 0.20, "E07": 0.10, "E08": 0.24, "E10": 0.12, "E11": 0.09,
             "E12": 0.0, "E13": 0.16, "E14": 0.0, "E15": 0.025}
    for index, (x, y) in enumerate(t.points()):
        code = t.code[index]
        h = float(heights[index])
        if code not in BIOME or h < nature.wt.SEA + 90 or in_lake(t, x, y):
            kinds.append(BARE)
            forest.append(0.0)
            water.append(nature.wt.SEA)
            continue
        kinds.append(PROVINCES.index(code))
        water.append(nature.wt.SEA)
        noise = nature.wt.fbm(x / 105000.0, y / 105000.0, 3, 861)
        amount = max(0.0, min(1.0, cover[code] + 0.18 * (noise - 0.5)))
        if code == "E01":
            # Snowfields and exposed high ridges remain open, valleys carry larch.
            snowline = cs.SNOW_M[code] * 100 + nature.wt.SEA
            amount *= max(0.0, min(1.0, (snowline + 12000 - h) / 35000.0))
        if code == "E03" and nature.wt.fbm(x / 24000, y / 24000, 2, 864) > 0.66:
            amount *= 0.06  # old burns and open log-driving clearings
        if code == "E07":
            # Long, sparse shelterbelts between the worked fields, not a closed forest.
            belt = abs(math.sin(x / 78000.0 + 0.35 * math.sin(y / 115000.0)))
            amount = 0.62 if belt < 0.055 else 0.0
        if code == "E13" and min(cs.to_line((x, y), line) for line in t.rift) < cs.RIFT_HALF * 100 * 4.5:
            amount = 0.0
        forest.append(amount)
    return forest, kinds, water


def obstacles(t, network, plans):
    blocks = []
    for line in network.get_editor_property("lines"):
        pts = [(p.x, p.y) for p in line.get_editor_property("points")]
        if len(pts) > 1:
            blocks.append(nature.stroke(pts, 1050))
    for line, half, _ in t.rivers:
        blocks.append(nature.stroke(line, half + 650))
    for line in t.rift:
        blocks.append(nature.stroke(line, cs.RIFT_HALF * 100 * 3.2 + 700))
    for (cx, cy), a, b, turn, _ in t.lakes:
        # A dense diameter ladder marks the whole basin, not just its outline.
        steps = max(8, int(2 * b / 1500))
        for k in range(steps + 1):
            v = -b + 2 * b * k / steps
            half_a = a * math.sqrt(max(0.0, 1 - (v / b) ** 2))
            u0, v0 = -half_a, v
            u1, v1 = half_a, v
            pts = [(cx + u0 * math.cos(turn) - v0 * math.sin(turn), cy + u0 * math.sin(turn) + v0 * math.cos(turn)),
                   (cx + u1 * math.cos(turn) - v1 * math.sin(turn), cy + u1 * math.sin(turn) + v1 * math.cos(turn))]
            blocks.append(nature.stroke(pts, 500))
    for center, radius in t.craters + [t.glotka]:
        blocks.append(nature.stroke([center], radius + 700))
    for p in plans:
        for pts, half in p["clear"]:
            blocks.append(nature.stroke([to_world(p, q) for q in pts], half * M + 300))
        for pts, half in p["streets"]:
            blocks.append(nature.stroke([to_world(p, q) for q in pts], half * M + 250))
        for pts, half, _ in p["pads"]:
            blocks.append(nature.stroke([to_world(p, q) for q in pts], half * M + 350))
        for line in p["links"]:
            blocks.append(nature.stroke(line, 650))
        for kind, u0, v, _ in p["items"]:
            blocks.append(nature.stroke([to_world(p, (u0, v))], 450 if kind.startswith("Raw") else 650))
    return blocks


def plant(code, place, step, salt, fill=1.0, clear=250, scale=(0.75, 1.2), slope=0.9, footprint=0, server=False):
    return dict(biomes=BIOME[code], place=place, step_cm=step, salt=salt, fill=fill, min_clear_cm=clear,
                min_scale=scale[0], max_scale=scale[1], tilt=2.5, follow_slope=0.75, max_slope=slope,
                footprint_cm=footprint, on_server=server)


def tree_layers(code, meshes, salt, step=850, fill=0.8):
    middle = [(nature.P + "ForestMid_A", 1), (nature.P + "ForestMid_B", 1)] if code == "E01" else [(N + "SpruceMid_A", 1), (N + "SpruceMid_B", 1)]
    distant = [(nature.P + "ForestFar_A", 1), (nature.P + "ForestFar_B", 1)] if code == "E01" else [(N + "SpruceFar_A", 1), (N + "SpruceFar_B", 1)]
    return [(code + "Trees", 256, 620, plant(code, "FOREST", step, salt, fill, 450), meshes, dict(end=600)),
            (code + "Trunks", 64, 130, plant(code, "FOREST", step, salt, fill, 450, server=True), meshes, dict(solid=True, hidden=True)),
            (code + "MidForest", 1024, 3200, plant(code, "FOREST", 4000, salt + 1, fill, 200, (0.9, 1.12), 1.0, 1700),
             middle, dict(start=570, end=3000)),
            (code + "FarForest", 2048, 14000, plant(code, "FOREST", 12000, salt + 2, 0.65, 0, (0.9, 1.1), 1.1, 5800),
             distant, dict(start=2900, end=40000, shadow=False))]


def make_layers():
    larches = [(A + "Larch_A", 40), (A + "Larch_B", 28), (A + "Larch_C", 25), (A + "LarchDead", 7)]
    spruces = [(N + "Spruce_A", 45), (N + "Spruce_B", 30), (N + "Spruce_C", 25)]
    mixed = [(A + "Larch_A", 22), (N + "Spruce_A", 25), (N + "Oak_A", 20), (A + "LarchDead", 18), (N + "Oak_B", 15)]
    layers = tree_layers("E01", larches, 1000, 800, 0.85)
    layers += tree_layers("E03", mixed, 1100, 900, 0.75)
    layers += tree_layers("E05", spruces, 1200, 850, 0.80)
    for code, salt in (("E06", 1300), ("E10", 1400), ("E08", 1500), ("E07", 1550)):
        layers += [(code + "Groves", 256, 620, plant(code, "FOREST", 1400, salt, 0.55, 650, (0.65, 1.0)),
                    [(N + "Oak_A", 35), (N + "Oak_B", 25), (N + "Spruce_A", 25), (A + "Larch_B", 15)], dict(end=600)),
                   (code + "Trunks", 64, 130, plant(code, "FOREST", 1400, salt, 0.55, 650, (0.65, 1.0), server=True),
                    [(N + "Oak_A", 35), (N + "Oak_B", 25), (N + "Spruce_A", 25), (A + "Larch_B", 15)], dict(solid=True, hidden=True))]
    for code, salt, step, fill in (("E02", 1600, 140, 0.60), ("E04", 1700, 135, 0.65), ("E07", 1800, 180, 0.34),
                                   ("E11", 1900, 340, 0.20), ("E12", 2000, 130, 0.72), ("E14", 2100, 450, 0.20),
                                   ("E15", 2200, 950, 0.07)):
        layers += [(code + "Ground", 32, 64, plant(code, "ANYWHERE", step, salt, fill, 90, (0.65, 1.4), 0.85),
                    [(N + "Meadow", 1)], dict(end=60, shadow=False))]
    for code, salt, step, fill in (("E02", 2300, 850, 0.48), ("E11", 2400, 2800, 0.25), ("E14", 2500, 1700, 0.35), ("E15", 2600, 5200, 0.12)):
        layers += [(code + "Shrubs", 128, 230, plant(code, "OPEN", step, salt, fill, 250, (0.5, 1.0), 1.2),
                    [(N + "Heather_A", 40), (N + "Heather_B", 30), (N + "Shrub", 20), (A + "Rock_B", 10)], dict(end=210))]
    layers += [("E04_Reeds", 64, 130, plant("E04", "ANYWHERE", 420, 2700, 0.62, 90, (0.55, 1.05), 0.55),
                [(N + "Reeds", 1)], dict(end=125, shadow=False)),
               ("E04_ReedPatches", 256, 680, plant("E04", "ANYWHERE", 1600, 2710, 0.50, 500, (0.8, 1.2), 0.8),
                [(N + "ReedPatch", 1)], dict(start=105, end=660, shadow=False)),
               ("E13_Crooked", 256, 620, plant("E13", "FOREST", 1800, 2800, 0.4, 550, (0.35, 0.65), 1.1),
                [(A + "LarchDead", 40), (A + "Larch_C", 25), (N + "Spruce_C", 20), (A + "Stump", 15)], dict(end=600)),
               ("E11_Pines", 256, 620, plant("E11", "FOREST", 2400, 2900, 0.30, 600, (0.55, 0.85), 1.25),
                [(N + "Spruce_A", 40), (N + "Spruce_C", 35), (A + "LarchDead", 25)], dict(end=600))]
    for code, salt in (("E01", 3000), ("E03", 3100), ("E05", 3200), ("E11", 3300), ("E14", 3400), ("E15", 3500)):
        layers += [(code + "Rocks", 256, 620, plant(code, "ANYWHERE", 2600 if code != "E15" else 1700, salt, 0.42, 180, (0.7, 2.2), 1.5),
                    [(A + "Rock_A", 1), (A + "Rock_B", 1)], dict(end=600))]
    return layers


def main():
    raise RuntimeError("Legacy East generation retired. Do not reapply build_cradle_nature to Province_West.")


if __name__ == "__main__":
    main()
