"""evaluate.py --hyps scores saved output with the same metrics as the translator."""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
GOLD = ROOT / "gold" / "convencao.tsv"


def run(tmp_path, column):
    rows = list(csv.DictReader(GOLD.read_text(encoding="utf-8").splitlines(), delimiter="\t"))
    with open(tmp_path / GOLD.name, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["id", "hyp"])
        w.writerows((r["id"], r[column]) for r in rows)
    out = subprocess.run([sys.executable, ROOT / "scripts" / "evaluate.py", GOLD, "--hyps", tmp_path],
                         capture_output=True, text=True, check=True).stdout
    return out.splitlines()[-1].strip("| ").split(" | ")


def test_the_references_score_full_marks(tmp_path):
    assert run(tmp_path, "mwl")[4:] == ["1.000", "100.0"]


def test_a_copy_of_the_portuguese_scores_as_the_copy_columns(tmp_path):
    cells = run(tmp_path, "pt")
    assert cells[4:] == cells[2:4]


def test_no_lexicon_drops_the_verb_list_too(tmp_path):
    # The verb list comes from the word lists: ficaram > quedórun. The rules alone write ficórun.
    gold = tmp_path / "verbs.tsv"
    gold.write_text("id\tpt\tmwl\talt\nv1\tEles ficaram.\tEilhes ficórun.\t\n", encoding="utf-8")
    out = subprocess.run([sys.executable, ROOT / "scripts" / "evaluate.py", gold, "--no-lexicon"],
                         capture_output=True, text=True, check=True).stdout
    assert out.splitlines()[-1].strip("| ").split(" | ")[4] == "1.000"


CHECK_LISTS = """
import evaluate
import pt2mirandese as p

lists = {"LEXICON": p.LEXICON, "CONVENCAO": p.CONVENCAO, "LEXICON_VERB": p.LEXICON_VERB, "NATIVE": p.NATIVE,
         "NATIVE_VERB": p.NATIVE_VERB, "LH": p.LH, "NAMES": p.NAMES, "COMMON": p.COMMON}
before = {k: len(v) for k, v in lists.items()}
assert all(before.values()), before
with evaluate.no_lexicon():
    assert {k: len(v) for k, v in lists.items()} == dict.fromkeys(lists, 0)
    assert not p.LH_VERB.fullmatch("lhabar")
    assert p.translate("brincar") == p.rules("brincar")
assert {k: len(v) for k, v in lists.items()} == before
assert p.LH_VERB.fullmatch("lhabar")
assert p.translate("brincar") == "gaiar"
"""


def test_no_lexicon_empties_every_word_list_in_data_and_puts_it_back():
    # A process of its own: test_data.py reloads the package.
    subprocess.run([sys.executable, "-c", CHECK_LISTS], cwd=ROOT / "scripts", check=True)


def test_no_lexicon_drops_the_native_and_lh_lists_too(tmp_path):
    # native.tsv gives brincar > gaiar (gaiában) and lh.tsv gives lhado. The rules alone write -ava > -aba, -am > -an
    # and keep initial l-.
    gold = tmp_path / "lists.tsv"
    gold.write_text("id\tpt\tmwl\talt\nv1\tbrincavam\tbrincában\t\nv2\tlado\tlado\t\n", encoding="utf-8")
    out = subprocess.run([sys.executable, ROOT / "scripts" / "evaluate.py", gold, "--no-lexicon"],
                         capture_output=True, text=True, check=True).stdout
    assert out.splitlines()[-1].strip("| ").split(" | ")[4] == "1.000"
