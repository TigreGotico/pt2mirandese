"""bench/results.json holds the scores of docs/evaluation.md, and the scripts still give them."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "docs" / "img"))
import evaluate
import plot_madlad
import plot_opus
import plot_palrador
import plot_reverse
import plot_scores

RESULTS = json.loads((ROOT / "bench" / "results.json").read_text(encoding="utf-8"))
PAGE = (ROOT / "docs" / "evaluation.md").read_text(encoding="utf-8")
INDEX = (ROOT / "docs" / "index.md").read_text(encoding="utf-8")
#: wikipedia_mined.tsv takes about 80 s to score, so the fresh run leaves it out.
FAST = tuple(s for s in evaluate.SETS if s != "wikipedia_mined.tsv")


def test_the_result_file_has_every_set_and_system():
    assert tuple(RESULTS) == evaluate.SETS
    base = ["copy", "full", "reverse", "reverse_copy", "rows", "rules"]
    opus = sorted(base + ["opus", "opus_reverse"])
    assert [sorted(r) for r in RESULTS.values()] == (
        [sorted(opus + ["madlad"])] * 4 + [base] + [opus] * 2)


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
    assert evaluate.madlad_table(RESULTS) in PAGE
    assert evaluate.opus_table(RESULTS) in PAGE
    assert evaluate.reverse_table(RESULTS) in PAGE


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
            f"the Portuguese. The full system, with its word lists, scores "
            f"{r['full']['chrf2']:.1f}.") in INDEX


@pytest.mark.parametrize("name, plot, source", [
    ("scores", plot_scores, "results"), ("madlad", plot_madlad, "results"), ("opus", plot_opus, "results"),
    ("reverse", plot_reverse, "results"), ("palrador", plot_palrador, "palrador")])
def test_each_figure_holds_the_data_of_the_result_file(name, plot, source):
    stored = json.loads((ROOT / "docs" / "img" / f"{name}.json").read_text(encoding="utf-8"))
    assert stored == plot.data()
    assert f"![{plot.alt(stored)}](img/{name}.png)" in PAGE
    assert f"`img/plot_{name}.py` makes this figure from `bench/{source}.json`." in PAGE
    assert (ROOT / "docs" / "img" / f"{name}.png").stat().st_size > 0


def test_the_scores_alt_text_claims_only_what_the_data_shows():
    d = plot_scores.data()
    d["chrf2"]["Full system"][0] = 0.0
    assert "above the copy on 6 of 7 sets and the rules alone on 6 of 7 sets" in plot_scores.alt(d)
    assert "on every set" not in plot_scores.alt(d)


def test_the_madlad_alt_text_claims_only_what_the_data_shows():
    d = plot_madlad.data()
    d["chrf2"]["Full system"][d["sets"].index("tatoeba.tsv")] = 40.0
    assert plot_madlad.alt(d) == (
        "chrF2 of MADLAD against the full system: the full system is ahead on 3 of 4 sets; "
        "on convencao.tsv MADLAD scores 55.9 and the full system 96.1.")


OVERLAP = json.loads((ROOT / "bench" / "opus-mt-overlap.json").read_text(encoding="utf-8"))
FIRST_STAGE = "pretraining (pt2mirandese synthetic)"
SECOND_STAGE = "fine-tune (native_backtranslated + wikisource_literary_v2)"


def test_the_opus_mt_outputs_have_one_row_for_each_gold_row():
    for system in ("opus-mt-pt-mwl", "opus-mt-mwl-pt"):
        for path in sorted((ROOT / "bench" / system).glob("*.tsv")):
            gold = evaluate.read(ROOT / "gold" / path.name)
            hyps = evaluate.read(path)
            assert [h["id"] for h in hyps] == [r["id"] for r in gold]
            assert all(h["hyp"].strip() for h in hyps)


def test_the_opus_mt_limits_are_those_of_the_overlap_file():
    sets = OVERLAP["sets"]
    # The overlap file counts the first stage before the training script removed the 3 pairs that are also in the second stage.
    assert f"used {OVERLAP['training pairs'][FIRST_STAGE] - 3:,} pairs: Portuguese sentences" in PAGE
    assert f"Of these {OVERLAP['training pairs'][SECOND_STAGE]:,} pairs, 60,364 were training pairs and 1,231" in PAGE
    test6, dev6 = sets["wikimedia_test.tsv"], sets["wikimedia_dev.tsv"]
    assert (f"shared with the first-stage pairs by {test6[FIRST_STAGE]['mwl_6gram']} rows of `wikimedia_test.tsv` and "
            f"{dev6[FIRST_STAGE]['mwl_6gram']} rows of `wikimedia_dev.tsv`, and with the second-stage pairs by "
            f"{test6[SECOND_STAGE]['mwl_6gram']} and {dev6[SECOND_STAGE]['mwl_6gram']} rows") in PAGE
    test, dev = sets["wikimedia_test.tsv"][FIRST_STAGE], sets["wikimedia_dev.tsv"][FIRST_STAGE]
    assert (f"{test['pt']} rows of {sets['wikimedia_test.tsv']['rows']:,} have their Portuguese side in the first-stage "
            f"pairs, and {test['pair']} have the whole pair") in PAGE
    assert f"the counts are {dev['pt']} and {dev['pair']} of {sets['wikimedia_dev.tsv']['rows']}" in PAGE
    assert sets["convencao.tsv"][SECOND_STAGE]["ids"]["pair"] == ["R06"]
    assert "In `convencao.tsv`, one row (R06) is in the second-stage pairs." in PAGE
    assert "No row of `tatoeba.tsv`, `sendim_sentences.tsv` or `sendim_vocab.tsv` is in the training pairs." in PAGE
    assert sets["convencao.tsv"][FIRST_STAGE]["pair"] == 0
    for name in ("tatoeba.tsv", "sendim_sentences.tsv", "sendim_vocab.tsv"):
        for stage in (FIRST_STAGE, SECOND_STAGE):
            assert sets[name][stage]["pt"] == sets[name][stage]["mwl"] == sets[name][stage]["pair"] == 0
