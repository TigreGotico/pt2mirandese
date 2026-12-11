"""A word 3-gram model with interpolated Kneser-Ney smoothing, for text in Mirandese.

The model keeps one table: the trigram counts, with two start marks ("<s>") and an end mark ("</s>") around each
sentence. The lower orders come from the table. A bigram counts for the number of distinct words that precede it,
and a word counts for the number of distinct words that precede it, as Kneser-Ney smoothing asks.
"""
import gzip
import math
import os
import re
import unicodedata
from collections import Counter, defaultdict
from importlib import resources

START, END = "<s>", "</s>"
TOKEN = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*'?")


def tokens(text: str) -> list:
    """The lowercase words of a text. An elided word keeps its apostrophe: l'alma is l' and alma."""
    text = unicodedata.normalize("NFC", text).lower().replace("’", "'").replace("´", "'")
    return TOKEN.findall(text)


def padded(words: list) -> list:
    return [START, START, *words, END]


def _discount(counts) -> float:
    """The absolute discount n1 / (n1 + 2 n2) from the counts of the counts."""
    freq = Counter(counts)
    return freq[1] / (freq[1] + 2 * freq[2]) if freq[1] + 2 * freq[2] else 0.5


class KneserNey:
    def __init__(self, trigrams: dict, discounts=None):
        """``trigrams`` maps (u, v, w) to its count. ``discounts`` is (D3, D2, D1); None estimates them."""
        self.c3 = trigrams
        self.ctx3, self.types3 = Counter(), Counter()
        before = defaultdict(set)
        for (u, v, w), c in trigrams.items():
            self.ctx3[u, v] += c
            self.types3[u, v] += 1
            before[v, w].add(u)
        self.n2 = {k: len(s) for k, s in before.items()}
        self.ctx2, self.types2 = Counter(), Counter()
        preceding = defaultdict(set)
        for (v, w), n in self.n2.items():
            self.ctx2[v] += n
            self.types2[v] += 1
            preceding[w].add(v)
        self.n1 = {w: len(s) for w, s in preceding.items()}
        self.total1 = len(self.n2)
        self.vocab = len(self.n1)
        self.d3, self.d2, self.d1 = discounts or (_discount(trigrams.values()), _discount(self.n2.values()),
                                                  _discount(self.n1.values()))

    def p1(self, w):
        n = self.n1.get(w, 0)
        back = self.d1 * self.vocab / self.total1 / (self.vocab + 1)
        return max(n - self.d1, 0) / self.total1 + back

    def p2(self, v, w):
        if not self.ctx2[v]:
            return self.p1(w)
        c = self.ctx2[v]
        return max(self.n2.get((v, w), 0) - self.d2, 0) / c + self.d2 * self.types2[v] / c * self.p1(w)

    def p3(self, u, v, w):
        c = self.ctx3[u, v]
        if not c:
            return self.p2(v, w)
        return max(self.c3.get((u, v, w), 0) - self.d3, 0) / c + self.d3 * self.types3[u, v] / c * self.p2(v, w)

    def logprob(self, words: list) -> float:
        """The log probability of one sentence, given as a list of words."""
        seq = padded(words)
        return sum(math.log(self.p3(*seq[i - 2:i + 1])) for i in range(2, len(seq)))

    def score(self, text: str) -> float:
        return self.logprob(tokens(text))


def count_trigrams(sentences) -> Counter:
    counts = Counter()
    for words in sentences:
        seq = padded(words)
        counts.update(tuple(seq[i - 2:i + 1]) for i in range(2, len(seq)))
    return counts


def write(trigrams: dict, path) -> None:
    with gzip.open(path, "wt", encoding="utf-8", newline="\n", compresslevel=9) as f:
        for (u, v, w), c in sorted(trigrams.items()):
            f.write(f"{u}\t{v}\t{w}\t{c}\n")


def read(path) -> dict:
    out = {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            u, v, w, c = line.rstrip("\n").split("\t")
            out[u, v, w] = int(c)
    return out


_MODEL = None


def model() -> KneserNey:
    """The model of data/lm.tsv.gz, or of the file in PT2MWL_LM_PATH, loaded on first use."""
    global _MODEL
    if _MODEL is None:
        if custom := os.environ.get("PT2MWL_LM_PATH"):
            _MODEL = KneserNey(read(custom))
        else:
            with resources.as_file(resources.files(__package__) / "data" / "lm.tsv.gz") as path:
                _MODEL = KneserNey(read(path))
    return _MODEL
