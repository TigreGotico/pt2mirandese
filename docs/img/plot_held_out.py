"""Figure of docs/evaluation.md, Held-out score: chrF2 on wikimedia_test.tsv by word lists, from bench/results.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plot_style import save

ROOT = Path(__file__).parent.parent.parent
ROWS = (("rules", "None: the rules alone"), ("held_out", "Learned without the test sentences"),
        ("full", "Learned from every file"), ("madlad", "MADLAD"))


def data():
    r = json.loads((ROOT / "bench" / "results.json").read_text(encoding="utf-8"))["wikimedia_test.tsv"]
    return {"word_lists": [label for _, label in ROWS], "chrf2": [r[key]["chrf2"] for key, _ in ROWS]}


def alt(d):
    v = dict(zip(d["word_lists"], d["chrf2"]))
    return (f"chrF2 on wikimedia_test.tsv: {v['None: the rules alone']:.1f} for the rules alone, "
            f"{v['Learned without the test sentences']:.1f} with word lists learned without the test sentences, "
            f"{v['Learned from every file']:.1f} with word lists learned from every file, "
            f"{v['MADLAD']:.1f} for MADLAD.")


def draw(fig, theme, d):
    ax = fig.subplots()
    ys = range(len(d["chrf2"]))
    ax.barh(ys, d["chrf2"], color=theme["series"][0])
    for y, v in zip(ys, d["chrf2"]):
        ax.text(v + 0.3, y, f"{v:.1f}", va="center", fontsize=9)
    ax.set_yticks(ys, d["word_lists"])
    ax.invert_yaxis()
    ax.set_xlim(0, 108)
    ax.set_xlabel("chrF2")
    ax.grid(axis="y", visible=False)


if __name__ == "__main__":
    save("docs/img/held_out", draw, data(), height=2.6)
