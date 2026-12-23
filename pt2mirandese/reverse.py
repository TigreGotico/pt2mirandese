"""Rule-based Mirandese to Portuguese, built from the word lists of the forward translator read in reverse.

Each Mirandese form maps to one Portuguese word. Where several Portuguese words give one form, the sourced tables
win over the counted one, in this order: data/native.tsv, data/closed.tsv, data/convencao.tsv, then data/lexicon.tsv
with the Lhenguabase and Wiktionary rows. Inside a table the first row wins, and inside the lexicon the highest
count wins, ties by alphabetical order. The conjugated forms of data/verbs.tsv and of the native verbs rank last.
A word that no table holds stays as it is, because Mirandese and Portuguese share most of their spelling.

    echo "L lhibro de l miu pai stá na mesa." | python -m pt2mirandese.reverse
"""
import sys
import unicodedata

from pt2mirandese import (ARTICLE_AFTER, CLOSED, CONJUGATIONS, TOKEN, WORD, _case, _native, _rows, _starts_sentence,
                          rules, translate, word)


def _forms(rows):
    """Every conjugated form of a verb row as (Portuguese, Mirandese), as the forward `_conjugate` spells it."""
    for pt, mwl in rows:
        for endings, spell in CONJUGATIONS[pt[-2:]]:
            for end in endings.pattern.split("|"):
                yield spell(pt[:-2]) + end, rules(spell(mwl[:-2]) + end)


# The table of each source rank in _build. A higher rank is a stronger source.
TABLES = ("verbs", "lexicon", "wiktionary", "lhenguabase", "convencao", "closed", "article_after", "native",
          "native")


def _build() -> dict:
    """The map from a Mirandese form to (Portuguese reading, table) that the forward translator gives back."""
    readings = {}

    def add(rank, pairs):
        """Record each reading as (rank, count, Portuguese), in table order. A higher rank is a stronger source."""
        for row, (mwl, pt, count) in enumerate(pairs):
            readings.setdefault(mwl.lower(), []).append((rank, count, -row, pt))

    add(0, ((mwl, pt, 0) for pt, mwl in _forms((r["pt"], r["mwl"]) for r in _rows("verbs.tsv"))))
    add(1, ((r["mwl"], r["pt"], int(r["count"])) for r in _rows("lexicon.tsv")))
    for rank, name in ((2, "wiktionary.tsv"), (3, "lhenguabase.tsv"), (4, "convencao.tsv")):
        add(rank, ((r["mwl"], r["pt"], 0) for r in _rows(name)))
    add(5, ((form, pt, 0) for pt, form in CLOSED.items()))
    contractions = {f"{prep} {article}": form for prep, articles in ARTICLE_AFTER.items()
                    for article, form in articles.items()}
    add(6, ((form, pt, 0) for pt, form in contractions.items()))
    add(7, ((mwl, pt, 0) for pt, mwl in _forms((r["pt"], r["mwl"]) for r in _native if r["kind"] == "verb")))
    add(8, ((r["mwl"], r["pt"], 0) for r in _native if r["kind"] == "word"))
    # A Portuguese contraction spelling (num, dum) ends in the article of its two words (em um, de um) and gives the
    # same form. A word with another ending (não) is a reading of its own.
    spelled = {pt for pt, form in CLOSED.items() for words, f in contractions.items()
               if form == f and pt != words.split()[1] and pt.endswith(words.split()[1])} | set(contractions)

    def pick(mwl, found):
        # Keep the readings that the forward translator turns back into the form, or all when none does. A reading
        # of the counted tables that differs from the form in the gender letter only (a for o) is a gender slip of the alignment
        # (passada > passado), so the form itself wins when the forward translator leaves it alone. A sourced table
        # (Convenção, closed, contractions, native) reads it otherwise: la is a, nun is não. Then a word before a
        # contraction, the stronger source, the higher count, the earlier row.
        back = [r for r in found if (translate(r[3]) if " " in r[3] else word(r[3])) == mwl] or found
        sourced = [r for r in back if r[0] >= 4]
        slip = [r for r in back if r[0] < 4 and len(r[3]) == len(mwl) and r[3][:-1] == mwl[:-1]
                and {r[3][-1], mwl[-1]} == {"a", "o"}]
        if slip and not sourced and word(mwl) == mwl:
            return mwl, None
        best = max(sourced or back, key=lambda r: (r[3] not in spelled, r[0], r[1], " " in r[3], r[2]))
        return best[3], TABLES[best[0]]

    table = {mwl: pick(mwl, found) for mwl, found in readings.items()}
    return {mwl: read for mwl, read in table.items() if mwl != read[0]}


