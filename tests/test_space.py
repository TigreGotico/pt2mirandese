"""space/index.html is the page of the demo Space: it installs the newest alpha and its examples are gold rows."""
import csv
import re
from pathlib import Path

import pytest

from pt2mirandese import translate

ROOT = Path(__file__).parent.parent
PAGE = (ROOT / "space" / "index.html").read_text(encoding="utf-8")
GOLD = list(csv.DictReader((ROOT / "gold" / "tatoeba.tsv").read_text(encoding="utf-8").splitlines(), delimiter="\t"))
EXAMPLES = re.findall(r'^    "(.*)",$', re.search(r"  pt: \[(.*?)\n  \],", PAGE, re.S).group(1), re.MULTILINE)


def test_each_example_is_the_portuguese_side_of_a_gold_row():
    assert len(EXAMPLES) == 5
    assert set(EXAMPLES) <= {r["pt"] for r in GOLD}


@pytest.mark.parametrize("example", EXAMPLES)
def test_each_example_translates_to_its_gold_row(example):
    assert translate(example) == next(r["mwl"] for r in GOLD if r["pt"] == example)


def test_the_page_installs_the_newest_prerelease_and_shows_its_version():
    assert 'install.callKwargs("pt2mirandese>=0.4.0a1", {pre: true})' in PAGE
    assert '<span id="version"></span>' in PAGE
    assert '$("version").textContent = "pt2mirandese " + version' in PAGE


def test_the_page_names_the_mirandese_tatoeba_sentence_of_each_example():
    # A gold id is the Tatoeba number of the Mirandese sentence (scripts/make_gold.py).
    ids = {r["pt"]: r["id"].removeprefix("t") for r in GOLD}
    named = re.search(r"as traduções humanas das mesmas cinco frases, as frases ([\d, e]+)\.", PAGE).group(1)
    assert re.findall(r"\d+", named) == [ids[e] for e in EXAMPLES]


def test_the_page_and_the_space_readme_agree_on_the_native_review():
    sentence = "native speaker corrected some words and rules"
    assert sentence in PAGE
    assert sentence in (ROOT / "space" / "README.md").read_text(encoding="utf-8")
