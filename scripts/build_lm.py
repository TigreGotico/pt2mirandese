"""Build data/lm.tsv.gz, the word 3-gram model of Mirandese, from the Mirandese Wikipedia sentences of the
mwl-tts-text dataset (CC BY-SA 4.0).

A training sentence is dropped when a Mirandese side in gold/ (the main text and each alternative, every file)
has the same text, shares a 5-word run with it, or is close to it: the character trigrams of the two have a
Jaccard similarity of 0.8 or more. The model therefore has no gold sentence to learn. The script also writes the
SHA-1 of each kept sentence to bench/lm_train_hashes.txt, so a test can check the guard without the text.

    python scripts/build_lm.py ~/datasets-cache/mwl-tts-text/sentences.tsv [--min-count 1]
"""
import argparse
import csv
import hashlib
import math
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from pt2mirandese import lm  # noqa: E402

JACCARD = 0.8
RUN = 5
MAX_BYTES = 5_000_000


def norm(s):
    return " ".join(unicodedata.normalize("NFC", s).lower().replace("’", "'").replace("´", "'").split())


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def gold_sentences(directory):
    """The normalised Mirandese sentences of every gold file that has a mwl column."""
    out = set()
    for path in sorted(Path(directory).glob("*.tsv")):
        rows = read(path)
        if rows and "mwl" in rows[0]:
            for r in rows:
                out |= {norm(r["mwl"])} | {norm(a) for a in r.get("alt", "").split("|") if a.strip()}
    out.discard("")
    return out


def runs(s):
    w = lm.tokens(s)
    return {tuple(w[i:i + RUN]) for i in range(len(w) - RUN + 1)}


def trigrams(s):
    s = f" {s} "
    return {s[i:i + 3] for i in range(len(s) - 2)}


class Guard:
    """Tells whether a sentence is a gold sentence or close to one."""

    def __init__(self, gold):
        self.gold = gold
        self.runs = set().union(*(runs(g) for g in gold)) if gold else set()
        sets = {g: trigrams(g) for g in gold}
        freq = Counter(t for s in sets.values() for t in s)
        self.freq = freq
        self.sets = sets
        self.index = defaultdict(list)
        for g, s in sets.items():
            for t in self.prefix(s):
                self.index[t].append(g)

    def order(self, s):
        return sorted(s, key=lambda t: (self.freq[t], t))

    def prefix(self, s):
        """The rarest trigrams of s: two sets of Jaccard 0.8 or more share one of them."""
        return self.order(s)[:len(s) - math.ceil(JACCARD * len(s)) + 1]

    def reason(self, s):
        """The rule that drops the normalised sentence s, or None."""
        if s in self.gold:
            return "exact"
        if runs(s) & self.runs:
            return "5-gram"
        t = trigrams(s)
        for g in {g for p in self.prefix(t) for g in self.index.get(p, ())}:
            if len(t & self.sets[g]) / len(t | self.sets[g]) >= JACCARD:
                return "jaccard"
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sentences")
    ap.add_argument("--gold", default=ROOT / "gold")
    ap.add_argument("--out", default=ROOT / "pt2mirandese" / "data" / "lm.tsv.gz")
    ap.add_argument("--hashes", default=ROOT / "bench" / "lm_train_hashes.txt")
    ap.add_argument("--min-count", type=int, default=1, help="drop trigrams with a lower count (1 keeps every one)")
    args = ap.parse_args()
    rows = read(args.sentences)
    guard = Guard(gold_sentences(args.gold))
    dropped, kept, seen = Counter(), [], set()
    for r in rows:
        s = norm(r["text"])
        if r["source"] != "mwl.wikipedia" or s in seen:
            dropped["duplicate or not Wikipedia"] += 1
            continue
        seen.add(s)
        if why := guard.reason(s):
            dropped[why] += 1
        else:
            kept.append(s)
    print(f"gold sentences: {len(guard.gold)}\nrows in: {len(rows)}")
    for why, n in dropped.items():
        print(f"removed by {why}: {n}")
    print(f"rows out: {len(kept)}  (check: {len(rows)} = {len(kept)} + {sum(dropped.values())})")
    counts = lm.count_trigrams(lm.tokens(s) for s in kept)
    pruned = {k: c for k, c in counts.items() if c >= args.min_count}
    out = Path(args.out)
    lm.write(pruned, out)
    print(f"trigram types: {len(counts)}, kept {len(pruned)}; {out.name}: {out.stat().st_size:,} bytes")
    if out.stat().st_size > MAX_BYTES:
        sys.exit(f"{out.name} is over {MAX_BYTES:,} bytes: raise --min-count")
    Path(args.hashes).write_text(
        "".join(h + "\n" for h in sorted(hashlib.sha1(s.encode("utf-8")).hexdigest() for s in kept)))


if __name__ == "__main__":
    main()
