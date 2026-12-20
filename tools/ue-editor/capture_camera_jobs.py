"""Capture named editor camera jobs from a verified JSON report."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
if len(sys.argv) not in (2, 3):
    raise SystemExit("Usage: capture_camera_jobs.py <report.json> [output-subdir]")
source = Path(sys.argv[1]).resolve()
if not source.is_relative_to(ROOT):
    raise SystemExit("Camera report must be inside the workspace")
verify = json.loads(source.read_text(encoding="utf-8"))
jobs = verify.get("camera_jobs", [])
if not jobs:
    raise RuntimeError("The report contains no camera jobs")
OUT = ROOT / "HOE/Saved/VisualQA" / (sys.argv[2] if len(sys.argv) == 3 else "Rail")
OUT.mkdir(parents=True, exist_ok=True)
report = {}
for job in jobs:
    args = {"captureTransform": {"location": dict(zip(("x", "y", "z"), job["location"])),
            "rotation": job["rotation"], "scale": {"x": 1, "y": 1, "z": 1}},
            "annotations": {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
                            "maxLabelDistance": 0, "classFilter": None, "maxLabels": 0}, "bShowUI": False}
    args_path = OUT / (job["name"] + "_args.json")
    args_path.write_text(json.dumps(args), encoding="utf-8")
    result = subprocess.run([sys.executable, str(ROOT / "tools/ue-editor/ue_mcp_client.py"),
            "--out", str(OUT), "call", "EditorToolset.EditorAppToolset", "CaptureViewport", "@" + str(args_path)],
            cwd=ROOT, timeout=180, capture_output=True, text=True, encoding="utf-8", errors="replace")
    images = []
    for line in result.stdout.splitlines():
        if line.startswith("IMAGE "):
            image = Path(line[6:])
            target = OUT / (job["name"] + "_" + image.name)
            if target.exists():
                raise FileExistsError("Refusing to overwrite " + str(target))
            image.replace(target)
            images.append(str(target))
    report[job["name"]] = {"ok": result.returncode == 0 and bool(images), "images": images,
                           "output": result.stdout[-1200:], "stderr": result.stderr[-500:]}
    print(job["name"], json.dumps(report[job["name"]], ensure_ascii=False), flush=True)
destination = source.with_name(source.stem + "Capture.json")
destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
raise SystemExit(0 if all(row["ok"] for row in report.values()) else 1)
