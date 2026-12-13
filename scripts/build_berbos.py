"""Write pt2mirandese/data/berbos.tsv: each Portuguese verb form paired with the Mirandese form of the same cell.

The Mirandese forms are the verb tables of sendim.net (Verbix, Convenção Ortográfica 1999), one JSON line per verb:
{verb, url, tenses: {"Mode / Tense": {person: [form, archive_count]}}}. The Portuguese infinitive of a verb is the
word list entry (or the rules' spelling of a Portuguese infinitive) that gives the Mirandese infinitive. tugamorph
conjugates it, and the two forms of the same mode, tense and person make a pair. tugamorph is needed to run this
script only.

    python scripts/build_berbos.py [--verbs PATH] [--out PATH]
"""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from tugamorph import NoParadigm, conjugate

import pt2mirandese as m

ROOT = Path(__file__).parent.parent
VERBS = Path.home() / "Vault/TigreGotico/Papers/Languages/Iberian/Mirandese/sendim_berbos/verbs.jsonl"
WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
#: Mirandese mode and tense > tugamorph tense label.
TENSE = {"Indicativo / Presente": "pres_ind", "Indicativo / Pretérito imperfeito": "imperf",
         "Indicativo / Pretérito perfeito": "pret_perf", "Indicativo / Pretérito mais-que-perfeito": "pret_mqp",
         "Indicativo / Futuro": "fut_ind", "Condicional": "conditional", "Conjuntivo / Presente": "subj_pres",
         "Conjuntivo / Pretérito imperfeito": "subj_imperf", "Conjuntivo / Futuro": "subj_fut",
         "Infinitivo pessoal": "inf_pessoal"}
#: Person label of the Mirandese tables > (person, number).
PERSON = {"you": (1, "sg"), "tu": (2, "sg"), "el/eilha": (3, "sg"), "nós": (1, "pl"), "bós": (2, "pl"),
          "eilhes/eilhas": (3, "pl")}
NOMINAL = {"Formas nominais / Infinitivo": ("infinitive", None, None),
           "Formas nominais / Gerúndio": ("gerund", None, None),
           "Formas nominais / Particípio": ("participle", None, "msg")}


#: Features of the most common cells first. Of two forms with the same archive count, the table keeps the first.
PRIORITY = ["Indicativo / Presente", "Indicativo / Pretérito perfeito", "Formas nominais", "Indicativo / Pretérito imperfeito",
            "Indicativo / Futuro", "Condicional", "Conjuntivo", "Imperativo", "Indicativo / Pretérito mais-que-perfeito",
            "Infinitivo pessoal"]


def priority(feature):
    return next(i for i, p in enumerate(PRIORITY) if feature.startswith(p))


def cells(verb):
    """Yield (feature, mwl form, archive count, tugamorph cell) for each form of a Mirandese verb table."""
    for label, persons in verb["tenses"].items():
        for person, (form, count) in persons.items():
            if label in NOMINAL:
                yield label, form, count, NOMINAL[label]
            elif label == "Imperativo":
                yield f"{label} / {person}", form, count, ("imperative", *PERSON[person])
            else:
                yield f"{label} / {person}", form, count, (TENSE[label], *PERSON[person])


def pt_infinitives(lexicon, extra_words=()):
    """Map each Mirandese infinitive to the Portuguese infinitives that give it."""
    words = set(lexicon) | set(extra_words)
    out = defaultdict(set)
    for pt in words:
        if len(pt) > 3 and pt[-2:] in m.CONJUGATIONS:
            out[lexicon.get(pt) or m.rules(pt)].add(pt)
    return out


def build(verbs, lexicon, extra_words=()):
    """Return (rows, counts). A row is (pt_form, mwl_form, pt_inf, mwl_inf, feature, archive_count)."""
    infinitives = pt_infinitives(lexicon, extra_words)
    rows, matched, unmatched, no_paradigm = [], 0, [], []
    for verb in verbs:
        verb["verb"] = verb["tenses"]["Formas nominais / Infinitivo"][""][0]
        pts = infinitives.get(verb["verb"], ())
        done = False
        for pt in sorted(pts):
            try:
                pt_cells = conjugate(pt)
            except (NoParadigm, ValueError):
                no_paradigm.append(pt)
                continue
            done = True
            for feature, form, count, cell in cells(verb):
                for pt_form in pt_cells.get(cell, ()):
                    rows.append((pt_form, form, pt, verb["verb"], feature, count))
        matched += done
        if not done:
            unmatched.append(verb["verb"])
    return rows, {"verbs": len(verbs), "matched": matched, "unmatched": unmatched, "no_paradigm": no_paradigm}


def best(rows):
    """Map a Portuguese form to the Mirandese form with the highest archive count, and count the ambiguous forms.
    ``rows`` are in the order of the file, so a tie goes to the form of the most common cell."""
    forms = defaultdict(dict)
    for pt_form, mwl_form, _, _, _, count in rows:
        forms[pt_form][mwl_form] = forms[pt_form].get(mwl_form, 0) + count
    table = {pt: max(c, key=c.get) for pt, c in forms.items()}
    return table, sum(len(c) > 1 for c in forms.values())


def gold_words():
    for path in sorted((ROOT / "gold").glob("*.tsv")):
        if path.name == "cx_mint_era.tsv":
            continue
        for r in csv.DictReader(path.read_text(encoding="utf-8").splitlines(), delimiter="\t"):
            yield from WORD.findall(r["pt"].lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbs", default=VERBS)
    ap.add_argument("--out", default=ROOT / "pt2mirandese" / "data" / "berbos.tsv")
    args = ap.parse_args()
    verbs = [json.loads(line) for line in Path(args.verbs).read_text(encoding="utf-8").splitlines()]
    lexicon = {**m.LEXICON, **m.CONVENCAO}
    rows, counts = build(verbs, lexicon, gold_words())
    rows.sort(key=lambda r: (r[0], priority(r[4]), r[1:]))
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["pt", "mwl", "pt_inf", "mwl_inf", "feature", "archive_count"])
        w.writerows(rows)
    table, ambiguous = best(rows)
    print(f"verbs in={counts['verbs']} matched={counts['matched']} unmatched={len(counts['unmatched'])} "
          f"no_paradigm={len(counts['no_paradigm'])} rows={len(rows)} pt_forms={len(table)} ambiguous={ambiguous}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
