#!/usr/bin/env python3
"""Read-only spatial inventory for the provinces selected in the build request."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[2]
saved = root / "HOE/Saved"
request = json.loads((saved / "HoeEastSettlementRequest.json").read_text(encoding="utf-8"))
prefixes = tuple("EF_" + p for p in request["provinces"])
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
rows = []
for a in actors:
    label = a.get_actor_label()
    if not label.startswith(prefixes):
        continue
    if isinstance(a, (u.PointLight, u.HoeSmokeSource)):
        continue
    v = a.get_actor_location()
    rows.append({"label": label, "class": a.get_class().get_name(), "location": [v.x, v.y, v.z]})
rows.sort(key=lambda r: r["label"])
stations = []
for a in actors:
    if isinstance(a, u.HoeStationHub):
        title = str(a.get_editor_property("station_title"))
        if any(p in title for p in ("Житоград", "Мостовой")):
            v = a.get_actor_location()
            stations.append({"title": title, "location": [v.x, v.y, v.z]})
report = {"count": len(rows), "sample": rows[::max(1, len(rows) // 40)], "stations": stations}
if rows:
    report["bounds"] = [[min(r["location"][i] for r in rows) for i in range(3)],
                        [max(r["location"][i] for r in rows) for i in range(3)]]
(saved / "HoeEastSettlementSpatial_E07.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_EAST_SPATIAL " + json.dumps({"count": len(rows), "bounds": report.get("bounds"), "stations": stations}, ensure_ascii=False))
