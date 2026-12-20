#!/usr/bin/env python3
"""Capture deterministic editor-only review cameras; does not change scene content."""
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE" / "Saved"
PLANS = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))["plans"]
BY_CODE = {p["code"]: p for p in PLANS}
DOCKS = {
    "E01A": [7163125.25, -4080869.6666, 73030.4078],
    "E01B": [6765605.595, -3839705.2297, 61815.5887],
    "E02A": [7593031.5833, -3583993.0, 49858.4763],
    "E02B": [7284888.1473, -3333823.4406, 39837.8212],
    "E03A": [5907971.5833, -3186491.6667, 33173.6052],
    "E03B": [6251464.5833, -3667165.8333, 48064.8314],
    "E07A": None,
    "E07B": None,
}
CAMERAS = [
    ("E07A_station", "EF_E07A", (-76, -74), (-52, 22), 5554.53, 2400),
    ("E07A_stairs", "EF_E07A", (-22.5, 138), (-22.5, 36), 5554.53, 6200),
    ("E07B_station", "EF_E07B", (-64, -42), (-35, 24), 9604.33, 1800),
    ("E01A_context", "EF_E01A", (-75, 280), (60, 45), 73030.4078, 18000),
    ("E01B_context", "EF_E01B", (-70, 220), (-30, 20), 61815.5887, 14000),
    ("E02A_context", "EF_E02A", (-65, 280), (20, 40), 49858.4763, 17000),
    ("E02B_context", "EF_E02B", (-65, 210), (-10, 30), 39837.8212, 12000),
    ("E03A_context", "EF_E03A", (-65, 260), (20, 40), 33173.6052, 15000),
    ("E03B_context", "EF_E03B", (-65, 220), (-15, 30), 48064.8314, 13000),
    ("E03B_platform", "EF_E03B", (130, -140), (-10, 30), 48064.8314, 10000),
    ("E01B_serpentine", "EF_E01B", (165, 205), (-20, 80), 61815.5887, 19000),
    ("E02B_serpentine", "EF_E02B", (190, 270), (-20, 112), 39837.8212, 26000),
    ("E03B_serpentine", "EF_E03B", (155, 175), (-20, 64), 48064.8314, 16000),
    ("E01B_serpentine_close", "EF_E01B", (75, 100), (-22, 63), 61815.5887, 5500),
    ("E02B_serpentine_close", "EF_E02B", (75, 120), (-25, 79), 39837.8212, 6000),
    ("E03B_serpentine_close", "EF_E03B", (75, 95), (-22, 62), 48064.8314, 4500),
]


def to_ue(p, uv):
    u, v = uv
    c, s, v = math.cos(p["angle"]), math.sin(p["angle"]), v * p["flip"]
    return p["origin"][0] + 100 * (u * c - v * s), p["origin"][1] + 100 * (u * s + v * c)


def capture(name, code, cam_uv, target_uv, dock_z, height):
    p = BY_CODE[code]
    cx, cy = to_ue(p, cam_uv)
    tx, ty = to_ue(p, target_uv)
    cz = dock_z + height
    dx, dy, dz = tx - cx, ty - cy, dock_z + 500 - cz
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    args = {
        "captureTransform": {"location": {"x": cx, "y": cy, "z": cz},
                             "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0},
                             "scale": {"x": 1, "y": 1, "z": 1}},
        "annotations": {"gridSpacing": 0, "gridExtent": 0, "gridHeight": dock_z,
                        "maxLabelDistance": 0, "classFilter": None, "maxLabels": 0},
        "bShowUI": False,
    }
    args_path = ROOT / "tools" / "ue-editor" / ("capture_" + name + ".json")
    args_path.write_text(json.dumps(args), encoding="utf-8")
    out = SAVED / "VisualQA" / (name + "_review")
    command = [sys.executable, str(ROOT / "tools" / "ue-editor" / "ue_mcp_client.py"),
               "--out", str(out), "call", "EditorToolset.EditorAppToolset", "CaptureViewport",
               "@" + str(args_path)]
    result = subprocess.run(command, cwd=ROOT, timeout=180, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(name, "exit", result.returncode, result.stdout[-2500:], result.stderr[-1000:], flush=True)
    return result.returncode == 0 and "IMAGE " in result.stdout


if __name__ == "__main__":
    requested = set(sys.argv[1:])
    jobs = [c for c in CAMERAS if not requested or c[0] in requested]
    report = {name: capture(name, *camera) for name, *camera in jobs}
    (SAVED / "HoeEastVisualReviewCapture.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if all(report.values()) else 1)
