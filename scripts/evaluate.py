"""Score the translator on a gold file against copying the Portuguese.

A hypothesis counts as exact when it equals the reference or any alternative after lowercasing and apostrophe
normalisation. chrF2 is corpus chrF from sacrebleu against the main reference.

    python scripts/evaluate.py gold/wikimedia_dev.tsv [--errors N]
    python scripts/evaluate.py gold/wikimedia_dev.tsv --hyps bench/madlad    # another system's output
    python scripts/evaluate.py gold/wikimedia_test.tsv --lexicon bench/lexicon_without_test.tsv    # held out
    python scripts/evaluate.py --write bench/results.json                    # the result file behind docs/evaluation.md
"""
import argparse
import csv
import json
import re
from contextlib import contextmanager, nullcontext
from pathlib import Path

from sacrebleu.metrics import CHRF

import pt2mirandese
from pt2mirandese import (COMMON, CONVENCAO, LEARNED, LEXICON, LEXICON_VERB, LH, NAMES, NATIVE, NATIVE_VERB,
                          _load, translate)


def norm(s):
    return " ".join(s.lower().replace("’", "'").replace("´", "'").split())


def refs(r):
    return {norm(r["mwl"])} | {norm(a) for a in r["alt"].split("|") if a.strip()}


def score(rows, hyps):
    exact = sum(norm(h) in refs(r) for h, r in zip(hyps, rows))
    chrf = CHRF().corpus_score([norm(h) for h in hyps], [[norm(r["mwl"]) for r in rows]]).score
    return exact / len(rows), chrf


def read(path):
    return list(csv.DictReader(Path(path).read_text(encoding="utf-8").splitlines(), delimiter="\t"))


def saved_hyps(directory, name, rows):
    saved = {h["id"]: h["hyp"] for h in read(Path(directory) / name)}
    return [saved[r["id"]] for r in rows]


@contextmanager
def no_lexicon():
    """Empty every word list in data/ for the body of the block, then put them back."""
    lists = (LEXICON, CONVENCAO, LEXICON_VERB, NATIVE, NATIVE_VERB, LH, NAMES, COMMON)
    saved = [x.copy() for x in lists]
    lh_verb = pt2mirandese.LH_VERB
    for x in lists:
        x.clear()
    pt2mirandese.LH_VERB = re.compile("(?!)")
    try:
        yield
    finally:
        for x, old in zip(lists, saved):
            x.update(old)
        pt2mirandese.LH_VERB = lh_verb


def corpus_list(path):
    """Replace the learned corpus list (data/lexicon.tsv) with the list in ``path``, and drop the verb list,
    which data/lexicon.tsv and every gold file feed."""
    learned = {r["pt"]: r["mwl"] for r in read(path)}
    LEXICON.clear()
    LEXICON.update(_load("wiktionary.tsv") | _load("lhenguabase.tsv") | learned)
    LEARNED.clear()
    LEARNED.update(learned)
    LEXICON_VERB.clear()


ROOT = Path(__file__).parent.parent
#: The set that scripts/learn_lexicon.py --without leaves out, and the corpus list it then writes.
HELD_OUT, HELD_OUT_LIST = "wikimedia_test.tsv", ROOT / "bench" / "lexicon_without_test.tsv"
#: The sets scored with the word model too: the others take minutes with it.
LM_SETS = {"wikimedia_test.tsv", "wikimedia_dev.tsv", "tatoeba.tsv", "convencao.tsv"}
#: The sets of the result file, in the row order of the tables in docs/evaluation.md.
SETS = ("wikimedia_test.tsv", "wikimedia_dev.tsv", "tatoeba.tsv", "convencao.tsv", "wikipedia_mined.tsv")


def results(sets=SETS):
    """The scores of each system on each set. It clears the word lists, so call it once per process."""
    gold = {name: read(ROOT / "gold" / name) for name in sets}

    def cell(name, hyps):
        exact, chrf = score(gold[name], hyps)
        return {"exact": round(exact, 3), "chrf2": round(chrf, 1)}

    out = {name: {"rows": len(rows), "copy": cell(name, [r["pt"] for r in rows]),
                  "full": cell(name, [translate(r["pt"]) for r in rows])} for name, rows in gold.items()}
    for name, rows in gold.items():
        if (ROOT / "bench" / "madlad" / name).exists():
            out[name]["madlad"] = cell(name, saved_hyps(ROOT / "bench" / "madlad", name, rows))
    for name in LM_SETS & gold.keys():
        out[name]["full_lm"] = cell(name, [translate(r["pt"], lm=True) for r in gold[name]])
    if HELD_OUT in gold:
        corpus_list(HELD_OUT_LIST)
        for name in ("wikimedia_test.tsv", "wikimedia_dev.tsv") if "wikimedia_dev.tsv" in gold else (HELD_OUT,):
            out[name]["held_out"] = cell(name, [translate(r["pt"]) for r in gold[name]])
            out[name]["held_out_lm"] = cell(name, [translate(r["pt"], lm=True) for r in gold[name]])
    with no_lexicon():
        for name, rows in gold.items():
            out[name]["rules"] = cell(name, [translate(r["pt"]) for r in rows])
    return out


