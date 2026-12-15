"""Write data/lexicon.tsv: the words whose Mirandese form the rules do not give.

The script aligns the words of every parallel pair in gold/ (scripts/align.py) with the word list switched off, so
each Portuguese word is compared with the rules' output. Each file has a weight, SOURCE_WEIGHT, and a pair counts
with the weight of its file. A pair that occurs in more than one file counts once, with the highest weight. A word
goes into the list when it has a one-word Mirandese form that occurs at least MIN_COUNT times, whatever the weight.
Of these forms the heaviest wins, and a tie in weight goes to the form in more rows. It covers at least MIN_SHARE of the word's weighted one-word alignments, outweighs
the rules' output and differs from it. The translators split on some words (lhéngua and léngua), so the heaviest
form wins without a majority. A form that occurs once never enters the list, even with a high weight. The columns count and total of data/lexicon.tsv hold the weighted sums.

The weights follow how far the Mirandese side is native writing. The Convenção rows (5) come from the orthography
itself. The Tatoeba sentences (3) are short sentences that Mirandese speakers wrote. The Sendim pairs (3) are text that Amadeu Ferreira wrote in the Sendim variety. The Wikimedia pairs (1) are
Wikipedia articles that editors translated from Portuguese, the mined pairs (1) are Mirandese Wikipedia sentences
that are partly machine translation, and the back-translated pairs (1) are that text with a machine-made Portuguese
side. A file that SOURCE_WEIGHT does not name stops the build. A perfect
in -aram, -eram or -iram keeps the Convenção ending (-órun, -írun): the corpus writes some of them -an, which is
the future. A word the Convenção prints (data/convencao.tsv) is not added: its form wins. The list builds on every file in gold/. The Sendim vocabulary phrases and the clitic compounds of the two Sendim files stay out: a phrase gives no one-word form, and the rules handle the compounds.
scripts/evaluate.py --no-lexicon scores the rules without it.

    python scripts/learn_lexicon.py              # every file in gold/
    python scripts/learn_lexicon.py FILE ...     # these files only
"""
import argparse
import csv
import hashlib
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

from align import TOKEN, align

import pt2mirandese

MIN_COUNT, MIN_SHARE = 2, 0.4
ROOT = Path(__file__).parent.parent
GOLD = ROOT / "gold"
NOT_PAIRS = {"cx_mint_era.tsv"}
SENDIM = {"sendim_sentences.tsv", "sendim_vocab.tsv"}
# Sendim writes a clitic compound with one clitic form for both numbers (disse-lhes > dixo-le), so the rules give it.
CLITIC_COMPOUND = re.compile(r"-(?:lhes?|se|me|te|nos|vos|los?|las?|os?|as?)(?:-|$)")
SOURCE_WEIGHT = {
    "convencao.tsv": 5,
    "tatoeba.tsv": 3,
    "sendim_sentences.tsv": 3,
    "sendim_vocab.tsv": 3,
    "wikimedia_train.tsv": 1,
    "wikimedia_dev.tsv": 1,
    "wikimedia_test.tsv": 1,
    "wikipedia_mined.tsv": 1,
    "wikipedia_backtranslated.tsv": 1,
}
CODE = ["pt2mirandese/__init__.py", "pt2mirandese/data/convencao.tsv", "pt2mirandese/data/closed.tsv",
        "pt2mirandese/data/article_after.tsv", "pt2mirandese/data/enclitic.tsv", "pt2mirandese/data/noun_gender.tsv",
        "pt2mirandese/data/word_classes.tsv", "scripts/align.py", "scripts/learn_lexicon.py"]


def inputs(paths):
    """The sha256 of every file the list depends on, written to data/lexicon.sources."""
    files = CODE + sorted(str(Path(p).resolve().relative_to(ROOT)) for p in paths)
    return "".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}\n" for f in files)


def read(path):
    return csv.DictReader(Path(path).read_text(encoding="utf-8").splitlines(), delimiter="\t")


def forget():
    # Each worker process imports pt2mirandese afresh, with the lists on disk loaded. The verb list comes from the
    # word list, so it goes too, or a verb it covers is never found and drops out of the next build.
    pt2mirandese.LEXICON.clear()
    pt2mirandese.LEXICON_VERB.clear()


def pair_words(item):
    (pt, mwl), (weight, sendim_only) = item
    aligned = align(TOKEN.findall(pt), TOKEN.findall(mwl))
    return weight, [(p, m) for p, m in aligned if not (sendim_only and CLITIC_COMPOUND.search(p))]


def select(counts, seen):
    """The rows (pt, mwl, count, total) of the word list. counts and seen map a word to its forms: the weighted and
    the plain number of alignments."""
    out = []
    for p, c in counts.items():
        rules = pt2mirandese.word(p)
        words = Counter({m: k for m, k in c.items() if m and " " not in m})
        if p in pt2mirandese.CLOSED or p in pt2mirandese.CONVENCAO or not words or rules.endswith("run"):
            continue
        attested = {m: k for m, k in words.items() if seen[p][m] >= MIN_COUNT}
        if not attested:
            continue
        form, n = min(attested.items(), key=lambda fn: (-fn[1], -seen[p][fn[0]], fn[0]))
        total = sum(words.values())
        if n / total < MIN_SHARE or n <= words[rules] or pt2mirandese._lh(form) == rules:
            continue
        out.append((p, form, n, total))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    args = ap.parse_args()
    forget()
    paths = args.files or sorted(str(p) for p in GOLD.glob("*.tsv") if p.name not in NOT_PAIRS)
    unknown = sorted({Path(p).name for p in paths} - SOURCE_WEIGHT.keys())
    if unknown:
        sys.exit(f"no weight in SOURCE_WEIGHT for {', '.join(unknown)}")
    rows, pairs = 0, {}
    for path in paths:
        weight = SOURCE_WEIGHT[Path(path).name]
        for r in read(path):
            rows += 1
            if Path(path).name == "sendim_vocab.tsv" and r["kind"] == "phrase":
                continue
            pair = (r["pt"].lower(), r["mwl"].lower())
            old_weight, old_only = pairs.get(pair, (0, True))
            pairs[pair] = (max(weight, old_weight), old_only and Path(path).name in SENDIM)
    counts, seen = defaultdict(Counter), defaultdict(Counter)
    with Pool(initializer=forget) as pool:
        for weight, aligned in pool.imap_unordered(pair_words, sorted(pairs.items()), chunksize=64):
            for p, m in aligned:
                counts[p][m] += weight
                seen[p][m] += 1
    out = select(counts, seen)
    out.sort()
    path = Path(pt2mirandese.__file__).parent / "data" / "lexicon.tsv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["pt", "mwl", "count", "total"])
        w.writerows(out)
    (path.parent / "lexicon.sources").write_text(inputs(paths), encoding="utf-8")
    print(f"files={len(paths)} rows={rows} unique_pairs={len(pairs)} pt_words={len(counts)} lexicon={len(out)}", file=sys.stderr)


if __name__ == "__main__":
    main()
