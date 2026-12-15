"""Score the translator on a gold file against copying the Portuguese.

A hypothesis counts as exact when it equals the reference or any alternative after lowercasing and apostrophe
normalisation. chrF2 is corpus chrF from sacrebleu against the main reference.

    python scripts/evaluate.py gold/wikimedia_dev.tsv [--errors N]
    python scripts/evaluate.py gold/wikimedia_dev.tsv --hyps bench/madlad    # another system's output
    python scripts/evaluate.py gold/wikimedia_test.tsv --no-lexicon         # the rules alone
    python scripts/evaluate.py gold/wikimedia_dev.tsv --reverse            # Mirandese to Portuguese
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
from pt2mirandese import (COMMON, CONVENCAO, LEXICON, LEXICON_VERB, LH, NAMES, NATIVE, NATIVE_VERB, PLACES, translate)
from pt2mirandese.reverse import to_portuguese


def norm(s):
    return " ".join(s.lower().replace("’", "'").replace("´", "'").split())


def refs(r):
    return {norm(r["mwl"])} | {norm(a) for a in r["alt"].split("|") if a.strip()}


def score(rows, hyps):
    exact = sum(norm(h) in refs(r) for h, r in zip(hyps, rows))
    chrf = CHRF().corpus_score([norm(h) for h in hyps], [[norm(r["mwl"]) for r in rows]]).score
    return exact / len(rows), chrf


def score_reverse(rows, hyps):
    """Exact match and corpus chrF2 of Portuguese hypotheses against the `pt` column."""
    exact = sum(norm(h) == norm(r["pt"]) for h, r in zip(hyps, rows))
    chrf = CHRF().corpus_score([norm(h) for h in hyps], [[norm(r["pt"]) for r in rows]]).score
    return exact / len(rows), chrf


def read(path):
    return list(csv.DictReader(Path(path).read_text(encoding="utf-8").splitlines(), delimiter="\t"))


def saved_hyps(directory, name, rows):
    saved = {h["id"]: h["hyp"] for h in read(Path(directory) / name)}
    return [saved[r["id"]] for r in rows]


@contextmanager
def no_lexicon():
    """Empty every word list in data/ for the body of the block, then put them back."""
    lists = (LEXICON, CONVENCAO, LEXICON_VERB, NATIVE, NATIVE_VERB, LH, NAMES, COMMON, PLACES)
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


ROOT = Path(__file__).parent.parent
#: The sets of the result file, in the row order of the tables in docs/evaluation.md.
SETS = ("wikimedia_test.tsv", "wikimedia_dev.tsv", "tatoeba.tsv", "convencao.tsv", "wikipedia_mined.tsv",
        "sendim_sentences.tsv", "sendim_vocab.tsv")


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
    for name, rows in gold.items():
        if (ROOT / "bench" / "opus-mt-pt-mwl" / name).exists():
            out[name]["opus"] = cell(name, saved_hyps(ROOT / "bench" / "opus-mt-pt-mwl", name, rows))
    for name, rows in gold.items():
        for key, hyps in (("reverse", [to_portuguese(r["mwl"]) for r in rows]), ("reverse_copy", [r["mwl"] for r in rows])):
            exact, chrf = score_reverse(rows, hyps)
            out[name][key] = {"exact": round(exact, 3), "chrf2": round(chrf, 1)}
        if (ROOT / "bench" / "opus-mt-mwl-pt" / name).exists():
            exact, chrf = score_reverse(rows, saved_hyps(ROOT / "bench" / "opus-mt-mwl-pt", name, rows))
            out[name]["opus_reverse"] = {"exact": round(exact, 3), "chrf2": round(chrf, 1)}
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


def opus_table(res):
    """The opus-mt table of docs/evaluation.md."""
    lines = ["| Set | Rows | opus-mt-pt-mwl: exact | opus-mt-pt-mwl: chrF2 | Full system: chrF2 "
             "| opus-mt-mwl-pt: exact | opus-mt-mwl-pt: chrF2 | `to_portuguese`: chrF2 |",
             "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    lines += [f"| `{name}` | {r['rows']:,} | {r['opus']['exact']:.3f} | {r['opus']['chrf2']:.1f} | {r['full']['chrf2']:.1f} "
              f"| {r['opus_reverse']['exact']:.3f} | {r['opus_reverse']['chrf2']:.1f} | {r['reverse']['chrf2']:.1f} |"
              for name, r in res.items() if "opus" in r]
    return "\n".join(lines)


def reverse_table(res):
    """The Mirandese to Portuguese table of docs/evaluation.md."""
    lines = ["| Set | Rows | Copy: exact | Copy: chrF2 | `to_portuguese`: exact | `to_portuguese`: chrF2 |",
             "| :--- | ---: | ---: | ---: | ---: | ---: |"]
    lines += [f"| `{name}` | {r['rows']:,} | {r['reverse_copy']['exact']:.3f} | {r['reverse_copy']['chrf2']:.1f} "
              f"| {r['reverse']['exact']:.3f} | {r['reverse']['chrf2']:.1f} |" for name, r in res.items()]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gold", nargs="*")
    ap.add_argument("--errors", type=int, default=0)
    ap.add_argument("--no-lexicon", action="store_true", help="score the rules alone, without the word lists in data/")
    ap.add_argument("--hyps", help="score the hypotheses in DIR/<gold file> (id, hyp) instead of the translator")
    ap.add_argument("--reverse", action="store_true", help="score to_portuguese, Mirandese to Portuguese, against the pt column")
    ap.add_argument("--write", metavar="FILE", help="write the scores of every system on every set to FILE as JSON")
    args = ap.parse_args()
    if args.write:
        res = results()
        Path(args.write).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        print(f"{len(SETS)} sets in, {len(res)} out: {args.write}\n\n{scores_table(res)}\n\n{madlad_table(res)}\n\n{opus_table(res)}\n\n{reverse_table(res)}")
        return
    if not args.gold:
        ap.error("give a gold file, or --write FILE")
    if args.reverse:
        print("| Set | Rows | Copy exact | Copy chrF2 | to_portuguese exact | to_portuguese chrF2 |\n| --- | ---: | ---: | ---: | ---: | ---: |")
        for path in args.gold:
            rows = read(path)
            hyps = [to_portuguese(r["mwl"]) for r in rows]
            (ce, cc), (re_, rc) = score_reverse(rows, [r["mwl"] for r in rows]), score_reverse(rows, hyps)
            print(f"| {Path(path).name} | {len(rows)} | {ce:.3f} | {cc:.1f} | {re_:.3f} | {rc:.1f} |")
            shown = 0
            for h, r in zip(hyps, rows):
                if shown < args.errors and norm(h) != norm(r["pt"]):
                    print(f"{r['id']}\n  mwl {r['mwl']}\n  ref {r['pt']}\n  hyp {h}")
                    shown += 1
        return
    name = Path(args.hyps).name if args.hyps else "pt2mirandese"
    with no_lexicon() if args.no_lexicon else nullcontext():
        print(f"| Set | Rows | Copy exact | Copy chrF2 | {name} exact | {name} chrF2 |\n| --- | ---: | ---: | ---: | ---: | ---: |")
        for path in args.gold:
            rows = read(path)
            hyps = saved_hyps(args.hyps, Path(path).name, rows) if args.hyps else [translate(r["pt"]) for r in rows]
            (ce, cc), (re_, rc) = score(rows, [r["pt"] for r in rows]), score(rows, hyps)
            print(f"| {Path(path).name} | {len(rows)} | {ce:.3f} | {cc:.1f} | {re_:.3f} | {rc:.1f} |")
            shown = 0
            for h, r in zip(hyps, rows):
                if shown < args.errors and norm(h) not in refs(r):
                    print(f"{r['id']}\n  pt  {r['pt']}\n  ref {r['mwl']}\n  hyp {h}")
                    shown += 1


if __name__ == "__main__":
    main()
