"""Archived East helpers. The old plan_east_turnarounds writer is disabled."""
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "HOE/Saved/HoeEastStationAlignedPlan.json"
OUTPUT = ROOT / "HOE/Saved/HoeEastTurnaroundPlan.json"
REPORT = ROOT / "HOE/Saved/HoeEastTurnaroundValidation.json"
RADIUS = 100000.0  # measured minimum of the two cubic halves is about 149 m
MIN_RADIUS = 14000.0


def unit(a, b):
    length = math.dist(a[:2], b[:2])
    return ((b[0]-a[0])/length, (b[1]-a[1])/length)


def cubic(a, b, c, d, t):
    s = 1.0-t
    return [s*s*s*a[k]+3*s*s*t*b[k]+3*s*t*t*c[k]+t*t*t*d[k] for k in (0, 1)]


def radius(a, b, c):
    ab, bc, ca = math.dist(a, b), math.dist(b, c), math.dist(c, a)
    area2 = abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    return ab*bc*ca/area2 if area2 > 1e-6 else float("inf")


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def intersects(a, b, c, d):
    return cross(a, b, c)*cross(a, b, d) < -1e-5 and cross(c, d, a)*cross(c, d, b) < -1e-5


def loop(node, incoming, outgoing, side, lead_factor):
    d = incoming
    r = (-d[1]*side, d[0]*side)
    p0 = node[:2]
    p1 = [p0[k]+RADIUS*r[k] for k in (0, 1)]
    controls = [(p0, [p0[k]+lead_factor*RADIUS*d[k] for k in (0, 1)],
                 [p0[k]+RADIUS*(d[k]+r[k]) for k in (0, 1)], p1),
                (p1, [p1[k]-RADIUS*d[k] for k in (0, 1)],
                 [p0[k]-lead_factor*RADIUS*outgoing[k] for k in (0, 1)], p0)]
    points = []
    for a, b, c, end in controls:
        for i in range(96):
            points.append(cubic(a, b, c, end, i/96))
    points.append(p0)
    return [[p[0], p[1], node[2]] for p in points]


def crossing_count(points, lines, terminal):
    hits = 0
    segments = list(zip(points, points[1:]))
    for line in lines:
        for a, b in zip(line["points"], line["points"][1:]):
            if math.dist(a, terminal) < 0.01 or math.dist(b, terminal) < 0.01:
                continue
            if max(p[0] for p in points)+1 < min(a[0], b[0]) or min(p[0] for p in points)-1 > max(a[0], b[0]):
                continue
            if max(p[1] for p in points)+1 < min(a[1], b[1]) or min(p[1] for p in points)-1 > max(a[1], b[1]):
                continue
            hits += sum(intersects(c, d, a, b) for c, d in segments)
    return hits


def main():
    raise RuntimeError('Retired East workflow: plan_east_turnarounds. Do not regenerate the obsolete Cradle data.')


if __name__ == "__main__":
    main()
