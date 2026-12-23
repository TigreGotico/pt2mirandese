"""Score L Palrador (tradutor.sendim.net) and the translator on the same rows of the gold sets.

The runs file holds one JSON object per row: set, id, pt, palrador (null when the call failed), gold. The output
text of L Palrador is not stored in the repository: the result file holds the scores and the hash of the runs file.

    python scripts/compare_palrador.py --runs palrador_gold.jsonl --write bench/palrador.json
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from evaluate import ROOT, norm, read, score

from pt2mirandese import translate

SETS = ("wikimedia_test", "tatoeba", "convencao")


def compare(runs_path):
    runs = [json.loads(line) for line in Path(runs_path).read_text(encoding="utf-8").splitlines() if line.strip()]
    by_set = defaultdict(list)
    for r in runs:
        by_set[r["set"]].append(r)
    out = {"sha256": hashlib.sha256(Path(runs_path).read_bytes()).hexdigest(), "sets": {}}
    for name in SETS:
        gold = {r["id"]: r for r in read(ROOT / "gold" / f"{name}.tsv")}
        rows = [r for r in by_set[name] if r["palrador"] is not None]
        refs = [gold[r["id"]] for r in rows]
        for r, g in zip(rows, refs):
            assert norm(r["gold"]) == norm(g["mwl"]), f"{name} {r['id']}: the gold differs from gold/{name}.tsv"
            assert r["pt"] == g["pt"], f"{name} {r['id']}: the Portuguese differs from gold/{name}.tsv"
        print(f"{name}: {len(by_set[name])} rows in, {len(rows)} scored")
        cells = {}
        for system, hyps in (("pt2mirandese", [translate(g["pt"]) for g in refs]),
                             ("palrador", [r["palrador"] for r in rows])):
            exact, chrf = score(refs, hyps)
            cells[system] = {"exact": round(exact, 3), "chrf2": round(chrf, 1)}
        out["sets"][name] = {"rows_in": len(by_set[name]), "rows": len(rows), **cells}
    return out


def table(res):
    """The L Palrador table of docs/evaluation.md."""
    lines = ["| Set | Rows | pt2mirandese: exact | pt2mirandese: chrF2 | L Palrador: exact | L Palrador: chrF2 |",
             "| :--- | ---: | ---: | ---: | ---: | ---: |"]
    lines += [f"| `{name}` | {r['rows']:,} | {r['pt2mirandese']['exact']:.3f} | {r['pt2mirandese']['chrf2']:.1f} "
              f"| {r['palrador']['exact']:.3f} | {r['palrador']['chrf2']:.1f} |" for name, r in res["sets"].items()]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, metavar="FILE")
    ap.add_argument("--write", required=True, metavar="FILE")
    args = ap.parse_args()
    res = compare(args.runs)
    Path(args.write).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(f"{len(SETS)} sets in, {len(res['sets'])} out: {args.write}\n\n{table(res)}")


if __name__ == "__main__":
    main()
