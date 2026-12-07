#!/usr/bin/env python3
"""Stitch province tiles into one world map.

Each tile is an RGBA PNG; its alpha is the exact province mask. Masks of all
provinces partition the land without gaps/overlaps, so placing every tile at
its `offset_px` from provinces.json reproduces the whole map.

Usage: python stitch_provinces.py [--out world.png] [--sea R,G,B] [--scale 0.5]
Requires: Pillow.
"""
import argparse, json, os
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.join(here, "world_stitched.png"))
ap.add_argument("--sea", default="196,205,206", help="background RGB")
ap.add_argument("--scale", type=float, default=1.0, help="output scale")
a = ap.parse_args()

man = json.load(open(os.path.join(here, "provinces.json"), encoding="utf-8"))
W, H = man["canvas_px"]
canvas = Image.new("RGBA", (W, H), tuple(int(v) for v in a.sea.split(",")) + (255,))
missing = []
for p in man["provinces"]:
    tile = p.get("tile")
    if not tile or not os.path.exists(os.path.join(here, tile)):
        missing.append(p["id"]); continue
    im = Image.open(os.path.join(here, tile)).convert("RGBA")
    canvas.alpha_composite(im, tuple(p["offset_px"]))
if a.scale != 1.0:
    canvas = canvas.resize((int(W * a.scale), int(H * a.scale)), Image.LANCZOS)
canvas.convert("RGB").save(a.out)
print("saved", a.out, "missing:", ",".join(missing) or "none")
