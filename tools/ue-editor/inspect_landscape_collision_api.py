"""Read-only check for exposed landscape collision refresh APIs."""
import json
from pathlib import Path
import unreal as u

out = Path(__file__).resolve().parents[2] / "HOE/Saved/HoeLandscapeCollisionApi.json"
classes = [u.Landscape, u.LandscapeProxy, u.LandscapeHeightfieldCollisionComponent]
report = {c.__name__: [n for n in dir(c) if any(s in n.lower() for s in ("collision", "rebuild", "recreate", "update"))] for c in classes}
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report))
