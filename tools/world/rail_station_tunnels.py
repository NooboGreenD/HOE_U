"""Station-safe railway tunnel clipping in world centimetres.

The protected oriented rectangles include the entire platform, boarding steps,
track and seven metres beyond both platform ends.  Pure geometry: no Unreal calls.
"""
import math


def station_rectangle(hub, yaw_degrees, platform_length_m):
    """Return (centre_xy, heading_xy, xmin, xmax, ymin, ymax) for a HoeStationHub."""
    hx = math.cos(math.radians(yaw_degrees))
    hy = math.sin(math.radians(yaw_degrees))
    length = max(88.0, float(platform_length_m)) * 100.0
    # A 24 m mask on the 16 m Landscape grid selects the surrounding vertices.
    # Keep those vertices and their positive collision quads outside the platform.
    return (tuple(hub[:2]), (hx, hy), -length - 6400.0, 8600.0, -6400.0, 6400.0)


def to_local(point, rectangle):
    (cx, cy), (hx, hy), *_ = rectangle
    dx, dy = point[0] - cx, point[1] - cy
    return dx * hx + dy * hy, -dx * hy + dy * hx


def from_local(x, y, z, rectangle):
    (cx, cy), (hx, hy), *_ = rectangle
    return [cx + x * hx - y * hy, cy + x * hy + y * hx, z]


def inside_interval(a, b, rectangle):
    """Liang-Barsky intersection of a 3D segment with the protected XY rectangle."""
    _, _, xmin, xmax, ymin, ymax = rectangle
    ax, ay = to_local(a, rectangle)
    bx, by = to_local(b, rectangle)
    dx, dy = bx - ax, by - ay
    lo, hi = 0.0, 1.0
    for p, q in ((-dx, ax - xmin), (dx, xmax - ax), (-dy, ay - ymin), (dy, ymax - ay)):
        if abs(p) < 1e-12:
            if q < 0.0:
                return None
            continue
        t = q / p
        if p < 0.0:
            lo = max(lo, t)
        else:
            hi = min(hi, t)
        if lo > hi:
            return None
    return lo, hi


def interpolate(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]


def outside_runs(points, rectangles, minimum_length_cm=2000.0):
    """Clip every station rectangle out of a polyline, retaining exact elevations."""
    runs = []
    for a, b in zip(points, points[1:]):
        inside = []
        for rectangle in rectangles:
            interval = inside_interval(a, b, rectangle)
            if interval is not None:
                inside.append(interval)
        inside.sort()
        merged = []
        for lo, hi in inside:
            if merged and lo <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], hi)
            else:
                merged.append([lo, hi])
        start = 0.0
        pieces = []
        for lo, hi in merged:
            if lo > start:
                pieces.append((start, lo))
            start = max(start, hi)
        if start < 1.0:
            pieces.append((start, 1.0))
        for lo, hi in pieces:
            if (hi - lo) * math.dist(a, b) < 0.01:
                continue
            pa, pb = interpolate(a, b, lo), interpolate(a, b, hi)
            if runs and math.dist(runs[-1][-1], pa) < 0.01:
                runs[-1].append(pb)
            else:
                runs.append([pa, pb])
    return [run for run in runs if sum(math.dist(a, b) for a, b in zip(run, run[1:])) >= minimum_length_cm]


def group_runs(points):
    """Compatibility with the original EastFill tunnel_points grouping."""
    return points


def group_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))
