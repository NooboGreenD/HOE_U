"""Render old/new local station geometry for visual review before applying it."""
import json
import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
old = json.loads((ROOT / "HOE/Saved/HoeEastFillReady.json").read_text(encoding="utf-8"))
new = json.loads((ROOT / "HOE/Saved/HoeEastStationAlignedPlan.json").read_text(encoding="utf-8"))
report = json.loads((ROOT / "HOE/Saved/HoeStationAlignmentPlan.json").read_text(encoding="utf-8"))
out = ROOT / "HOE/Saved/VisualQA/Rail/StationAlignmentPlan.png"
out.parent.mkdir(parents=True, exist_ok=True)
fig, axes = plt.subplots(2, 3, figsize=(18, 11), constrained_layout=True)
for ax, row in zip(axes.flat, report["results"]):
    name = row["station"]
    station = next(s for s in new["stations"] if s["name"] == name)
    h = station["heading"]
    normal = (-h[1], h[0])
    dock = station["dock"]
    def local(points):
        return ([((p[0]-dock[0])*h[0] + (p[1]-dock[1])*h[1])/100 for p in points],
                [((p[0]-dock[0])*normal[0] + (p[1]-dock[1])*normal[1])/100 for p in points])
    for plan, label, color, width in ((old, "Было", "#b65c4d", 1.4), (new, "Стало", "#2479a8", 2.0)):
        line = next(l for l in plan["lines"] if l["role"] == "platform" and l["section"] == station["section"])
        x, y = local(line["points"])
        ax.plot(x, y, color=color, linewidth=width, label=label, alpha=0.9)
    half = station["platform_length_m"] / 2
    ax.plot([-half, half], [0, 0], color="#202020", linewidth=6, solid_capstyle="butt", label="Перрон")
    ax.scatter([0], [0], s=28, color="#d9a72e", zorder=5)
    ax.set_title("%s\nR ≥ %.1f м" % (name, row["transition_min_radius_m"]))
    ax.set_xlabel("Вдоль перрона, м")
    ax.set_ylabel("Поперечное отклонение, м")
    ax.grid(True, alpha=0.25)
    ax.set_aspect("equal", adjustable="datalim")
    ax.legend(loc="best")
fig.suptitle("Станционные подходы: геометрия до записи в Unreal", fontsize=17)
fig.savefig(out, dpi=140)
print(out)
print(out.stat().st_size)
