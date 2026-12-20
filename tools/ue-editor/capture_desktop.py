"""Capture the visible playtest window without changing the game or editor."""
from pathlib import Path
import sys
from PIL import ImageGrab

root = Path(__file__).resolve().parents[2]
if len(sys.argv) != 2 or Path(sys.argv[1]).name != sys.argv[1]:
    raise SystemExit("Usage: capture_desktop.py <image-name-without-extension>")
out = root / "HOE/Saved/VisualQA/MountainSpline" / (sys.argv[1] + ".png")
ImageGrab.grab(all_screens=True).save(out)
print(out)
print(out.stat().st_size)
