"""Figure of docs/evaluation.md, opus-mt: chrF2 of the two opus-mt models and of this package, from bench/results.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plot_style import save

ROOT = Path(__file__).parent.parent.parent
PANELS = (("Portuguese to Mirandese", (("opus", "opus-mt-pt-mwl"), ("full", "Full system"))),
          ("Mirandese to Portuguese", (("opus_reverse", "opus-mt-mwl-pt"), ("reverse", "to_portuguese"))))


def data():
    results = {k: r for k, r in json.loads((ROOT / "bench" / "results.json").read_text(encoding="utf-8")).items()
               if "opus" in r}
    return {"sets": list(results),
            "panels": {title: {label: [r[key]["chrf2"] for r in results.values()] for key, label in systems}
                       for title, systems in PANELS}}


def alt(d):
    parts = []
    for title, series in d["panels"].items():
        (model, a), (package, b) = series.items()
        ahead = sum(x > y for x, y in zip(b, a))
        parts.append(f"{title}, {package} scores higher than {model} on {ahead} of {len(a)} sets")
    i = d["sets"].index("tatoeba.tsv")
    (m1, a1), (p1, b1) = d["panels"]["Portuguese to Mirandese"].items()
    (m2, a2), (p2, b2) = d["panels"]["Mirandese to Portuguese"].items()
    return (f"chrF2 of the opus-mt models against this package. {parts[0]}; {parts[1]}. "
            f"On tatoeba.tsv: {m1} {a1[i]:.1f} and {p1} {b1[i]:.1f}; {m2} {a2[i]:.1f} and {p2} {b2[i]:.1f}.")


def draw(fig, theme, d):
    axes = fig.subplots(1, 2, sharey=True)
    for ax, (title, series) in zip(axes, d["panels"].items()):
        n = len(series)
        height = 0.8 / n
        for k, (label, values) in enumerate(series.items()):
            ys = [i + (k - (n - 1) / 2) * height for i in range(len(values))]
            ax.barh(ys, values, height=height, color=theme["series"][k + 1], label=label)
            for y, v in zip(ys, values):
                ax.text(v + 0.8, y, f"{v:.1f}", va="center", fontsize=8)
        ax.set_yticks(range(len(d["sets"])), d["sets"])
        ax.set_xlim(0, 115)
        ax.set_xlabel("chrF2")
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", visible=False)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.08), ncol=2, fontsize=8)
    axes[0].invert_yaxis()


if __name__ == "__main__":
    save("docs/img/opus", draw, data(), width=9.0, height=3.6)
