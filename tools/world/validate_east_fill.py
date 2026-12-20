#!/usr/bin/env python3
"""Validate the prepared eastern rail plan without modifying Unreal."""
import json
import math
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
with (ROOT / "HOE/Saved/HoeEastFillReady.json").open(encoding="utf-8") as f:
    plan = json.load(f)
with (ROOT / "HOE/Saved/HoeEastFillInspection.json").open(encoding="utf-8") as f:
    inspection = json.load(f)

issues = []
segments = []
for line in plan["lines"]:
    for index, (a, b) in enumerate(zip(line["points"], line["points"][1:])):
        horizontal = math.dist(a[:2], b[:2])
        grade = abs(b[2] - a[2]) / max(0.01, horizontal)
        segments.append((grade, line["title"], line["role"], line["section"], index, horizontal, a, b))
        if not all(math.isfinite(v) for v in a + b):
            issues.append(("non_finite", line["title"], index))
segments.sort(reverse=True, key=lambda item: item[0])
print("Top grades:")
for item in segments[:20]:
    print("grade=%.5f role=%s section=%s index=%s xy=%.4f title=%s" %
          (item[0], item[2], item[3], item[4], item[5], item[1]))
    print("  ", item[6], "->", item[7])

forward = {}
for line in plan["lines"]:
    if line["role"] in ("main", "platform", "turnaround"):
        key = (line["source_line"], tuple(line["points"][0][:2]), tuple(line["points"][-1][:2]))
        forward[key] = line
for line in plan["lines"]:
    if line["role"] == "reverse":
        key = (line["source_line"], tuple(line["points"][-1][:2]), tuple(line["points"][0][:2]))
        other = forward.get(key)
        if other is None:
            issues.append(("missing_forward", line["title"]))
        elif len(other["points"]) != len(line["points"]):
            issues.append(("reverse_count", line["title"]))
        else:
            error = max(math.dist(p, q) for p, q in zip(line["points"], reversed(other["points"])))
            if error > 0.01:
                issues.append(("reverse_points", line["title"], error))

for line in plan["lines"]:
    if line["role"] != "e09_reverse":
        continue
    section, next_section = ((201, 202) if line["section"] == 299 else (200, 201))
    old = next(l for l in inspection["rail_networks"][0]["lines"]
               if l["section"] == section and l["next_section"] == next_section)
    expected = list(reversed(old["points"]))
    if line["points"] != expected:
        issues.append(("e09_reverse_changed", line["title"]))

by_section = defaultdict(list)
graph = defaultdict(set)
reverse_graph = defaultdict(set)
for line in plan["lines"]:
    by_section[line["section"]].append(line)
    graph[line["section"]].add(line["next_section"])
    reverse_graph[line["next_section"]].add(line["section"])
for line in inspection["rail_networks"][0]["lines"]:
    if line["section"] >= 200:
        graph[line["section"]].add(line["next_section"])
        reverse_graph[line["next_section"]].add(line["section"])

for mode, network in (("from", graph), ("to", reverse_graph)):
    reached = {200}
    queue = deque([200])
    while queue:
        for nxt in network[queue.popleft()]:
            if nxt not in reached:
                reached.add(nxt)
                queue.append(nxt)
    required = set(graph) | set(reverse_graph)
    print("Reachability", mode, "200:", len(reached), "/", len(required))
    if reached != required:
        issues.append(("reachability", mode, sorted(required - reached)))

print("Validation:", plan["validation"])
print("Issues:", issues)
if issues or segments[0][0] > 0.0250001:
    raise SystemExit(1)
