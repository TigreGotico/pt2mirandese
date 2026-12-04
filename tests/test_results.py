"""bench/results.json holds the scores of docs/evaluation.md, and the scripts still give them."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import evaluate

RESULTS = json.loads((ROOT / "bench" / "results.json").read_text(encoding="utf-8"))
PAGE = (ROOT / "docs" / "evaluation.md").read_text(encoding="utf-8")
#: wikipedia_mined.tsv takes 4 minutes to score, so the fresh run leaves it out.
FAST = evaluate.SETS[:4]


def test_the_result_file_has_every_set_and_system():
    assert tuple(RESULTS) == evaluate.SETS
    assert [sorted(r) for r in RESULTS.values()] == [["copy", "full", "madlad", "rows", "rules"]] * 4 + [
        ["copy", "full", "rows", "rules"]]


def test_a_fresh_run_gives_the_result_file():
    # A process of its own: results() empties the word lists.
    code = "import json, sys, evaluate; print(json.dumps(evaluate.results(sys.argv[1:])))"
    out = subprocess.run([sys.executable, "-c", code, *FAST],
                         cwd=ROOT / "scripts", capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == {name: RESULTS[name] for name in FAST}


def test_the_page_holds_the_two_tables_of_the_result_file():
    assert evaluate.scores_table(RESULTS) in PAGE
    assert evaluate.madlad_table(RESULTS) in PAGE


def test_the_numbers_in_the_text_of_the_page_are_those_of_the_result_file():
    for name in ("convencao.tsv", "wikimedia_dev.tsv"):
        r = RESULTS[name]
        assert (f"| {name} | {r['rows']} | {r['copy']['exact']:.3f} | {r['copy']['chrf2']:.1f} "
                f"| {r['full']['exact']:.3f} | {r['full']['chrf2']:.1f} |") in PAGE
    assert f"there the translator scores {RESULTS['tatoeba.tsv']['full']['chrf2']:.1f}:" in PAGE
