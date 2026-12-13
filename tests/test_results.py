"""bench/results.json holds the scores of docs/evaluation.md, and the scripts still give them."""
import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "docs" / "img"))
import evaluate
import plot_held_out
import plot_madlad
import plot_scores

RESULTS = json.loads((ROOT / "bench" / "results.json").read_text(encoding="utf-8"))
PAGE = (ROOT / "docs" / "evaluation.md").read_text(encoding="utf-8")
INDEX = (ROOT / "docs" / "index.md").read_text(encoding="utf-8")
#: wikipedia_mined.tsv takes about 80 s to score, so the fresh run leaves it out.
FAST = evaluate.SETS[:4]


def test_the_result_file_has_every_set_and_system():
    assert tuple(RESULTS) == evaluate.SETS
    systems = ["copy", "full", "madlad", "rows", "rules"]
    assert [sorted(r) for r in RESULTS.values()] == [sorted(systems + ["held_out"])] + [systems] * 3 + [
        ["copy", "full", "rows", "rules"]]


def learn(tmp_path, without):
    out = tmp_path / "list.tsv"
    subprocess.run([sys.executable, ROOT / "scripts" / "learn_lexicon.py", ROOT / "gold" / "wikimedia_dev.tsv",
                    "--without", without, "--out", out], capture_output=True, text=True, check=True)
    return out.read_text(encoding="utf-8").splitlines()[1:]


def test_the_learner_leaves_out_a_pair_that_shares_either_sentence(tmp_path):
    assert len(learn(tmp_path, ROOT / "gold" / "tatoeba.tsv")) > 100
    for side, other in (("pt", "mwl"), ("mwl", "pt")):
        shared = tmp_path / f"{side}.tsv"
        with open(shared, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow([side, other])
            w.writerows([r[side], "x"] for r in evaluate.read(ROOT / "gold" / "wikimedia_dev.tsv"))
        assert learn(tmp_path, shared) == []


def test_the_held_out_list_is_smaller_than_the_list_of_the_package():
    held_out = {r["pt"] for r in evaluate.read(evaluate.HELD_OUT_LIST)}
    package = {r["pt"] for r in evaluate.read(ROOT / "pt2mirandese" / "data" / "lexicon.tsv")}
    assert (len(held_out), len(package), len(package - held_out)) == (9948, 10096, 167)


def test_a_fresh_run_gives_the_result_file():
    # A process of its own: results() empties the word lists.
    code = "import json, sys, evaluate; print(json.dumps(evaluate.results(sys.argv[1:])))"
    out = subprocess.run([sys.executable, "-c", code, *FAST],
                         cwd=ROOT / "scripts", capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == {name: RESULTS[name] for name in FAST}


@pytest.mark.slow
def test_a_fresh_run_gives_the_wikipedia_mined_row():
    # About 80 s. A process of its own: results() empties the word lists.
    code = "import json, sys, evaluate; print(json.dumps(evaluate.results(sys.argv[1:])))"
    out = subprocess.run([sys.executable, "-c", code, "wikipedia_mined.tsv"],
                         cwd=ROOT / "scripts", capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == {"wikipedia_mined.tsv": RESULTS["wikipedia_mined.tsv"]}


def test_the_page_holds_the_three_tables_of_the_result_file():
    assert evaluate.scores_table(RESULTS) in PAGE
    assert evaluate.held_out_table(RESULTS) in PAGE
    assert evaluate.madlad_table(RESULTS) in PAGE


def test_the_numbers_in_the_text_of_the_page_are_those_of_the_result_file():
    for name in ("convencao.tsv", "wikimedia_dev.tsv"):
        r = RESULTS[name]
        assert (f"| {name} | {r['rows']} | {r['copy']['exact']:.3f} | {r['copy']['chrf2']:.1f} "
                f"| {r['full']['exact']:.3f} | {r['full']['chrf2']:.1f} |") in PAGE
    assert f"there the translator scores {RESULTS['tatoeba.tsv']['full']['chrf2']:.1f}:" in PAGE
    assert PAGE.count(f"the {RESULTS['wikipedia_mined.tsv']['rows']:,} rows of `wikipedia_mined.tsv`") == 1


def test_the_index_scores_are_those_of_the_result_file():
    r = RESULTS["wikimedia_test.tsv"]
    assert (f"the rules alone score chrF2 {r['rules']['chrf2']:.1f} against {r['copy']['chrf2']:.1f} for copying "
            f"the Portuguese. The full system, whose word lists learn from the test file too, scores "
            f"{r['full']['chrf2']:.1f}.") in INDEX


@pytest.mark.parametrize("name, plot", [("scores", plot_scores), ("held_out", plot_held_out), ("madlad", plot_madlad)])
def test_each_figure_holds_the_data_of_the_result_file(name, plot):
    stored = json.loads((ROOT / "docs" / "img" / f"{name}.json").read_text(encoding="utf-8"))
    assert stored == plot.data()
    assert f"![{plot.alt(stored)}](img/{name}.png)" in PAGE
    assert f"`img/plot_{name}.py` makes this figure from `bench/results.json`." in PAGE
    assert (ROOT / "docs" / "img" / f"{name}.png").stat().st_size > 0


def test_the_scores_alt_text_claims_only_what_the_data_shows():
    d = plot_scores.data()
    d["chrf2"]["Full system"][0] = 0.0
    assert "above the copy on 4 of 5 sets and the rules alone on 4 of 5 sets" in plot_scores.alt(d)
    assert "on every set" not in plot_scores.alt(d)


def test_the_madlad_alt_text_claims_only_what_the_data_shows():
    d = plot_madlad.data()
    d["chrf2"]["Full system"][d["sets"].index("tatoeba.tsv")] = 40.0
    assert plot_madlad.alt(d) == (
        "chrF2 of MADLAD against the full system: the full system is ahead on 3 of 4 sets; "
        "on convencao.tsv MADLAD scores 55.9 and the full system 96.1.")
