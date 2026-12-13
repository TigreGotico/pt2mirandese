# Evaluation
<!-- agent-hint
covers: the gold sets, the scores and the exact command that prints each one
source: scripts/evaluate.py; bench/results.json; gold/README.md; bench/madlad/
generated: no for the page. scripts/evaluate.py --write bench/results.json writes the result file and prints the two score tables. The figures in img/ come from img/plot_*.py and bench/results.json.
verify: python3 -m pytest -q tests/test_results.py
see: sources.md
-->

This page lists the scores of the translator on the gold sets and the command that prints each one. The scores are in the result file `bench/results.json`, and `scripts/evaluate.py --write bench/results.json` writes it. The full-system scores are not held out: the word lists learn from every file in `gold/`. The [held-out score](#held-out-score) has its own table.

## Example

```bash
uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/convencao.tsv gold/wikimedia_dev.tsv
```

```text
| Set | Rows | Copy exact | Copy chrF2 | pt2mirandese exact | pt2mirandese chrF2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| convencao.tsv | 76 | 0.000 | 36.5 | 0.987 | 96.1 |
| wikimedia_dev.tsv | 493 | 0.000 | 62.0 | 0.373 | 94.2 |
```

"Exact" accepts the reference or an alternative after lowercasing. chrF2 is corpus chrF from sacrebleu. "Copy" scores the Portuguese input unchanged.

## Scores

The table holds the values of `bench/results.json`. The full-system columns are the scores of `scripts/evaluate.py` on the gold files. The rules-alone columns are the scores of the same command with `--no-lexicon`. That option switches off every word list in `pt2mirandese/data/`: the corpus and dictionary lexicon, the Convenção word list, the verbs, the native word list, the `lh` list, the names, the places and the common words (`scripts/evaluate.py`).

![chrF2 by set: the full system scores from 63.8 on tatoeba.tsv to 96.1 on convencao.tsv, above the copy and the rules alone on every set.](img/scores.png)

`img/plot_scores.py` makes this figure from `bench/results.json`.

| Set | Rows | Copy: chrF2 | Rules alone: exact | Rules alone: chrF2 | Full system: exact | Full system: chrF2 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `wikimedia_test.tsv` | 1,489 | 62.4 | 0.083 | 87.2 | 0.363 | 94.7 |
| `wikimedia_dev.tsv` | 493 | 62.0 | 0.097 | 86.7 | 0.373 | 94.2 |
| `tatoeba.tsv` | 35 | 35.1 | 0.229 | 50.1 | 0.486 | 63.8 |
| `convencao.tsv` | 76 | 36.5 | 0.697 | 73.4 | 0.987 | 96.1 |
| `wikipedia_mined.tsv` | 54,360 | 58.0 | 0.035 | 82.5 | 0.246 | 91.1 |

```bash
uv run --with sacrebleu --with-editable . python scripts/evaluate.py --write bench/results.json
uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/wikimedia_test.tsv --errors 20
```

The first command scores every set with each system, writes the result file and prints the three tables of this page. Most of its time goes to the 54,360 rows of `wikipedia_mined.tsv`. The second command scores one set and prints the first 20 rows that differ. Add `--no-lexicon` for the rules alone.

## Held-out score

The word lists of the package learn from every file in `gold/`, the test files included. So the full-system columns show how well the lists fit the data they come from, and they are not a held-out score. Mirandese text is scarce, and the translator is meant to make synthetic training data for a later translation model, so the package uses all the parallel text there is.

For a held-out score, `scripts/learn_lexicon.py` learns the corpus list again without the test sentences. It leaves out each pair, in each gold file, whose Portuguese or Mirandese sentence is in `wikimedia_test.tsv`, and writes `bench/lexicon_without_test.tsv`. `scripts/evaluate.py --lexicon` then scores the test file with that list and with no verb list, because the verb list comes from the corpus list and the gold files.

![chrF2 on wikimedia_test.tsv: 87.2 for the rules alone, 94.2 with word lists learned without the test sentences, 94.7 with word lists learned from every file, 89.0 for MADLAD.](img/held_out.png)

`img/plot_held_out.py` makes this figure from `bench/results.json`.

| Word lists on `wikimedia_test.tsv` | Exact | chrF2 |
| :--- | ---: | ---: |
| None: the rules alone | 0.083 | 87.2 |
| Learned without the test sentences, no verb list | 0.334 | 94.2 |
| Learned from every file | 0.363 | 94.7 |
| MADLAD | 0.144 | 89.0 |

```bash
uv run --with sacrebleu --with-editable . python scripts/learn_lexicon.py --without gold/wikimedia_test.tsv --out bench/lexicon_without_test.tsv
uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/wikimedia_test.tsv --lexicon bench/lexicon_without_test.tsv
```

The second row is the score to quote for unseen encyclopaedic text. Four things still reach it from the test file:

- The rules were tuned on `wikimedia_dev.tsv`, and the test split was read after each round of tuning.
- `scripts/build_names.py` and `scripts/build_common.py` build `names.txt` and `common.txt` from the Portuguese side of every gold file. Both lists stay loaded. `scripts/build_places.py` builds `places.txt` from Wikidata (CC0).
- `scripts/build_wiktionary.py` leaves a word out of `wiktionary.tsv` and `lhenguabase.tsv` when the Portuguese side of the gold files, the test file included, writes it two times or more. The test file can only remove a word from these lists, so this lowers the score.
- A test sentence that another file holds with a different wording on both sides is not left out. 24 pairs of `wikipedia_mined.tsv` and `wikipedia_backtranslated.tsv` are equal to a test sentence when punctuation and spaces are ignored.

The test split and the Wikipedia files that the list learns from hold text of the same kind, so this score does not tell how the translator does on another kind of text. The Tatoeba row of the Scores table shows that.

**Machine drafts are left out.** Content Translation offers MinT drafts for Portuguese to Mirandese since 2023. Of the 440 published translations, 414 date from 2017, before MinT. `scripts/fetch_cx.py` lists the 17 translations published since 2023 (`gold/cx_mint_era.tsv`), which Content Translation records as 34% to 59% machine text, and `scripts/make_gold.py` drops the 481 pairs that come from them. The older text still shows a mechanical habit of some translators: Roman *VI* written *BI* and *TV* written *TB* in 23 rows.

**One Portuguese side is machine translation.** `gold/wikipedia_backtranslated.tsv` pairs 51,045 Mirandese Wikipedia sentences with Portuguese from Claude Haiku 5.5. Its Mirandese side gives the word list real forms, but its Portuguese side is not a reference, so the table does not score it.

**Encyclopaedic text is most of the data.** Tatoeba holds everyday sentences by other writers, and there the translator scores 63.8: it misses everyday words (*teç* for *pele*, *Adius* for *Tchau*) and idioms.

**The corpus does not always follow the Convenção.** Where the two differ, the translator follows the Convenção, and loses exact matches against references that follow the corpus. On `wikimedia_dev.tsv` the printed words, *lh-* and proper names cost 41 of 493 rows together: 227 rows pass with the corpus forms, 186 with the Convenção forms.

- A word the Convenção prints takes that form (`data/convencao.tsv`): *scola*, where the corpus writes *scuola* 593 times.
- The Convenção (p. 15) asks for *lh-* in traditional words (*lhibro*, *lhéngua*, *lhuna*) and *l-* in neologisms, loanwords and proper names. The corpus mixes the two in both kinds of word, so its counts cannot tell them apart. `data/lh.tsv` lists the words that a curated source writes with *lh-*: the examples of the Convenção, the Portuguese Wiktionary and the [Lhenguabase](https://lhenguabase.wikibase.cloud). The translator writes *lh-* for those words and their verb forms, and *l-* for the rest (*lógica*, *laboratório*). `scripts/build_lh.py` builds the list.
- The corpus writes the object pronoun *nos* as *ne ls*. The translator writes *mos*, as the Convenção (p. 25) does, and so loses those rows.
- The Convenção (p. 17) lets proper names keep an official *V* (*Virgílio*). The corpus writes *Birgílio*. The translator keeps *V* and initial *l-* in a capitalised word inside a sentence, unless the word list has a Mirandese form for it (*Lisboua*) or the word is a common word in capitals (*Universidade*, *Revolução*). `data/common.txt` lists the common words: the words with a *v* or an initial *l* that the Portuguese side of the gold files writes in lowercase three times or more. `scripts/build_common.py` builds the list.

`gold/wikipedia_backtranslated.tsv` is not a scored set. An LLM, Claude Haiku 5.5, translated its Portuguese side, and its Mirandese side is Wikipedia text. See `gold/README.md`.

## Other systems

Three other Portuguese to Mirandese systems exist. MADLAD-400 3B (Google, Apache-2.0) is the model that MinT, the Wikimedia translation service, serves for this pair. [tradutor_pertues_mirandes](https://github.com/guillaumeperes/tradutor_pertues_mirandes) is a rule-based translator in JavaScript, with no licence file. L Palrador is a rule-based translator by Sendim em Linha, scored below. Apertium has no Mirandese pair. This page compares pt2mirandese with MADLAD and with L Palrador. `scripts/baselines.py` runs the CTranslate2 build `santhosh/madlad400-3b-ct2` on the CPU in int8, with greedy decoding, and writes `bench/madlad/`.

![chrF2 of MADLAD against the full system: the full system is ahead on every set, by 5.7 to 40.2 points; on convencao.tsv MADLAD scores 55.9 and the full system 96.1.](img/madlad.png)

`img/plot_madlad.py` makes this figure from `bench/results.json`.

| Set | MADLAD: exact | MADLAD: chrF2 |
| :--- | ---: | ---: |
| `wikimedia_test.tsv` | 0.144 | 89.0 |
| `wikimedia_dev.tsv` | 0.114 | 88.4 |
| `tatoeba.tsv` | 0.029 | 48.0 |
| `convencao.tsv` | 0.276 | 55.9 |

```bash
uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/wikimedia_test.tsv gold/wikimedia_dev.tsv gold/tatoeba.tsv gold/convencao.tsv --hyps bench/madlad
```

The MADLAD scores are in `bench/results.json` too. The command above prints them from the saved output in `bench/madlad/`. Compare them with the full-system column above.

MADLAD learned from web text, which most likely includes the Mirandese Wikipedia, so its wikimedia scores are not held out either. On the everyday Tatoeba sentences it often copies the Portuguese (*Adeus*, *Vamos*) or loses the sense: *Olho por olho, dente por dente* becomes *L'ouro ye l dendro*.

## L Palrador

L Palrador is a rule-based Portuguese to Mirandese translator by Sendim em Linha, at tradutor.sendim.net. The site states no licence, so the repository holds the scores only, in `bench/palrador.json`, and the SHA-256 hash of the file of its outputs (`102c5a7dc367250751e4a34146b48e8ddbf0a4f804de2f3f8e328da5dc85cfcb`). The output text is not stored. `scripts/compare_palrador.py` scores both systems on the rows that L Palrador translated, with the metrics and the normalisation of `scripts/evaluate.py`. It needs the file of outputs, one JSON object per row.

L Palrador was called with its default variety, at 1 request per second. Every row of the three sets was translated, so the row counts are those of the gold files.

| Set | Rows | pt2mirandese: exact | pt2mirandese: chrF2 | L Palrador: exact | L Palrador: chrF2 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `wikimedia_test` | 1,489 | 0.363 | 94.7 | 0.097 | 87.1 |
| `tatoeba` | 35 | 0.486 | 63.8 | 0.800 | 77.2 |
| `convencao` | 76 | 0.987 | 96.1 | 0.895 | 89.5 |

```bash
uv run --with sacrebleu --with-editable . python scripts/compare_palrador.py --runs palrador_gold.jsonl --write bench/palrador.json
```

Read the table with these limits in mind:

- The reference of `wikimedia_test.tsv` holds translations that editors made with Content Translation. pt2mirandese learned its word lists from the same corpus. This favours pt2mirandese.
- `tatoeba.tsv` holds sentences that contributors wrote. On this set L Palrador scores higher than pt2mirandese, on chrF2 and on exact matches.
- `convencao.tsv` holds the examples of the Convenção Ortográfica, and `pt2mirandese/data/convencao.tsv` gives pt2mirandese a word list from the same examples. This favours pt2mirandese too.
- `tatoeba.tsv` has only 35 rows, so its scores change by several points with a few sentences.

---
[← Articles and gender](articles-and-gender.md) · [Home](index.md) · [Sources →](sources.md)
