"""The word tables of pt2mirandese/data/*.tsv: each row has its columns, and the loaded names hold known entries."""
from pathlib import Path

import pytest

import pt2mirandese as m

DATA = Path(m.__file__).parent / "data"
COLUMNS = {"closed.tsv": 2, "article_after.tsv": 3, "enclitic.tsv": 2, "noun_gender.tsv": 2, "word_classes.tsv": 2}


@pytest.mark.parametrize("name", COLUMNS)
def test_every_row_has_its_columns_and_no_stray_space(name):
    rows = [l for l in (DATA / name).read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    assert rows
    for row in rows:
        cells = row.split("\t")
        assert len(cells) == COLUMNS[name], row
        assert all(c and c == c.strip() for c in cells), row


def test_the_loaded_tables_hold_the_entries_of_the_convencao_and_the_corpus_notes():
    assert m.CLOSED["do"] == "de l"
    assert m.CLOSED["cem"] == "cien"
    assert m.ARTICLE_AFTER["com"] == {"o": "cul", "a": "cula", "os": "culs", "as": "culas"}
    assert m.ENCLITIC["mo"] == "me-lo"
    assert m.NOUN_GENDER["calor"] == "f"
    assert {"pé", "partir"} <= m.PREP_A_BEFORE
    assert "nunca" in m.BEFORE_CLITIC
    assert {"sol", "calor"} <= m.MUITO_NOUN
    assert "têm" in m.MUITO_VERB
    assert "puseram" in m.FINITE_IRREGULAR
