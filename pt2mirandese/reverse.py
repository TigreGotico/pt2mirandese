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
                          rules)


def _forms(rows):
    """Every conjugated form of a verb row as (Portuguese, Mirandese), as the forward `_conjugate` spells it."""
    for pt, mwl in rows:
        for endings, spell in CONJUGATIONS[pt[-2:]]:
            for end in endings.pattern.split("|"):
                yield spell(pt[:-2]) + end, rules(spell(mwl[:-2]) + end)


def _build() -> dict:
    """The map from a Mirandese form to a Portuguese form, filled from the weakest source to the strongest."""
    table = {}

    def fill(pairs):
        """Write each Mirandese form once, so the first row of a table wins, over the forms of the weaker tables."""
        seen = {}
        for mwl, pt in pairs:
            seen.setdefault(mwl.lower(), pt)
        table.update(seen)

    fill((mwl, pt) for pt, mwl in _forms((r["pt"], r["mwl"]) for r in _rows("verbs.tsv")))
    by_count = sorted(_rows("lexicon.tsv"), key=lambda r: (-int(r["count"]), r["pt"]))
    fill((r["mwl"], r["pt"]) for r in by_count)
    for name in ("wiktionary.tsv", "lhenguabase.tsv"):
        fill((r["mwl"], r["pt"]) for r in _rows(name))
    fill((r["mwl"], r["pt"]) for r in _rows("convencao.tsv"))
    fill((form, pt) for pt, form in CLOSED.items())
    fill((form, f"{prep} {article}") for prep, articles in ARTICLE_AFTER.items() for article, form in articles.items())
    fill((mwl, pt) for pt, mwl in _forms((r["pt"], r["mwl"]) for r in _native if r["kind"] == "verb"))
    fill((r["mwl"], r["pt"]) for r in _native if r["kind"] == "word")
    return {mwl: pt for mwl, pt in table.items() if mwl != pt}


MWL_TO_PT = _build()
# Two-word and three-word forms: "de l" > do, "dun" > de um. The longest form wins.
PHRASES = {tuple(m.split()): pt for m, pt in MWL_TO_PT.items() if " " in m}
WORDS = {m: pt for m, pt in MWL_TO_PT.items() if " " not in m}
MAX_PHRASE = max(map(len, PHRASES))
# A preposition and the article that follows it contract in Portuguese.
CONTRACTION = {("de", "o"): "do", ("de", "a"): "da", ("a", "a"): "à", ("em", "o"): "no", ("em", "a"): "na",
               ("por", "o"): "pelo", ("por", "a"): "pela"}
# The only spelling rules with an unambiguous inverse: -çon and -çones are -ção and -ções (Convenção p. 19: coraçon).
SUFFIX = (("çones", "ções"), ("çon", "ção"))
ELIDED = {"l": None, "d": "de", "qu": "que"}


def _article(noun: str) -> str:
    return "a" if noun[-1:] in "aã" else "o"


def _word(low: str) -> str:
    """The Portuguese of one lowercase Mirandese word, or the word itself when no table has it."""
    if low in WORDS:
        return WORDS[low]
    for mwl, pt in SUFFIX:
        if low.endswith(mwl):
            return low[:-len(mwl)] + pt
    return low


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
            noun = _word(tokens[i + 2].lower())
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
            out[i] = _case(tokens[i], _word(low))
    return "".join(out)


def main():
    for line in sys.stdin:
        print(to_portuguese(line.rstrip("\n")))


if __name__ == "__main__":
    main()
