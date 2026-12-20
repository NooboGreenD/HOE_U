"""Read-only inventory of graph nodes that may need physical turnback loops."""
import json
from collections import Counter, defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[2]
source = root / "HOE/Saved/HoeEastStationAlignedPlan.json"
if not source.exists():
    source = root / "HOE/Saved/HoeEastFillReady.json"
plan = json.loads(source.read_text(encoding="utf-8"))
lines = plan["lines"]
by_section = defaultdict(list)
for line in lines:
    by_section[line["section"]].append(line)
rows = []
for section, incoming in sorted(by_section.items()):
    outgoing = [line for line in lines if line["next_section"] == section]
    roles = Counter(line["role"] for line in incoming + outgoing)
    physical = {(line.get("source_line"), line["title"].replace(", обратно", "").replace(", обход", ""))
                for line in incoming + outgoing if line["role"] != "e09_reverse"}
    # A terminal has only one physical route and no independent continuation.
    if len(physical) == 1 and len(incoming + outgoing) <= 4:
        points = incoming[0]["points"][0]
        rows.append({"section": section, "incoming_records": len(incoming), "outgoing_records": len(outgoing),
                     "roles": dict(roles), "physical_titles": sorted(x[1] for x in physical),
                     "node": points, "sections_in": sorted(x["section"] for x in incoming),
                     "sections_out": sorted(x["section"] for x in outgoing)})
result = {"source": source.name, "line_records": len(lines), "role_counts": dict(Counter(x["role"] for x in lines)),
          "candidate_terminal_nodes": rows}
out = root / "HOE/Saved/HoeTurnaroundNodeInventory.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
