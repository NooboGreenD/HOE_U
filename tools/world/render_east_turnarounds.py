"""Draw the planned terminal loops in local approach coordinates."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[2]
plan = json.loads((root / "HOE/Saved/HoeEastTurnaroundPlan.json").read_text(encoding="utf-8"))
report = json.loads((root / "HOE/Saved/HoeEastTurnaroundValidation.json").read_text(encoding="utf-8"))
fig, axes = plt.subplots(3, 4, figsize=(17, 12), constrained_layout=True)
for ax, row in zip(axes.flat, report["results"]):
    loop = next(line for line in plan["lines"] if line["section"] == row["loop_section"])
    arrival = next(line for line in plan["lines"] if line["next_section"] == row["loop_section"])
    departure = next(line for line in plan["lines"] if line["section"] == row["terminal_section"])
    node = departure["points"][0]
    h0 = [departure["points"][1][k]-node[k] for k in (0, 1)]
    length = (h0[0]**2+h0[1]**2)**0.5
    h = [v/length for v in h0]
    normal = [-h[1], h[0]]
    def xy(points):
        return ([((p[0]-node[0])*h[0]+(p[1]-node[1])*h[1])/100 for p in points],
                [((p[0]-node[0])*normal[0]+(p[1]-node[1])*normal[1])/100 for p in points])
    for line, label, color, width in ((arrival, "Прибытие", "#b65c4d", 1.3),
                                      (loop, "Петля", "#2479a8", 2.1),
                                      (departure, "Отправление", "#4b8055", 1.3)):
        x, y = xy(line["points"])
        ax.plot(x, y, color=color, linewidth=width, label=label)
    ax.scatter([0], [0], color="#202020", s=20)
    ax.set_title("%d → %d\nR ≥ %.1f м; %.2f км" % (row["terminal_section"], row["loop_section"],
                                                    row["min_radius_m"], row["loop_length_m"]/1000))
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="best", fontsize=8)
for ax in list(axes.flat)[len(report["results"]):]:
    ax.axis("off")
fig.suptitle("Разворотные развязки Востока — геометрия до съёмки Landscape", fontsize=17)
out = root / "HOE/Saved/VisualQA/Rail/EastTurnaroundPlan.png"
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, dpi=140)
print(out)
print(out.stat().st_size)
