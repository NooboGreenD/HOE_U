#!/usr/bin/env python3
"""Dispatch the physical-key walker for the most recently prepared mountain PIE."""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
saved = HERE.parents[1] / "HOE/Saved"
latest = max(saved.glob("HoeMountainPIE_EF_*.json"), key=lambda p: p.stat().st_mtime)
code = latest.stem[len("HoeMountainPIE_"):]
reverse = code.endswith("_reverse")
if reverse:
    code = code[:-len("_reverse")]
sys.argv = [str(HERE / "walk_mountain_route.py"), code] + (["reverse"] if reverse else [])
runpy.run_path(str(HERE / "walk_mountain_route.py"), run_name="__main__")
