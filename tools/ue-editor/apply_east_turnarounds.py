"""Legacy East helpers. The old production writer has been retired."""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_fill as fill
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs
import rail_station_tunnels as safe
import rebuild_aligned_engineering as engineering
from plan_station_alignment import smooth_profile

REQUEST = SAVED / "HoeTurnaroundApplyRequest.json"
OUTPUT = SAVED / "HoeTurnaroundApply.json"
PLAN_OUT = SAVED / "HoeEastTurnaroundEngineeredPlan.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def same_points(a, b):
    return len(a) == len(b) and all(math.dist(p, q) < 0.01 for p, q in zip(a, b))


def main():
    raise RuntimeError("Legacy East generation retired. Do not reapply apply_east_turnarounds to Province_West.")


if __name__ == "__main__":
    main()
