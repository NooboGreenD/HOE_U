"""Wait for the armed editor operation without sending it any commands."""
import json
import time
from pathlib import Path

report = Path(__file__).resolve().parents[2] / "HOE/Saved/HoeViaductRepair.json"
request = report.with_name("HoeViaductRepairRequest.json")
while True:
    try:
        data = json.loads(report.read_text(encoding="utf-8"))
        armed = json.loads(request.read_text(encoding="utf-8")).get("allow_repair") is True
        if data.get("status") != "preflight_passed_no_changes" and not armed:
            print(json.dumps(data, ensure_ascii=False, indent=2), flush=True)
            break
    except (OSError, ValueError):
        pass
    time.sleep(30)
