"""Check the citations against the text of the Convenção.

Two checks run. Each form the code quotes after "Convenção p. N:" must be printed on that page. Each row of
rules/citations.tsv must give a page and a quote, and the quote of a "Convenção 1999" row must be printed on one
of its pages. The text of the other sources is not available, so their rows get only the first part of the check.

The input is the text of the Convenção with "=== PDF page N ===" markers. The Convenção states no licence, so
its text is not part of this repository. The check reads the 1999 spelling: iê and uô match ie and uo.

    python scripts/verify_citations.py convencao1999_text.txt [citations.tsv]
"""
import csv
import re
import sys
import unicodedata
from pathlib import Path

import pt2mirandese

TSV = Path(__file__).parent.parent / "rules" / "citations.tsv"

CITATION = re.compile(r"Convenção p\. ([\d\-]+(?:(?:, | and )\d+)*)(?: note \d+)?: ([^;\n]+)")


def fold(s):
    s = " ".join(s.lower().split())
    s = s.replace("iê", "ie").replace("uô", "uo").replace("yê", "ye")
    return unicodedata.normalize("NFC", s)


def pages(spec):
    out = set()
    for part in re.split(r", | and ", spec):
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    return out


def check_rows(page_text, tsv=TSV):
    rows = list(csv.DictReader(tsv.read_text(encoding="utf-8").splitlines(), delimiter="\t"))
    failed = []
    for row in rows:
        if not row["pdf_page"].strip() or not row["quote"].strip():
            failed.append(f"{row['id']}: no page or no quote")
        elif row["source"] == "Convenção 1999":
            row_pages = {int(p) for p in row["pdf_page"].split(";")}
            if not any(fold(row["quote"]) in page_text.get(p, "") for p in row_pages):
                failed.append(f"{row['id']}: quote not on p. {row['pdf_page']}")
    quoted = sum(row["source"] == "Convenção 1999" for row in rows)
    print(f"{len(rows)} rows in, {quoted} quote-checked, {len(rows) - quoted} presence-only, {len(failed)} failed")
    for f in failed:
        print("  ", f)
    return failed


def main():
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    tsv = Path(sys.argv[2]) if len(sys.argv) > 2 else TSV
    page_text = {int(n): fold(t) for n, t in re.findall(r"=== PDF page (\d+) ===\n(.*?)(?==== PDF page|\Z)", text, re.DOTALL)}
    source = Path(pt2mirandese.__file__).read_text(encoding="utf-8")
    checked, missing = 0, []
    for spec, forms in CITATION.findall(source):
        for form in re.split(r", | / ", forms.split(".")[0]):
            form = form.strip().strip("()")
            if not form or " " in form and not form.startswith(("nun ", "dá-")):
                continue
            checked += 1
            if not any(fold(form) in page_text.get(p, "") for p in pages(spec)):
                missing.append(f"p. {spec}: {form}")
    print(f"forms checked={checked} missing={len(missing)}")
    for m in missing:
        print("  ", m)
    failed = check_rows(page_text, tsv)
    sys.exit(1 if missing or failed else 0)


if __name__ == "__main__":
    main()
