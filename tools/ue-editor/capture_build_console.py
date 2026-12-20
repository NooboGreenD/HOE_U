#!/usr/bin/env python3
"""Capture the existing Live Coding console without sending commands to it."""
import ctypes
import time
from pathlib import Path
from PIL import ImageGrab
user = ctypes.windll.user32
hwnd = user.FindWindowW(None, "HOE - Live Coding")
if not hwnd:
    raise RuntimeError("Live Coding console not found")
user.ShowWindow(hwnd, 9)
user.SetForegroundWindow(hwnd)
time.sleep(0.8)
out = Path(__file__).resolve().parents[2] / "HOE/Saved/VisualQA/Build/LiveCoding_failure.png"
out.parent.mkdir(parents=True, exist_ok=True)
ImageGrab.grab(all_screens=True).save(out)
print(out)
print(out.stat().st_size)