READINGS = _build()
MWL_TO_PT = {m: pt for m, (pt, _) in READINGS.items()}
# Two-word and three-word forms: "de l" > do, "dun" > de um. The longest form wins.
PHRASES = {tuple(m.split()): pt for m, pt in MWL_TO_PT.items() if " " in m}
WORDS = {m: read for m, read in READINGS.items() if " " not in m}
MAX_PHRASE = max(map(len, PHRASES))
# A preposition and the article that follows it contract in Portuguese.
CONTRACTION = {("de", "o"): "do", ("de", "a"): "da", ("a", "a"): "à", ("em", "o"): "no", ("em", "a"): "na",
               ("por", "o"): "pelo", ("por", "a"): "pela"}
# The only spelling rules with an unambiguous inverse: -çon and -çones are -ção and -ções (Convenção p. 19: coraçon).
SUFFIX = (("çones", "ções"), ("çon", "ção"))
ELIDED = {"l": None, "d": "de", "qu": "que"}


def _article(noun: str) -> str:
    return "a" if noun[-1:] in "aã" else "o"


def word_to_portuguese(w: str) -> tuple:
    """The Portuguese of one Mirandese word with no context, and the table that gave it.

    The table is a name of TABLES, "suffix" for the ending rule, or None when no table has the word and it stays as
    it is. The case of the word is kept. Unlike to_portuguese, no two-word form (de l > do) and no elision (l'auga)
    applies, so one word gives one word or one fixed reading.
    """
    w = unicodedata.normalize("NFC", w)
    low = w.lower()
    plain = low.replace("ũ", "u")  # Convenção p. 19: ũa is a spelling of ua
    pt, table = WORDS.get(low) or WORDS.get(plain) or next(
        ((low[:-len(mwl)] + pt, "suffix") for mwl, pt in SUFFIX if low.endswith(mwl)), (low, None))
    return _case(w, pt), table



def to_portuguese(text: str) -> str:
    """Translate one sentence or line of Mirandese into Portuguese."""
    text = unicodedata.normalize("NFC", text)
    if "\n" in text:
        return "\n".join(to_portuguese(line) for line in text.split("\n"))
    tokens = TOKEN.findall(text)
    out = list(tokens)
    words = [i for i, t in enumerate(tokens) if WORD.fullmatch(t)]
    skip = set()
    for n, i in enumerate(words):
        if i in skip:
            continue
        low = tokens[i].lower()
        # A capital inside a sentence marks a name, which stays.
        if tokens[i][:1].isupper() and not tokens[i].isupper() and not _starts_sentence(tokens, i):
            continue
        apostrophe = tokens[i + 1:i + 2] in (["'"], ["’"]) and n + 1 < len(words) and words[n + 1] == i + 2
        if apostrophe and low in ELIDED:
            noun = word_to_portuguese(tokens[i + 2].lower())[0]
            pt = ELIDED[low] or _article(noun)
            out[i] = _case(tokens[i], pt)
            out[i + 1] = " "
            before = next((j for j in range(i - 1, -1, -1) if not tokens[j].isspace()), None)
            if low == "l" and before is not None and (out[before].lower(), pt) in CONTRACTION:
                out[before] = _case(out[before], CONTRACTION[(out[before].lower(), pt)])
                out[i] = ""
                out[i + 1] = ""
            continue
        for size in range(MAX_PHRASE, 1, -1):
            span = words[n:n + size]
            if len(span) == size and tokens[span[-1] + 1:span[-1] + 2] not in (["'"], ["’"]) and all(b - a == 2 and tokens[a + 1] == " " for a, b in zip(span, span[1:])):
                pt = PHRASES.get(tuple(tokens[j].lower() for j in span))
                if pt:
                    out[i] = _case(tokens[i], pt)
                    for j in range(i + 1, span[-1] + 1):
                        out[j] = ""
                    skip.update(span)
                    break
        else:
            out[i] = _case(tokens[i], word_to_portuguese(low)[0])
    return "".join(out)


def main():
    for line in sys.stdin:
        print(to_portuguese(line.rstrip("\n")))


if __name__ == "__main__":
    main()
