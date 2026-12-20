#!/usr/bin/env python3
"""Read-only World Partition descriptor check for eastern engineering actors."""
import json
from collections import Counter
from pathlib import Path
import unreal as u

saved = Path(__file__).resolve().parents[2] / "HOE/Saved"
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
rows = []
for d in descs:
    label = str(d.get_editor_property("label"))
    if label.startswith("EastFill_"):
        bounds = d.get_editor_property("bounds")
        lo, hi = bounds.get_editor_property("min"), bounds.get_editor_property("max")
        rows.append({"label": label, "guid": str(d.get_editor_property("guid")),
                     "class": str(d.get_editor_property("native_class")),
                     "bounds_min": [lo.x, lo.y, lo.z], "bounds_max": [hi.x, hi.y, hi.z]})
report = {"descriptor_count": len(descs), "east_fill_descriptor_count": len(rows),
          "counts": dict(Counter(r["label"].split("_")[1] for r in rows)),
          "engineering": [r for r in rows if r["label"].startswith(("EastFill_Trestle", "EastFill_Tunnel", "EastFill_Portal", "EastFill_Platform"))]}
with (saved / "HoeEastEngineeringInspection.json").open("w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
u.log("HOE_EAST_ENGINEERING_INSPECTION " + json.dumps({k: report[k] for k in ("descriptor_count", "east_fill_descriptor_count", "counts")}, ensure_ascii=False))
