#!/usr/bin/env python3
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
with (root / "HOE/Saved/HoeEastFillPlan.json").open(encoding="utf-8") as f:
    plan = json.load(f)
with (root / "HOE/Saved/HoeEastFillInspection.json").open(encoding="utf-8") as f:
    inspection = json.load(f)
print("Planned E09 returns:")
for line in plan["lines"]:
    if line["role"] == "e09_reverse":
        print(line["section"], line["next_section"], len(line["points"]), line["points"][0], line["points"][-1])
print("Inspected E09 pilot lines:")
for line in inspection["rail_networks"][0]["lines"]:
    if line["section"] in (200, 201, 202):
        print(line["section"], line["next_section"], len(line["points"]), line["points"][0], line["points"][-1])
print("Anchors:", plan["e09_anchors"])
platform_stations = {line.get("station") for line in plan["lines"] if line["role"] == "platform"}
print("Stations without platform:", [s["name"] for s in plan["stations"] if s["name"] not in platform_stations])
print("Duplicate platform stations:", sorted(name for name in platform_stations if sum(line.get("station") == name for line in plan["lines"]) != 1))
for source in ("E02_br", "E05_E08"):
    print("Source", source)
    for line in plan["lines"]:
        if line["source_line"] == source and line["role"] in ("main", "platform"):
            print(line["section"], line["next_section"], line["role"], line.get("station"), line["length_m_xy"], line["ref_points"][0], line["ref_points"][-1])
