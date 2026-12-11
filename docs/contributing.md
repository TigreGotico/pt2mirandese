# Contributing a rule
<!-- agent-hint
covers: how to add or change a rule or a word, run the gold check and rebuild the word lists
source: pt2mirandese/__init__.py:rules; tests/; scripts/evaluate.py; scripts/learn_lexicon.py; scripts/pin_passing.py
generated: no
verify: test -f scripts/evaluate.py && test -f scripts/learn_lexicon.py && test -f scripts/pin_passing.py && test -f tests/test_rules.py
see: sources.md
-->

This page shows how to add a spelling rule, check it against the gold sets and rebuild the files that depend on the code. Every rule cites a page of the *Convenção Ortográfica da Língua Mirandesa* or a corpus count in its comment.

## Example

A rule is a line in `rules()` with a comment that names its source, and a row in `tests/test_rules.py`:

```python
# -ário > -airo: comentairos, secretairo. Corpus: 298 rows.
w = re.sub(r"ário(s?)$", r"airo\1", w)
```

```python
("comentários", "comentairos"),  # -ário > -airo
```

## Steps

1. **Find the source.** A page of the Convenção, or a count in the corpus. Write it in the comment next to the rule. A rule without a source is a guess.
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

6. **Relearn the word list.** `data/lexicon.sources` holds the sha256 of `pt2mirandese/__init__.py`, so any edit of that file makes `tests/test_data.py` fail until the list is relearned. The learner reads every file in `gold/` and runs for several minutes on many cores:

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
| Relearn the corpus list | `python scripts/learn_lexicon.py` |
| Relearn the held-out list, after each relearn of the corpus list | `python scripts/learn_lexicon.py --without gold/wikimedia_test.tsv --out bench/lexicon_without_test.tsv` |
| Rebuild the verb list | `python scripts/build_verbs.py` |
| Check the quoted pages of the Convenção | `python scripts/verify_citations.py convencao1999_text.txt` |

`rules/citations.tsv` lists the rules of the Convenção with their pages and quotes, and `rules/README.md` explains the columns. `scripts/verify_citations.py` needs the text of the Convenção with page markers, which the repository does not hold.

The other word lists have their own builders: `build_convencao.py`, `build_lh.py`, `build_names.py`, `build_places.py`, `build_common.py`, `build_wiktionary.py` and `fetch_lhenguabase.py`. Each docstring says what the script reads and writes.

---
[← Sources](sources.md) · [Home](index.md)
