"""Read-only XY screening of C1 exported seeds, not live UE foliage validation."""
import argparse
import json
from collections import defaultdict, Counter
from pathlib import Path
from math import sin, cos, radians, floor

DATA = Path(__file__).resolve().parents[2] / "HOE/Saved/Zasevye"


def load(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8-sig"))


def inside(x, y, corners):
    hit = False
    for (a, b), (c, d) in zip(corners, corners[1:] + corners[:1]):
        if (b > y) != (d > y) and x < a + (c - a) * (y - b) / (d - b):
            hit = not hit
    return hit


def areas():
    # XY only. See w04_manor.footings and avenues.
    aprons = load("aprons")
    for i, (_, (x, y, _), yaw, scale, length, *_) in enumerate(load("blocks")):
        c, s = cos(radians(yaw)), sin(radians(yaw))
        def point(u, v):
            return x + c*u - s*v, y + s*u + c*v
        for kind, width, lo, hi in [
            ("house", 4.785*scale, -4.8515*scale, 4.8515*scale),
            ("porch", 1.3305, 4.78*scale, 4.78*scale+length)]:
            yield f"{kind}/{i:03}", [point(u, v) for u, v in
                                      [(-width, lo), (width, lo), (width, hi), (-width, hi)]]
        yield from strip(f"apron/{i:03}", [((a-.96*c,b-.96*s),(a+.96*c,b+.96*s))
            for a, b, *_ in aprons[i]])
    for name, pts in load("suburbways").items():
        yield from strip("road/"+name, [((x-sin(t)*w, y+cos(t)*w), (x+sin(t)*w, y-cos(t)*w))
                                         for x, y, t, w, *_ in pts])


def strip(name, rows):
    for (p, q), (r, s) in zip(rows, rows[1:]):
        yield name, [p, q, s, r]


def screen(source):
    index = defaultdict(list)
    for name, poly in areas():
        xx, yy = zip(*poly)
        for i in range(floor(min(xx)/10), floor(max(xx)/10)+1):
            for j in range(floor(min(yy)/10), floor(max(yy)/10)+1):
                index[i, j].append((name, poly))
    ox, oy, oz, angle = load("castle_grid")[0]
    c, s = cos(radians(angle)), sin(radians(angle))
    for kind, pts in load("seed_"+source).items():
        if kind == "Shale":
            continue
        for i, (a, b, z, *_) in enumerate(pts):
            x = ((a-ox)*c+(b-oy)*s)/100
            y = ((b-oy)*c-(a-ox)*s)/100
            hits = sorted({name for name, poly in index[floor(x/10), floor(y/10)]
                           if inside(x, y, poly)})
            if hits:
                yield dict(kind=kind, index=i, x=round(x,3), y=round(y,3),
                           z=round((z-oz)/100,3), areas=hits)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["Castle","Orchards","Demesne"])
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    matches = list(screen(args.source))
    print(json.dumps(matches if args.full else dict(source=args.source, points=len(matches),
        kinds=Counter(r["kind"] for r in matches),
        areas=Counter(a for r in matches for a in r["areas"])), indent=2))

