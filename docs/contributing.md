# Contributing a rule
<!-- agent-hint
covers: how to add or change a rule or a word, run the gold check and rebuild the word lists
source: pt2mirandese/__init__.py:rules; tests/; scripts/evaluate.py; scripts/learn_lexicon.py; scripts/pin_passing.py
generated: no
verify: python3 -c 'import re; from pt2mirandese import rules; t=open("docs/contributing.md",encoding="utf-8").read(); s=open("pt2mirandese/__init__.py",encoding="utf-8").read(); r=re.search(r"^\(r\".*\),$",t,re.M)[0]; a,b=re.search(r"^\(\"(\w+)\", \"(\w+)\"\)",t,re.M).groups(); assert r in s and rules(a)==b,(r,rules(a))' && ! grep -oE '(gold|scripts|tests|pt2mirandese)/[a-zA-Z_0-9]+\.[a-z]+' docs/contributing.md | sort -u | while read -r f; do test -e "$f" || echo "$f"; done | grep .
see: sources.md
-->

This page shows how to add a spelling rule, check it against the gold sets and rebuild the files that depend on the code. Every rule cites its source in its comment: a page of the *Convenção Ortográfica da Língua Mirandesa*, a corpus count or another work.

## Example

A spelling rule is a (pattern, replacement) pair with a comment that names its source, and a row in `tests/test_rules.py`. `rules()` applies the lists `ENDINGS`, `SPELLING`, `PRETONIC`, `SPELLING_LATE` and `ENDING_SPELLING`:

```python
# -ário > -airo: comentairos, secretairo. Corpus: 298 rows.
(r"ário(s?)$", r"airo\1"),
```

```python
("comentários", "comentairos"),  # -ário > -airo
```

## Steps

1. **Find the source.** A page of the Convenção, a count in the corpus, or another work on Mirandese. Write it in the comment next to the rule. A rule without a source is a guess.
2. **Write a failing test.** A rule of spelling goes in `tests/test_rules.py`, which switches the word lists off. A rule that needs the words around a word goes in `tests/test_sentences.py`. Run it and see it fail:

   ```bash
   .venv/bin/python -m pytest -q tests/test_rules.py
   ```

3. **Change the code** in `pt2mirandese/__init__.py`.
4. **Run the gold check.** It prints the exact-match rate and the chrF2 of the translator on each gold file. Run it before and after the change and compare the rows:

   ```bash
   uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/wikimedia_dev.tsv gold/convencao.tsv gold/tatoeba.tsv --errors 20
   ```

   Add `--no-lexicon` to score the rules alone. `--errors N` prints the first N rows that differ.
5. **Pin the rows that pass.** `tests/test_gold.py` fails when a row in `gold/passing.txt` stops passing. After a change that fixes more rows, rewrite the list:

   ```bash
   .venv/bin/python scripts/pin_passing.py gold/convencao.tsv gold/wikimedia_dev.tsv gold/tatoeba.tsv
   ```

6. **Rebuild the word list.** `data/lexicon.sources` holds the sha256 of `pt2mirandese/__init__.py`, so any edit of that file makes `tests/test_data.py` fail until the list is rebuilt. The script reads every file in `gold/` and runs for several minutes on many cores:

   ```bash
   .venv/bin/python scripts/learn_lexicon.py
   .venv/bin/python scripts/build_verbs.py
   ```

   A change that does not touch the rules leaves `lexicon.tsv` and `verbs.tsv` as they were, and only the hash line changes.
7. **Run the tests.** The suite takes about a minute:

   ```bash
   .venv/bin/python -m pytest -q
   ```

## Reference

| Task | Command |
| :--- | :--- |
| Score the translator | `python scripts/evaluate.py gold/<file>.tsv [--no-lexicon] [--errors N]` |
| Score another system's output | `python scripts/evaluate.py gold/<file>.tsv --hyps bench/madlad` |
| Write the result file behind the evaluation page | `python scripts/evaluate.py --write bench/results.json` |
| Pin passing rows | `python scripts/pin_passing.py <gold files>` |
| Rebuild the corpus list | `python scripts/learn_lexicon.py` |
| Rebuild the verb list | `python scripts/build_verbs.py` |
| Check the quoted pages of the Convenção | `python scripts/verify_citations.py convencao1999_text.txt` |

`rules/citations.tsv` lists the rules of the Convenção with their pages and quotes, and `rules/README.md` explains the columns. `scripts/verify_citations.py` needs the text of the Convenção with page markers, which the repository does not hold.

The other word lists have their own builders: `build_convencao.py`, `build_lh.py`, `build_names.py`, `build_places.py`, `build_common.py`, `build_wiktionary.py` and `fetch_lhenguabase.py`. Each docstring says what the script reads and writes.

---
[← Sources](sources.md) · [Home](index.md)
