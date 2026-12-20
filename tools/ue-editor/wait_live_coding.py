#!/usr/bin/env python3
"""Wait for the Live Coding result that follows the latest compile request."""
import time
from pathlib import Path

path = Path(__file__).resolve().parents[2] / "HOE/Saved/Logs/HOE.log"
deadline = time.monotonic() + 150
while time.monotonic() < deadline:
    text = path.read_text(encoding="utf-8", errors="replace")
    request = text.rfind("HOE_EAST_COMPILE_REQUESTED")
    tail = text[request:] if request >= 0 else ""
    if "Live coding failed" in tail or "Live coding succeeded" in tail:
        print("\n".join(tail.splitlines()[-12:]))
        raise SystemExit(1 if "Live coding failed" in tail else 0)
    time.sleep(3)
raise SystemExit("Timed out waiting for the Live Coding result")
