"""Write pt2mirandese/data/places.txt: place names in Portuguese spelling, one per line.

The names are the Portuguese labels (pt and pt-BR) of Wikidata items (CC0): countries, municipalities of Portugal and
Brazil, capital cities and cities of at least 500,000 inhabitants. The second column is "country" or "city"
(every other class; a name in both is a city), or "word" for a one-word name that the Portuguese side of the gold
files also writes in lower case at least twice, and at least a fifth as often as with a capital (esperança,
glória, raposa; not Roma): such a name after foi is often the predicate of ser, not a place. A name that is also a given name in names.txt is
dropped, because a name in both lists stays ambiguous (Teresa, Lima). The translator reads a place after a verb
of motion only when the whole name is in this list.

    python scripts/build_places.py
"""
import csv
import io
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent.parent
LOWER_MIN = 2
ENDPOINT = "https://query.wikidata.org/sparql"
CLASSES = {
    "countries": "wdt:P31 wd:Q6256",
    "municipalities of Portugal": "wdt:P31 wd:Q13217644",
    "municipalities of Brazil": "wdt:P31 wd:Q3184121",
    "capital cities": "wdt:P31 wd:Q5119",
    "capitals of sovereign states": ("^wdt:P36 ?state. ?state wdt:P31 wd:Q3624078. ?state p:P36 ?statement. ?statement ps:P36 ?item. "
                                    "FILTER NOT EXISTS { ?statement pq:P582 [] } FILTER NOT EXISTS { ?state wdt:P576 [] }"),
    "cities of 500,000 or more": "wdt:P31/wdt:P279* wd:Q515; wdt:P1082 ?pop. FILTER(?pop >= 500000)",
}
NAME = re.compile(r"[A-ZÀ-Ý][\wÀ-ÿ'.-]*(?: (?:de|do|da|dos|das|e|d'|[A-ZÀ-Ý][\wÀ-ÿ'.-]*))*")


def query(selector):
    sparql = ("SELECT DISTINCT ?name WHERE { ?item " + selector + ". "
              "?item rdfs:label ?name. FILTER(LANG(?name) IN ('pt', 'pt-br')) }")
    request = urllib.request.Request(ENDPOINT + "?" + urllib.parse.urlencode({"query": sparql}),
                                     headers={"Accept": "text/csv", "User-Agent": "pt2mirandese-build/1.0"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return [r["name"].strip() for r in csv.DictReader(io.StringIO(response.read().decode("utf-8")))]


def lower_case_words():
    """Counts of every lower-case and every capitalised word on the Portuguese side of the gold files."""
    counts, capitals = Counter(), Counter()
    for path in sorted((ROOT / "gold").glob("*.tsv")):
        if path.name != "cx_mint_era.tsv":
            for r in csv.DictReader(path.read_text(encoding="utf-8").splitlines(), delimiter="\t"):
                counts.update(re.findall(r"(?<![\w-])[a-zà-ÿ]+(?![\w-])", r["pt"]))
                capitals.update(re.findall(r"(?<![\w-])[A-ZÀ-Ý][a-zà-ÿ]+(?![\w-])", r["pt"]))
    return counts, capitals


def main():
    names = {n.strip() for n in (ROOT / "pt2mirandese" / "data" / "names.txt").read_text(encoding="utf-8").split("\n")}
    found = {}
    for label, selector in CLASSES.items():
        got = query(selector)
        print(f"{label}: {len(got)}", file=sys.stderr)
        kind = "country" if label == "countries" else "city"
        for n in got:
            if found.get(n) != "city":
                found[n] = kind
    places = {n for n in found if NAME.fullmatch(n)}
    ambiguous = sorted(n for n in places if n in names)
    kept = sorted(places - set(ambiguous))
    lower, capitals = lower_case_words()
    for n in kept:
        if " " not in n and lower[n.lower()] >= LOWER_MIN and 5 * lower[n.lower()] >= capitals[n]:
            found[n] = "word"
    header = (f"# Place names in Portuguese spelling. Wikidata (CC0), scripts/build_places.py, query run {date.today()}.\n"
              "# Columns: name, class (city, country or word). Names that are also given names in names.txt are left out.\n")
    (ROOT / "pt2mirandese" / "data" / "places.txt").write_text(header + "".join(f"{n}\t{found[n]}\n" for n in kept), encoding="utf-8")
    print(f"cities={sum(found[n] == 'city' for n in kept)} countries={sum(found[n] == 'country' for n in kept)} words={sum(found[n] == 'word' for n in kept)}", file=sys.stderr)
    print(f"labels={len(found)} well-formed={len(places)} dropped={len(ambiguous)} out={len(kept)}", file=sys.stderr)
    print("dropped:", ", ".join(ambiguous), file=sys.stderr)


if __name__ == "__main__":
    main()