def scores_table(res):
    """The Scores table of docs/evaluation.md."""
    lines = ["| Set | Rows | Copy: chrF2 | Rules alone: exact | Rules alone: chrF2 | Full system: exact | Full system: chrF2 |",
             "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    lines += [f"| `{name}` | {r['rows']:,} | {r['copy']['chrf2']:.1f} | {r['rules']['exact']:.3f} | {r['rules']['chrf2']:.1f} "
              f"| {r['full']['exact']:.3f} | {r['full']['chrf2']:.1f} |" for name, r in res.items()]
    return "\n".join(lines)


def madlad_table(res):
    """The MADLAD table of docs/evaluation.md."""
    lines = ["| Set | MADLAD: exact | MADLAD: chrF2 |", "| :--- | ---: | ---: |"]
    lines += [f"| `{name}` | {r['madlad']['exact']:.3f} | {r['madlad']['chrf2']:.1f} |"
              for name, r in res.items() if "madlad" in r]
    return "\n".join(lines)


def held_out_table(res):
    """The held-out table of docs/evaluation.md."""
    r = res[HELD_OUT]
    lines = [f"| Word lists on `{HELD_OUT}` | Exact | chrF2 |", "| :--- | ---: | ---: |"]
    lines += [f"| {label} | {r[key]['exact']:.3f} | {r[key]['chrf2']:.1f} |" for label, key in (
        ("None: the rules alone", "rules"), ("Learned without the test sentences, no verb list", "held_out"),
        ("Learned from every file", "full"), ("MADLAD", "madlad"))]
    return "\n".join(lines)


def lm_table(res):
    """The word-model table of docs/evaluation.md."""
    lines = ["| Set | Word lists | Without the model: exact | Without the model: chrF2 | With the model: exact | With the model: chrF2 |",
             "| :--- | :--- | ---: | ---: | ---: | ---: |"]
    for name in ("wikimedia_test.tsv", "wikimedia_dev.tsv"):
        for label, plain, model in (("Without the test sentences", "held_out", "held_out_lm"),
                                    ("From every file", "full", "full_lm")):
            r = res[name]
            lines.append(f"| `{name}` | {label} | {r[plain]['exact']:.3f} | {r[plain]['chrf2']:.1f} "
                         f"| {r[model]['exact']:.3f} | {r[model]['chrf2']:.1f} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gold", nargs="*")
    ap.add_argument("--errors", type=int, default=0)
    ap.add_argument("--no-lexicon", action="store_true", help="score the rules alone, without the word lists in data/")
    ap.add_argument("--lexicon", metavar="FILE", help="score with the corpus list in FILE in place of data/lexicon.tsv, "
                    "and with no verb list (bench/lexicon_without_test.tsv for the held-out score)")
    ap.add_argument("--lm", action="store_true", help="let the word model pick between the candidate outputs")
    ap.add_argument("--hyps", help="score the hypotheses in DIR/<gold file> (id, hyp) instead of the translator")
    ap.add_argument("--write", metavar="FILE", help="write the scores of every system on every set to FILE as JSON")
    args = ap.parse_args()
    if args.write:
        res = results()
        Path(args.write).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        print(f"{len(SETS)} sets in, {len(res)} out: {args.write}\n\n{scores_table(res)}\n\n{held_out_table(res)}"
              f"\n\n{lm_table(res)}\n\n{madlad_table(res)}")
        return
    if not args.gold:
        ap.error("give a gold file, or --write FILE")
    name = Path(args.hyps).name if args.hyps else "pt2mirandese"
    if args.lexicon:
        corpus_list(args.lexicon)
    with no_lexicon() if args.no_lexicon else nullcontext():
        print(f"| Set | Rows | Copy exact | Copy chrF2 | {name} exact | {name} chrF2 |\n| --- | ---: | ---: | ---: | ---: | ---: |")
        for path in args.gold:
            rows = read(path)
            hyps = saved_hyps(args.hyps, Path(path).name, rows) if args.hyps else [translate(r["pt"], lm=args.lm) for r in rows]
            (ce, cc), (re_, rc) = score(rows, [r["pt"] for r in rows]), score(rows, hyps)
            print(f"| {Path(path).name} | {len(rows)} | {ce:.3f} | {cc:.1f} | {re_:.3f} | {rc:.1f} |")
            shown = 0
            for h, r in zip(hyps, rows):
                if shown < args.errors and norm(h) not in refs(r):
                    print(f"{r['id']}\n  pt  {r['pt']}\n  ref {r['mwl']}\n  hyp {h}")
                    shown += 1


if __name__ == "__main__":
    main()
