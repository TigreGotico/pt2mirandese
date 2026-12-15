"""Figure of docs/evaluation.md, Other systems: chrF2 of MADLAD and the full system, from bench/results.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plot_style import save

ROOT = Path(__file__).parent.parent.parent
SYSTEMS = (("madlad", "MADLAD"), ("full", "Full system"))


def data():
    results = {k: r for k, r in json.loads((ROOT / "bench" / "results.json").read_text(encoding="utf-8")).items()
               if "madlad" in r}
    return {"sets": list(results), "chrf2": {label: [r[key]["chrf2"] for r in results.values()]
                                              for key, label in SYSTEMS}}


def alt(d):
    gaps = [f - m for f, m in zip(d["chrf2"]["Full system"], d["chrf2"]["MADLAD"])]
    i = max(range(len(gaps)), key=gaps.__getitem__)
    ahead = sum(g > 0 for g in gaps)
    if ahead == len(gaps):
        lead = f"ahead on every set, by {min(gaps):.1f} to {gaps[i]:.1f} points"
    else:
        lead = f"ahead on {ahead} of {len(gaps)} sets"
    return (f"chrF2 of MADLAD against the full system: the full system is {lead}; "
            f"on {d['sets'][i]} MADLAD scores {d['chrf2']['MADLAD'][i]:.1f} "
            f"and the full system {d['chrf2']['Full system'][i]:.1f}.")


def draw(fig, theme, d):
    ax = fig.subplots()
    n = len(d["chrf2"])
    height = 0.8 / n
    for k, (label, values) in enumerate(d["chrf2"].items()):
        ys = [i + (k - (n - 1) / 2) * height for i in range(len(values))]
        ax.barh(ys, values, height=height, color=theme["series"][k + 1], label=label)
        for y, v in zip(ys, values):
            ax.text(v + 0.8, y, f"{v:.1f}", va="center", fontsize=8)
    ax.set_yticks(range(len(d["sets"])), d["sets"])
    ax.invert_yaxis()
    ax.set_xlim(0, 108)
    ax.set_xlabel("chrF2")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)


if __name__ == "__main__":
    save("docs/img/madlad", draw, data(), height=3.0)
