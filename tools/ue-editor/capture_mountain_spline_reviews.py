#!/usr/bin/env python3
"""Capture the three saved mountain routes from overview and pedestrian cameras."""
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE" / "Saved"
OUT = SAVED / "VisualQA" / "MountainSpline"
OUT.mkdir(parents=True, exist_ok=True)
PLANS = {p["code"]: p for p in json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))["plans"]}


def world(p, q, eye=0.0):
    u, v = q[:2]
    v *= p["flip"]
    c, s = math.cos(p["angle"]), math.sin(p["angle"])
    return [p["origin"][0] + 100 * (u * c - v * s),
            p["origin"][1] + 100 * (u * s + v * c), q[2] + eye]


def capture(name, location, target):
    delta = [target[i] - location[i] for i in range(3)]
    args = {"captureTransform": {"location": dict(zip(("x", "y", "z"), location)),
            "rotation": {"pitch": math.degrees(math.atan2(delta[2], math.hypot(delta[0], delta[1]))),
                         "yaw": math.degrees(math.atan2(delta[1], delta[0])), "roll": 0},
            "scale": {"x": 1, "y": 1, "z": 1}},
            "annotations": {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
                            "maxLabelDistance": 0, "classFilter": None, "maxLabels": 0}, "bShowUI": False}
    args_path = OUT / (name + "_args.json")
    args_path.write_text(json.dumps(args), encoding="utf-8")
    result = subprocess.run([sys.executable, str(ROOT / "tools/ue-editor/ue_mcp_client.py"),
            "--out", str(OUT), "call", "EditorToolset.EditorAppToolset", "CaptureViewport", "@" + str(args_path)],
            cwd=ROOT, timeout=180, capture_output=True, text=True, encoding="utf-8", errors="replace")
    images = []
    for line in result.stdout.splitlines():
        if not line.startswith("IMAGE "):
            continue
        source = Path(line[6:])
        unique = OUT / (name + "_" + source.name)
        if unique.exists():
            raise FileExistsError("Refusing to overwrite capture " + str(unique))
        source.replace(unique)
        images.append(str(unique))
    print(name, result.returncode, images, result.stdout[-500:], flush=True)
    return {"ok": result.returncode == 0 and bool(images), "images": images, "output": result.stdout[-2000:]}


def main():
    jobs = []
    for code in ("EF_E01B", "EF_E02B", "EF_E03B"):
        p = PLANS[code]
        route = p["engineering"]["approach"]
        points = route["points"]
        # A side overview shows the street contact, outside stairs and lower road.
        cam = world(p, (-78, 214, points[0][2]), 16000)
        target = world(p, (-12, 70, points[len(points)//2][2]))
        jobs.append((code + "_overview", cam, target))
        tunnels = [i for i, s in enumerate(route["segments"]) if s["mode"] == "tunnel"]
        if tunnels:
            i = tunnels[len(tunnels)//2]
            a = route["segments"][i]["a"]
            b = route["segments"][i]["b"]
            jobs.append((code + "_tunnel", world(p, a, 165), world(p, b, 165)))
            first = route["segments"][tunnels[0]]
            a, b = first["a"], first["b"]
            # Look from outside toward the first opening.
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dy)
            outside = [a[0] - dx / length * 8.0, a[1] - dy / length * 8.0, a[2]]
            jobs.append((code + "_portal", world(p, outside, 230), world(p, b, 230)))
        else:
            index = len(points)//2
            mid = points[index]
            previous = points[max(0, index - 1)]
            jobs.append((code + "_stairs", world(p, previous, 165),
                         world(p, mid, 165)))
    report = {name: capture(name, at, target) for name, at, target in jobs}
    (SAVED / "HoeMountainSplineVisualCapture.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    raise SystemExit(0 if all(row["ok"] for row in report.values()) else 1)


if __name__ == "__main__":
    main()
