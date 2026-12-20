"""Decode one native MCP viewport-capture result into a workspace PNG."""
import base64
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if len(sys.argv) != 3:
    raise SystemExit("Usage: decode_mcp_capture.py <capture-result.json> <output.png>")
source = Path(sys.argv[1])
out = Path(sys.argv[2]).resolve()
if not out.is_relative_to(ROOT):
    raise SystemExit("The output must be inside the workspace")
payload = json.loads(source.read_text(encoding="utf-8"))
data = payload["returnValue"]["image"]["data"]
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(base64.b64decode(data))
print(json.dumps({"path": str(out), "bytes": out.stat().st_size,
                  "cameraLocation": payload["returnValue"]["cameraLocation"]}))
