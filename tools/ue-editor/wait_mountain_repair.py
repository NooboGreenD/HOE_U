#!/usr/bin/env python3
"""Wait for the guarded mountain repair to release its one-shot request."""
import json
import time
from pathlib import Path

saved = Path(__file__).resolve().parents[2] / "HOE/Saved"
request = saved / "HoeMountainHaltRequest.json"
requested_at = request.stat().st_mtime
deadline = time.monotonic() + 1200
while time.monotonic() < deadline:
    state = json.loads(request.read_text(encoding="utf-8"))
    if not state.get("allow_build", False):
        report = saved / "HoeMountainHaltRepair.json"
        result = json.loads(report.read_text(encoding="utf-8"))
        if report.stat().st_mtime < requested_at:
            raise SystemExit("The request closed without a fresh repair report")
        print(json.dumps({"status": result.get("status"), "error": result.get("error"),
                          "plans": [{"code": p.get("code"), "status": p.get("status"),
                                     "rail_delta": p.get("rail_datum_change_cm"),
                                     "foundation_delta": p.get("foundation_change_cm")}
                                    for p in result.get("plans", [])]}, ensure_ascii=False, indent=2))
        raise SystemExit(0 if result.get("status") == "saved_requires_playtest" else 1)
    time.sleep(5)
raise SystemExit("Mountain repair is still running after twenty minutes")
