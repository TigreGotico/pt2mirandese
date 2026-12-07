"""Figure of docs/evaluation.md, Scores: chrF2 of three systems on each set, from bench/results.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plot_style import save

ROOT = Path(__file__).parent.parent.parent
SYSTEMS = (("copy", "Copy"), ("rules", "Rules alone"), ("full", "Full system"))


def data():
    results = json.loads((ROOT / "bench" / "results.json").read_text(encoding="utf-8"))
    return {"sets": list(results), "chrf2": {label: [r[key]["chrf2"] for r in results.values()]
                                              for key, label in SYSTEMS}}


def alt(d):
    full, copy, rules = d["chrf2"]["Full system"], d["chrf2"]["Copy"], d["chrf2"]["Rules alone"]
    n = len(d["sets"])
    top = max(range(n), key=lambda i: full[i])
    low = min(range(n), key=lambda i: full[i])
    above_copy = sum(f > c for f, c in zip(full, copy))
    above_rules = sum(f > r for f, r in zip(full, rules))
    if above_copy == above_rules == n:
        claim = "above the copy and the rules alone on every set"
    else:
        claim = f"above the copy on {above_copy} of {n} sets and the rules alone on {above_rules} of {n} sets"
    return (f"chrF2 by set: the full system scores from {full[low]:.1f} on {d['sets'][low]} "
            f"to {full[top]:.1f} on {d['sets'][top]}, {claim}.")


def draw(fig, theme, d):
    ax = fig.subplots()
    n = len(d["chrf2"])
    height = 0.8 / n
    for k, (label, values) in enumerate(d["chrf2"].items()):
        ys = [i + (k - (n - 1) / 2) * height for i in range(len(values))]
        ax.barh(ys, values, height=height, color=theme["series"][k], label=label)
        for y, v in zip(ys, values):
            ax.text(v + 0.8, y, f"{v:.1f}", va="center", fontsize=8)
    ax.set_yticks(range(len(d["sets"])), d["sets"])
    ax.invert_yaxis()
    ax.set_xlim(0, 108)
    ax.set_xlabel("chrF2")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)


if __name__ == "__main__":
    save("docs/img/scores", draw, data(), height=4.2)
