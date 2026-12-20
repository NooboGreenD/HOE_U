"""Archived East helpers. The old prepare_east_fill writer is disabled."""
import math

GRADE = 0.02499
SEA = -4500.0
MIN_RAIL = SEA + 600.0

def length3(a, b):
    return math.dist(a, b)

def smooth(values, points, first, last):
    """Clamp a ground-following profile to an exact two-ended grade envelope."""
    out = list(values)
    for _ in range(3):
        pre = [0.0]
        for z in out:
            pre.append(pre[-1] + z)
        out = [(pre[min(len(out), i + 11)] - pre[max(0, i - 10)]) /
               (min(len(out), i + 11) - max(0, i - 10)) for i in range(len(out))]
    distance = [0.0]
    for a, b in zip(points, points[1:]):
        distance.append(distance[-1] + math.dist(a[:2], b[:2]))
    total = distance[-1]
    if abs(last - first) > GRADE * total + 0.01:
        raise RuntimeError("Endpoint elevations are infeasible: %.3f > %.3f" %
                           (abs(last - first), GRADE * total))
    for i, run in enumerate(distance):
        lower = max(MIN_RAIL, first - GRADE * run, last - GRADE * (total - run))
        upper = min(first + GRADE * run, last + GRADE * (total - run))
        if lower > upper + 0.01:
            raise RuntimeError("Empty rail grade envelope at point %d" % i)
        out[i] = min(max(out[i], lower), max(lower, upper))
    out[0], out[-1] = first, last
    # Clipping alone does not make an arbitrary sampled curve Lipschitz.
    # Project adjacent samples until every segment satisfies the same limit.
    for _ in range(max(32, 2 * len(out))):
        largest_change = 0.0
        for i in range(1, len(out)):
            step = max(0.01, math.dist(points[i - 1][:2], points[i][:2]))
            value = min(max(out[i], out[i - 1] - GRADE * step), out[i - 1] + GRADE * step)
            largest_change = max(largest_change, abs(value - out[i]))
            out[i] = value
        out[-1] = last
        for i in range(len(out) - 2, -1, -1):
            step = max(0.01, math.dist(points[i][:2], points[i + 1][:2]))
            value = min(max(out[i], out[i + 1] - GRADE * step), out[i + 1] + GRADE * step)
            largest_change = max(largest_change, abs(value - out[i]))
            out[i] = value
        out[0] = first
        if largest_change < 0.0001:
            break
    observed = max((abs(out[i + 1] - out[i]) /
                    max(0.01, math.dist(points[i][:2], points[i + 1][:2]))
                    for i in range(len(out) - 1)), default=0.0)
    if observed > GRADE + 0.00001:
        raise RuntimeError("Rail profile did not converge to 2.5 percent: %.6f" % observed)
    return out

def nearest_along(line, q):
    best = None
    run = 0.0
    for i, (a, b) in enumerate(zip(line["points"], line["points"][1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = 0.0 if not l2 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / l2))
        p = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])]
        d = math.dist(p[:2], q[:2])
        if best is None or d < best[0]:
            best = (d, p, run + math.sqrt(l2) * t)
        run += math.sqrt(l2)
    return best

if __name__ == "__main__":
    raise RuntimeError('Retired East workflow: prepare_east_fill. Do not regenerate the obsolete Cradle data.')
