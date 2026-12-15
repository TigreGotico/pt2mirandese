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


def test_the_corpus_list_was_built_from_the_current_rules_and_data():
    # scripts/learn_lexicon.py writes the sha256 of the rules, the aligner, itself and every gold file it read. A
    # rule change, a new gold file or a hand edit of a gold file without a rebuild leaves a stale hash.
    listed = dict(reversed(line.split("  ", 1)) for line in (DATA / "lexicon.sources").read_text().splitlines())
    gold = {f"gold/{p.name}" for p in (ROOT / "gold").glob("*.tsv") if p.name != "cx_mint_era.tsv"}
    assert {f for f in listed if f.startswith("gold/")} == gold
    stale = [f for f, digest in listed.items() if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != digest]
    assert not stale, f"rebuild with scripts/learn_lexicon.py: {stale}"


def test_the_builder_ignores_the_list_on_disk(tree):
    # The builder compares the corpus with the rules alone. Its worker processes must not align with the list that
    # an earlier run left in data/, or each run builds on the one before.
    root, env = tree
    lexicon = root / "pt2mirandese" / "data" / "lexicon.tsv"
    build = [sys.executable, str(root / "scripts" / "learn_lexicon.py"), str(root / "gold" / "tatoeba.tsv"),
             str(root / "gold" / "convencao.tsv")]
    subprocess.run(build, check=True, capture_output=True, env=env, cwd=root)
    first = lexicon.read_text(encoding="utf-8")
    lexicon.write_text("pt\tmwl\tcount\ttotal\n" + "".join(
        f"{w}\tzzz\t9\t9\n" for w in ("o", "a", "de", "que", "não", "eu", "é", "lua", "nos")), encoding="utf-8")
    subprocess.run(build, check=True, capture_output=True, env=env, cwd=root)
    assert lexicon.read_text(encoding="utf-8") == first


def test_the_builder_forgets_the_verb_list_too():
    # The verb list derives from the word list. A builder that keeps it never finds the verbs it covers, and the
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
    # scripts/build_verbs.py reads the word lists and the gold files; a new word list without a new verb list leaves it stale.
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


def test_the_place_builder_reads_every_gold_file_but_the_machine_drafts(monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import build_places
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    read = []
    original = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: read.append(self.name) or original(self, *a, **k))
    build_places.lower_case_words()
    assert {"wikimedia_test.tsv", "wikimedia_dev.tsv"} <= set(read) and "cx_mint_era.tsv" not in read


def build_from(tree, **files):
    """Run the builder on synthetic gold files, written as `name -> [(pt, mwl)]` under the copy's tree."""
    root, env = tree
    (root / "synthetic").mkdir(exist_ok=True)
    paths = []
    for name, rows in files.items():
        path = root / "synthetic" / name
        path.write_text("id\tpt\tmwl\tkind\n" + "".join(f"{i}\t{pt}\t{mwl}\t{kind}\n"
                                                      for i, (pt, mwl, *kind) in enumerate(rows) for kind in [kind[0] if kind else ""]),
                        encoding="utf-8")
        paths.append(str(path))
    run = subprocess.run([sys.executable, str(root / "scripts" / "learn_lexicon.py"), *paths],
                         capture_output=True, text=True, env=env, cwd=root)
    return run, root / "pt2mirandese" / "data" / "lexicon.tsv"


def test_a_native_form_that_occurs_twice_beats_a_wikipedia_form_that_occurs_five_times(tree):
    # barco is in the rules as barco. Tatoeba (weight 3) writes naibe twice: 6. Wikipedia (weight 1) writes batel
    # five times: 5.
    native = [(f"vi o barco {n}", f"bi l naibe {n}") for n in ("ana", "rui")]
    wiki = [(f"vi o barco {n}", f"bi l batel {n}") for n in ("eva", "ivo", "ugo", "ema", "ari")]
    run, lexicon = build_from(tree, **{"tatoeba.tsv": native, "wikimedia_train.tsv": wiki})
    assert run.returncode == 0, run.stderr
    entries = {r["pt"]: r for r in load(lexicon)}
    assert (entries["barco"]["mwl"], entries["barco"]["count"], entries["barco"]["total"]) == ("naibe", "6", "11")


