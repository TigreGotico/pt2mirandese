"""A line of capitals translates to the capitals of the translation of the same line in lower case."""
import csv
from pathlib import Path

import pytest

from pt2mirandese import translate

LINES = [
    "é o fim",               # o > la: the article takes the gender of fin
    "é a quelor",            # a > l: the article takes the gender of quelor
    "do fim",                # contraction de + l > de la
    "ao fim",
    "aos fins",              # contraction and plural article
    "pelo fim",
    "no fim",
    "os fins",
    "é o fim da ONU",
]


@pytest.mark.parametrize("line", LINES)
def test_capitals_match_the_lowercase_translation(line):
    assert translate(line.upper()) == translate(line).upper()


def test_slot_and_acronym_stay_as_they_are():
    assert translate("É O FIM DA {name} E DA TV") == "YE LA FIN DE LA {name} I DE LA TV"


def test_issue_sentence():
    assert translate("É O FIM") == "YE LA FIN"


def test_feminine_to_masculine_article():
    assert translate("É A QUELOR") == "YE L QUELOR"


def test_mixed_case_line_is_unchanged():
    assert translate("É o fim") == "Ye la fin"


GOLD = Path(__file__).parent.parent / "gold"
# Rows where the capitals line differs from the upper-cased lowercase translation, with the reason.
KNOWN = {
    "R01": "elision la a > l'a is not applied in capitals",
    "R02": "elision la a > l'a is not applied in capitals",
    "R18": "a lone É is the letter, not the word",
    "t8406327": "nos before a verb is not read as the pronoun mos in capitals",
    "t12374698": "MIM is a Roman numeral",
    "t12578550": "elision l h > l'h is not applied in capitals",
}


def _rows():
    for name in ("convencao", "tatoeba"):
        with open(GOLD / f"{name}.tsv", encoding="utf-8", newline="") as f:
            yield from csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)


def test_gold_capitals_match_lowercase_translation():
    rows = [r for r in _rows() if r["pt"].upper() != r["pt"].lower()]
    differ = {r["id"] for r in rows if translate(r["pt"].upper()) != translate(r["pt"].lower()).upper()}
    print(f"{len(rows)} rows in, {len(differ)} differ")
    assert differ == set(KNOWN)
