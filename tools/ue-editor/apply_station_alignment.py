"""Legacy East helpers. The old production writer has been retired."""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE)]
import build_east_fill as fill

REQUEST = SAVED / "HoeStationAlignmentRequest.json"
OUTPUT = SAVED / "HoeStationAlignmentApply.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def same(line, source):
    return (line.get_editor_property("section") == source["section"] and
            line.get_editor_property("next_section") == source["next_section"] and
            str(line.get_editor_property("title")) == source["title"] and
            len(line.get_editor_property("points")) == len(source["points"]) and
            all(math.dist(xyz(a), b) < 0.01 for a, b in zip(line.get_editor_property("points"), source["points"])))


def main():
    raise RuntimeError("Legacy East generation retired. Do not reapply apply_station_alignment to Province_West.")


if __name__ == "__main__":
    main()
