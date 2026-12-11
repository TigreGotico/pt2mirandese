"""The word lists are up to date with the rules and the parallel data they come from."""
import csv
import hashlib
import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
DATA = ROOT / "pt2mirandese" / "data"


@pytest.fixture
def tree(tmp_path):
    """A copy of the package, scripts and gold files: the scripts rewrite the lists in the copy, never in ROOT."""
    for name in ("pt2mirandese", "scripts", "gold"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    # copytree keeps the permissions, and a read-only install must not make the copy read-only.
    subprocess.run(["chmod", "-R", "u+w", str(tmp_path)], check=True)
    # The scripts must import the copy's package, not an installed one that reads its own data.
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, (str(tmp_path), os.environ.get("PYTHONPATH"))))}
    return tmp_path, env


def load(path):
    return list(csv.DictReader(path.read_text(encoding="utf-8").splitlines(), delimiter="\t"))


def test_the_corpus_list_was_learned_from_the_current_rules_and_data():
    # scripts/learn_lexicon.py writes the sha256 of the rules, the aligner, itself and every gold file it read. A
    # rule change, a new gold file or a hand edit of a gold file without a relearn leaves a stale hash.
    listed = dict(reversed(line.split("  ", 1)) for line in (DATA / "lexicon.sources").read_text().splitlines())
    gold = {f"gold/{p.name}" for p in (ROOT / "gold").glob("*.tsv") if p.name != "cx_mint_era.tsv"}
    assert {f for f in listed if f.startswith("gold/")} == gold
    stale = [f for f, digest in listed.items() if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != digest]
    assert not stale, f"relearn with scripts/learn_lexicon.py: {stale}"


def test_the_learner_ignores_the_list_on_disk(tree):
    # The learner compares the corpus with the rules alone. Its worker processes must not align with the list that
    # an earlier run left in data/, or each run learns from the one before.
    root, env = tree
    lexicon = root / "pt2mirandese" / "data" / "lexicon.tsv"
    learn = [sys.executable, str(root / "scripts" / "learn_lexicon.py"), str(root / "gold" / "tatoeba.tsv"),
             str(root / "gold" / "convencao.tsv")]
    subprocess.run(learn, check=True, capture_output=True, env=env, cwd=root)
    first = lexicon.read_text(encoding="utf-8")
    lexicon.write_text("pt\tmwl\tcount\ttotal\n" + "".join(
        f"{w}\tzzz\t9\t9\n" for w in ("o", "a", "de", "que", "não", "eu", "é", "lua", "nos")), encoding="utf-8")
    subprocess.run(learn, check=True, capture_output=True, env=env, cwd=root)
    assert lexicon.read_text(encoding="utf-8") == first


def test_the_learner_forgets_the_verb_list_too():
    # The verb list derives from the word list. A learner that keeps it never learns the verbs it covers, and the
    # next build of the verb list loses them.
    import pt2mirandese
    sys.path.insert(0, str(ROOT / "scripts"))
    import learn_lexicon
    learn_lexicon.forget()
    assert not pt2mirandese.LEXICON and not pt2mirandese.LEXICON_VERB
    importlib.reload(pt2mirandese)


def test_wiktionary_entries_name_their_page():
    entries = load(DATA / "wiktionary.tsv")
    assert entries
    assert all(e["source_url"].startswith("https://pt.wiktionary.org/wiki/") for e in entries)


def test_entries_are_single_lowercase_words():
    for name in ("lexicon.tsv", "wiktionary.tsv"):
        for e in load(DATA / name):
            assert e["pt"] == e["pt"].lower() and " " not in e["pt"] and " " not in e["mwl"] and e["mwl"], e


def test_the_verb_list_is_current(tree):
    # scripts/build_verbs.py reads the word lists and the gold files; a relearn without a rebuild leaves it stale.
    root, env = tree
    subprocess.run([sys.executable, str(root / "scripts" / "build_verbs.py")], check=True, capture_output=True, env=env,
                   cwd=root)
    assert (root / "pt2mirandese" / "data" / "verbs.tsv").read_bytes() == (DATA / "verbs.tsv").read_bytes(), \
        "rebuild with scripts/build_verbs.py"


def test_the_place_list_has_places_and_no_given_name():
    from pt2mirandese import NAMES, PLACES
    assert {"Lisboa": "city", "Portugal": "country", "Rio de Janeiro": "city", "Miranda do Douro": "city"}.items() <= PLACES.items()
    assert not set(PLACES) & NAMES
    assert not {"Maria", "Teresa", "Lima"} & set(PLACES)
    assert {PLACES[n] for n in ("Vitória", "Esperança", "Raposa")} == {"word"}


def test_the_place_builder_never_reads_the_held_out_set(monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import build_places
        import evaluate
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    assert build_places.HELD_OUT == evaluate.HELD_OUT
    read = []
    original = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: read.append(self.name) or original(self, *a, **k))
    build_places.lower_case_words()
    assert read and evaluate.HELD_OUT not in read
