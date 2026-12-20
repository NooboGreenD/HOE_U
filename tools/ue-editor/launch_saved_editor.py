#!/usr/bin/env python3
"""Launch the user's saved production map with the local editor MCP endpoint."""
import json
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[2]
engine = Path("D:/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe")
project = root / "HOE/HOE.uproject"
if not engine.is_file() or not project.is_file():
    raise SystemExit("The configured UE 5.8 editor or project is missing")
command = [str(engine), str(project), "/Game/HOE/Maps/Province_West", "-ModelContextProtocolStartServer"]
process = subprocess.Popen(command, cwd=str(project.parent), creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS)
report = {"pid": process.pid, "command": command, "map": "/Game/HOE/Maps/Province_West", "restore_autosave": False}
out = root / "HOE/Saved/HoeEditorLaunch.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
