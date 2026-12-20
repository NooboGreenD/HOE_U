#!/usr/bin/env python3
"""Send one explicit Python file to the editor console after clearing the input."""
import json
import re
import sys
import time
from pathlib import Path
import ue_mcp_client as mcp

if len(sys.argv) != 2:
    raise SystemExit("Usage: editor_console.py <script.py>")
path = Path(sys.argv[1]).resolve()
if not path.is_relative_to(Path(__file__).resolve().parents[2]) or not path.is_file():
    raise SystemExit("The script must be an existing file in the project workspace")
client = mcp.Client()
client.init()
ts = "SlateInspectorToolset.SlateInspectorToolset"
error, result, _ = mcp.do_call(client, ts, "Observe", {"ref": "w3", "maxDepth": 30})
if error:
    raise SystemExit(result)
error, result, _ = mcp.do_call(client, ts, "Snapshot", {"ref": "w3", "maxDepth": 30})
if error:
    raise SystemExit(result)
text = json.loads(result).get("returnValue", "")
fields = re.findall(r'textbox[^\n]*\[pos=(\d+),(\d+) [^\n]*\[ref=(tb\d+)\]', text)
if not fields:
    error, result, _ = mcp.do_call(client, ts, "Click", {"ref": "b16"})
    if error:
        raise SystemExit(result)
    error, result, _ = mcp.do_call(client, ts, "Snapshot", {"ref": "w3", "maxDepth": 30})
    if error:
        raise SystemExit(result)
    time.sleep(0.5)
    text = json.loads(result).get("returnValue", "")
    (path.parents[2] / "HOE/Saved/VisualQA/ConsoleDispatcher_slate.txt").write_text(text, encoding="utf-8")
    fields = re.findall(r'textbox[^\n]*\[pos=(\d+),(\d+) [^\n]*\[ref=(tb\d+)\]', text)
if not fields:
    raise SystemExit("No visible console text field")
field = max(fields, key=lambda row: int(row[1]))[2]
for tool, args in (("Click", {"ref": field}), ("PressKey", {"key": "Ctrl+A"}), ("PressKey", {"key": "Backspace"})):
    error, result, _ = mcp.do_call(client, ts, tool, args)
    if error:
        raise SystemExit(result)
command = 'py "' + path.as_posix() + '"'
error, result, _ = mcp.do_call(client, ts, "Type", {"ref": field, "text": command, "submit": True})
print(json.dumps({"field": field, "command": command, "accepted": not error, "result": result}, ensure_ascii=False))
raise SystemExit(1 if error else 0)
