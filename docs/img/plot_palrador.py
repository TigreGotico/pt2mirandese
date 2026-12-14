"""Figure of docs/evaluation.md, L Palrador: chrF2 of pt2mirandese and of L Palrador, from bench/palrador.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plot_style import save

ROOT = Path(__file__).parent.parent.parent
SYSTEMS = (("pt2mirandese", "pt2mirandese"), ("palrador", "L Palrador"))


def data():
    sets = json.loads((ROOT / "bench" / "palrador.json").read_text(encoding="utf-8"))["sets"]
    return {"sets": list(sets), "chrf2": {label: [r[key]["chrf2"] for r in sets.values()]
                                           for key, label in SYSTEMS}}


def alt(d):
    gaps = [p - q for p, q in zip(d["chrf2"]["pt2mirandese"], d["chrf2"]["L Palrador"])]
    ahead = [s for s, g in zip(d["sets"], gaps) if g > 0]
    behind = [s for s, g in zip(d["sets"], gaps) if g < 0]
    claim = f"pt2mirandese is ahead on {len(ahead)} of {len(gaps)} sets"
    if behind:
        i = gaps.index(min(gaps))
        claim += (f" and behind on {', '.join(behind)}, where it scores {d['chrf2']['pt2mirandese'][i]:.1f} "
                  f"and L Palrador {d['chrf2']['L Palrador'][i]:.1f}")
    return f"chrF2 of pt2mirandese against L Palrador: {claim}."


def draw(fig, theme, d):
    ax = fig.subplots()
    n = len(d["chrf2"])
    height = 0.8 / n
    for k, (label, values) in enumerate(d["chrf2"].items()):
        ys = [i + (k - (n - 1) / 2) * height for i in range(len(values))]
        ax.barh(ys, values, height=height, color=theme["series"][k * 2], label=label)
        for y, v in zip(ys, values):
            ax.text(v + 0.8, y, f"{v:.1f}", va="center", fontsize=8)
    ax.set_yticks(range(len(d["sets"])), d["sets"])
    ax.invert_yaxis()
    ax.set_xlim(0, 108)
    ax.set_xlabel("chrF2")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)


if __name__ == "__main__":
    save("docs/img/palrador", draw, data(), height=3.0)
