"""Write pt2mirandese/data/places.txt: place names in Portuguese spelling, one per line.

The names are the Portuguese labels (pt and pt-BR) of Wikidata items (CC0): countries, municipalities of Portugal and
Brazil, capital cities and cities of at least 500,000 inhabitants. The second column is "country" or "city"
(every other class; a name in both is a city). A name that is also a given name in names.txt is
dropped, because a name in both lists stays ambiguous (Teresa, Vitória). The translator reads a place after a verb
of motion only when the whole name is in this list.

    python scripts/build_places.py
"""
import csv
import io
import re
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent.parent
ENDPOINT = "https://query.wikidata.org/sparql"
CLASSES = {
    "countries": "wdt:P31 wd:Q6256",
    "municipalities of Portugal": "wdt:P31 wd:Q13217644",
    "municipalities of Brazil": "wdt:P31 wd:Q3184121",
    "capital cities": "wdt:P31 wd:Q5119",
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
    header = (f"# Place names in Portuguese spelling. Wikidata (CC0), scripts/build_places.py, query run {date.today()}.\n"
              "# Columns: name, class (city or country). Names that are also given names in names.txt are left out.\n")
    (ROOT / "pt2mirandese" / "data" / "places.txt").write_text(header + "".join(f"{n}\t{found[n]}\n" for n in kept), encoding="utf-8")
    print(f"cities={sum(found[n] == 'city' for n in kept)} countries={sum(found[n] == 'country' for n in kept)}", file=sys.stderr)
    print(f"labels={len(found)} well-formed={len(places)} dropped={len(ambiguous)} out={len(kept)}", file=sys.stderr)
    print("dropped:", ", ".join(ambiguous), file=sys.stderr)


if __name__ == "__main__":
    main()
