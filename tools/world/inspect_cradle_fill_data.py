#!/usr/bin/env python3
"""Compact read-only report for planning the production Cradle fill."""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "world"))
import settlements as st

with open(os.path.join(ROOT, "docs/assets/maps/provinces/cradle_rail_network.json"), encoding="utf-8") as f:
    data = json.load(f)
print("BUILDINGS", sorted(st.SIZE))
print("ROUTES")
for line in data["lines"]:
    if line["kind"] == "sea":
        continue
    print(line["id"], line["pts"][0], line["pts"][-1], line["route"])
print("STATIONS")
for station in data["stations"]:
    print(station.get("id", station["name"]), station["name"], station["rank"], station["pt"])

with open(os.path.join(ROOT, "HOE/Saved/HoeEastFillInspection.json"), encoding="utf-8") as f:
    saved = json.load(f)
print("E09 LINES")
for line in saved["rail_networks"][0]["lines"]:
    if line["section"] >= 200:
        print(line["section"], "->", line["next_section"], line["title"], "n=", line["point_count"],
              "A=", [round(q, 1) for q in line["points"][0]], "B=", [round(q, 1) for q in line["points"][-1]])