def test_a_pair_in_two_files_counts_once_at_the_higher_weight(tree):
    pairs = [(f"vi o barco {n}", f"bi l naibe {n}") for n in ("ana", "rui")]
    run, lexicon = build_from(tree, **{"tatoeba.tsv": pairs, "wikimedia_train.tsv": pairs})
    assert run.returncode == 0, run.stderr
    entries = {r["pt"]: r for r in load(lexicon)}
    assert (entries["barco"]["mwl"], entries["barco"]["count"], entries["barco"]["total"]) == ("naibe", "6", "6")


def test_a_form_that_occurs_once_does_not_enter_the_list_whatever_its_weight(tree):
    run, lexicon = build_from(tree, **{"tatoeba.tsv": [("vi o barco ana", "bi l naibe ana")]})
    assert run.returncode == 0, run.stderr
    assert "barco" not in {r["pt"] for r in load(lexicon)}


def test_a_heavy_form_that_occurs_once_does_not_beat_a_form_that_occurs_twice(tree):
    native = [("vi o barco ana", "bi l naibe ana")]
    wiki = [(f"vi o barco {n}", f"bi l batel {n}") for n in ("eva", "ivo")]
    run, lexicon = build_from(tree, **{"tatoeba.tsv": native, "wikimedia_train.tsv": wiki})
    assert run.returncode == 0, run.stderr
    entries = {r["pt"]: r for r in load(lexicon)}
    assert (entries["barco"]["mwl"], entries["barco"]["count"], entries["barco"]["total"]) == ("batel", "2", "5")


def test_a_sendim_clitic_compound_stays_out_of_the_word_list(tree):
    # Sendim writes dixo-le for disse-lhes, and the rules alone give the plural clitic (dixo-les).
    rows = [(f"disse-lhes {n}", f"dixo-le {n}") for n in ("ana", "rui")]
    run, lexicon = build_from(tree, **{"sendim_sentences.tsv": rows})
    assert run.returncode == 0, run.stderr
    assert "disse-lhes" not in {r["pt"] for r in load(lexicon)}
    run, lexicon = build_from(tree, **{"tatoeba.tsv": rows})
    assert "disse-lhes" in {r["pt"] for r in load(lexicon)}


def test_a_sendim_vocabulary_phrase_gives_no_one_word_form(tree):
    # sv_0025 pairs the phrase nevoeiro gelado with çanceinho; the word nevoeiro keeps its corpus form.
    rows = [(f"nevoeiro gelado {n}", f"çanceinho {n}", "phrase") for n in ("ana", "rui")]
    run, lexicon = build_from(tree, **{"sendim_vocab.tsv": rows})
    assert run.returncode == 0, run.stderr
    assert "nevoeiro" not in {r["pt"] for r in load(lexicon)}
    rows = [(pt, mwl, "word") for pt, mwl, _ in rows]
    run, lexicon = build_from(tree, **{"sendim_vocab.tsv": rows})
    assert "nevoeiro" in {r["pt"] for r in load(lexicon)}


def test_a_tie_in_weight_goes_to_the_form_in_more_rows(tree):
    # barco: aibe has weight 6 from two Tatoeba rows, batel has weight 6 from six Wikipedia rows. Alphabetical
    # order would pick aibe.
    native = [("vi o barco ana", "bi l aibe ana"), ("vi o barco rui", "bi l aibe rui")]
    wiki = [(f"vi o barco {n}", f"bi l batel {n}") for n in ("eva", "ivo", "ugo", "ema", "ari", "ota")]
    run, lexicon = build_from(tree, **{"tatoeba.tsv": native, "wikimedia_train.tsv": wiki})
    assert run.returncode == 0, run.stderr
    entries = {r["pt"]: r for r in load(lexicon)}
    assert (entries["barco"]["mwl"], entries["barco"]["count"]) == ("batel", "6")


def test_a_gold_file_without_a_weight_stops_the_builder(tree):
    run, _ = build_from(tree, **{"mystery.tsv": [("vi o barco", "bi l naibe")]})
    assert run.returncode != 0
    assert "mystery.tsv" in run.stderr
