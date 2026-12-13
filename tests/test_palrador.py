"""bench/palrador.json holds the scores of the L Palrador section of docs/evaluation.md. The file of outputs is not in the repository."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import compare_palrador
import evaluate

RESULT = json.loads((ROOT / "bench" / "palrador.json").read_text(encoding="utf-8"))
PAGE = (ROOT / "docs" / "evaluation.md").read_text(encoding="utf-8")


def test_the_result_file_covers_each_set_with_every_row_scored():
    assert tuple(RESULT["sets"]) == compare_palrador.SETS
    assert re.fullmatch("[0-9a-f]{64}", RESULT["sha256"])
    for name, r in RESULT["sets"].items():
        gold = len(evaluate.read(ROOT / "gold" / f"{name}.tsv"))
        assert (r["rows_in"], r["rows"]) == (gold, gold)


def test_the_page_holds_the_table_and_the_hash_of_the_result_file():
    assert compare_palrador.table(RESULT) in PAGE
    assert f"`{RESULT['sha256']}`" in PAGE


def test_the_page_states_the_limits_of_the_comparison():
    assert "L Palrador was called with its default variety, at 1 request per second." in PAGE
    assert "reference of `wikimedia_test.tsv` holds translations that editors made with Content Translation" in PAGE
    tatoeba = RESULT["sets"]["tatoeba"]
    assert tatoeba["palrador"]["chrf2"] > tatoeba["pt2mirandese"]["chrf2"]
    assert "On this set L Palrador scores higher" in PAGE


def test_the_page_does_not_hold_the_output_text_of_l_palrador():
    assert all(set(r["palrador"]) == {"exact", "chrf2"} for r in RESULT["sets"].values())
