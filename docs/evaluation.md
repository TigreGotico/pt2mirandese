# Evaluation
<!-- agent-hint
covers: the gold sets, the scores and the exact command that prints each one
source: scripts/evaluate.py; bench/results.json; gold/README.md; bench/madlad/; bench/opus-mt-pt-mwl/; bench/opus-mt-mwl-pt/; bench/opus-mt-overlap.json
generated: no for the page. scripts/evaluate.py --write bench/results.json writes the result file and prints the two score tables. The figures in img/ come from img/plot_*.py and bench/results.json.
verify: python3 -c 'import json; t=open("docs/evaluation.md", encoding="utf-8").read(); d=json.load(open("bench/palrador.json"))["sets"]; w=["| `%s` | %s | %.3f | %.1f | %.3f | %.1f |" % (k, format(s["rows"], ","), *(s[m][x] for m in ("pt2mirandese", "palrador") for x in ("exact", "chrf2"))) for k, s in d.items()]; bad=[x for x in w if x not in t]; assert not bad, bad' && python3 -m pytest -q tests/test_results.py -m "not slow"
see: sources.md
-->

This page lists the scores of the translator on the gold sets and the command that prints each one. The scores are in the result file `bench/results.json`, and `scripts/evaluate.py --write bench/results.json` writes it. The word lists are facts that the package builds from every file in `gold/`, so the full-system columns score the translator with all its word lists. The rules-alone columns score the rules without them.

## Example

```bash
uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/convencao.tsv gold/wikimedia_dev.tsv
```

```text
| Set | Rows | Copy exact | Copy chrF2 | pt2mirandese exact | pt2mirandese chrF2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| convencao.tsv | 76 | 0.000 | 36.5 | 0.987 | 96.1 |
| wikimedia_dev.tsv | 493 | 0.000 | 62.0 | 0.377 | 94.2 |
```

"Exact" accepts the reference or an alternative after lowercasing. chrF2 is corpus chrF from sacrebleu. "Copy" scores the Portuguese input unchanged.

## Scores

The table holds the values of `bench/results.json`. The full-system columns are the scores of `scripts/evaluate.py` on the gold files. The rules-alone columns are the scores of the same command with `--no-lexicon`. That option switches off every word list in `pt2mirandese/data/`: the corpus and dictionary lexicon, the Convenção word list, the verbs, the native word list, the `lh` list, the names, the places and the common words (`scripts/evaluate.py`).

![chrF2 by set: the full system scores from 63.1 on sendim_vocab.tsv to 96.1 on convencao.tsv, above the copy and the rules alone on every set.](img/scores.png)

`img/plot_scores.py` makes this figure from `bench/results.json`.

| Set | Rows | Copy: chrF2 | Rules alone: exact | Rules alone: chrF2 | Full system: exact | Full system: chrF2 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `wikimedia_test.tsv` | 1,489 | 62.4 | 0.083 | 87.2 | 0.369 | 94.7 |
| `wikimedia_dev.tsv` | 493 | 62.0 | 0.097 | 86.7 | 0.377 | 94.2 |
| `tatoeba.tsv` | 35 | 35.1 | 0.229 | 50.1 | 0.486 | 64.3 |
| `convencao.tsv` | 76 | 36.5 | 0.697 | 73.4 | 0.987 | 96.1 |
| `wikipedia_mined.tsv` | 54,360 | 58.0 | 0.035 | 82.5 | 0.252 | 91.2 |
| `sendim_sentences.tsv` | 86 | 42.5 | 0.058 | 61.4 | 0.093 | 73.9 |
| `sendim_vocab.tsv` | 254 | 36.0 | 0.240 | 49.0 | 0.520 | 63.1 |

```bash
uv run --with sacrebleu --with-editable . python scripts/evaluate.py --write bench/results.json
uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/wikimedia_test.tsv --errors 20
```

The first command scores every set with each system, writes the result file and prints the two score tables of this page. Most of its time goes to the 54,360 rows of `wikipedia_mined.tsv`. The second command scores one set and prints the first 20 rows that differ. Add `--no-lexicon` for the rules alone.

## Mirandese to Portuguese

`to_portuguese` reads the word lists of the translator in reverse. `scripts/evaluate.py --reverse` scores it on a gold file against the `pt` column, with the Mirandese text itself as the copy baseline. The exact column counts a row when the output equals the Portuguese after lowercasing. The word lists are built from the files in `gold/`, as for the scores above, so these scores measure the word lists on the text they come from.

![chrF2 of the copy against to_portuguese: to_portuguese is ahead of the copy on every set, by 17.9 to 56.3 points; on convencao.tsv the copy scores 38.8 and to_portuguese 95.1.](img/reverse.png)

`img/plot_reverse.py` makes this figure from `bench/results.json`.

| Set | Rows | Copy: exact | Copy: chrF2 | `to_portuguese`: exact | `to_portuguese`: chrF2 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `wikimedia_test.tsv` | 1,489 | 0.000 | 63.0 | 0.070 | 85.3 |
| `wikimedia_dev.tsv` | 493 | 0.000 | 62.8 | 0.055 | 84.2 |
| `tatoeba.tsv` | 35 | 0.029 | 36.9 | 0.371 | 60.6 |
| `convencao.tsv` | 76 | 0.000 | 38.8 | 0.934 | 95.1 |
| `wikipedia_mined.tsv` | 54,360 | 0.000 | 58.6 | 0.033 | 80.8 |
| `sendim_sentences.tsv` | 86 | 0.000 | 43.9 | 0.070 | 70.1 |
| `sendim_vocab.tsv` | 254 | 0.012 | 36.6 | 0.366 | 54.5 |

```bash
uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/convencao.tsv gold/tatoeba.tsv --reverse
```

The `--write` command stores the reverse scores under `reverse` and `reverse_copy` for each set. The `pt` side of `convencao.tsv` is a gloss for some rows, and the `pt` side of `wikimedia_*.tsv` is the source text of a Wikipedia translation, so a correct Portuguese sentence can differ from it in wording.

## Notes on the data

The package uses all the parallel text there is, because Mirandese text is scarce. The test files are part of it. `sendim_sentences.tsv` and `sendim_vocab.tsv` are native-written text in the Sendim variety of Mirandese, by Amadeu Ferreira (`gold/README.md`). The scores describe the data the word lists come from, and they do not describe other kinds of text. The Tatoeba row of the Scores table shows how the translator does on everyday sentences.

**Machine drafts are left out.** Content Translation offers MinT drafts for Portuguese to Mirandese since 2023. Of the 440 published translations, 414 date from 2017, before MinT. `scripts/fetch_cx.py` lists the 17 translations published since 2023 (`gold/cx_mint_era.tsv`), which Content Translation records as 34% to 59% machine text, and `scripts/make_gold.py` drops the 481 pairs that come from them. The older text still shows a mechanical habit of some translators: Roman *VI* written *BI* and *TV* written *TB* in 23 rows.

**One Portuguese side is machine translation.** `gold/wikipedia_backtranslated.tsv` pairs 51,045 Mirandese Wikipedia sentences with Portuguese from Claude Haiku 5.5. Its Mirandese side gives the word list real forms, but its Portuguese side is not a reference, so the table does not score it.

**Encyclopaedic text is most of the data.** Tatoeba holds everyday sentences by other writers, and there the translator scores 64.3: it misses everyday words (*teç* for *pele*, *Adius* for *Tchau*) and idioms.

**The corpus does not always follow the Convenção.** Where the two differ, the translator follows the Convenção, and loses exact matches against references that follow the corpus. On `wikimedia_dev.tsv` the printed words, *lh-* and proper names cost 41 of 493 rows together: 227 rows pass with the corpus forms, 186 with the Convenção forms.

- A word the Convenção prints takes that form (`data/convencao.tsv`): *scola*, where the corpus writes *scuola* 593 times.
- The Convenção (p. 15) asks for *lh-* in traditional words (*lhibro*, *lhéngua*, *lhuna*) and *l-* in neologisms, loanwords and proper names. The corpus mixes the two in both kinds of word, so its counts cannot tell them apart. `data/lh.tsv` lists the words that a curated source writes with *lh-*: the examples of the Convenção, the Portuguese Wiktionary and the [Lhenguabase](https://lhenguabase.wikibase.cloud). The translator writes *lh-* for those words and their verb forms, and *l-* for the rest (*lógica*, *laboratório*). `scripts/build_lh.py` builds the list.
- The corpus writes the object pronoun *nos* as *ne ls*. The translator writes *mos*, as the Convenção (p. 25) does, and so loses those rows.
- The Convenção (p. 17) lets proper names keep an official *V* (*Virgílio*). The corpus writes *Birgílio*. The translator keeps *V* and initial *l-* in a capitalised word inside a sentence, unless the word list has a Mirandese form for it (*Lisboua*) or the word is a common word in capitals (*Universidade*, *Revolução*). `data/common.txt` lists the common words: the words with a *v* or an initial *l* that the Portuguese side of the gold files writes in lowercase three times or more. `scripts/build_common.py` builds the list.

`gold/wikipedia_backtranslated.tsv` is not a scored set. An LLM, Claude Haiku 5.5, translated its Portuguese side, and its Mirandese side is Wikipedia text. See `gold/README.md`.

## Other systems

Three other Portuguese to Mirandese systems exist. MADLAD-400 3B (Google, Apache-2.0) is the model that MinT, the Wikimedia translation service, serves for this pair. [tradutor_pertues_mirandes](https://github.com/guillaumeperes/tradutor_pertues_mirandes) is a rule-based translator in JavaScript, with no licence file. L Palrador is a rule-based translator by Sendim em Linha, scored below. Apertium has no Mirandese pair. This page compares pt2mirandese with MADLAD, with L Palrador and with the two opus-mt models of TigreGotico. `scripts/baselines.py` runs the CTranslate2 build `santhosh/madlad400-3b-ct2` on the CPU in int8, with greedy decoding, and writes `bench/madlad/`.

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

MADLAD was trained on web text, which most likely includes the Mirandese Wikipedia, so its wikimedia scores can be high for that reason. On the everyday Tatoeba sentences it often copies the Portuguese (*Adeus*, *Vamos*) or loses the sense: *Olho por olho, dente por dente* becomes *L'ouro ye l dendro*.

## opus-mt models

TigreGotico publishes two neural models for this pair, both Apache-2.0 and both fine-tuned from `Helsinki-NLP/opus-mt-itc-itc`:

- [`TigreGotico/opus-mt-pt-mwl`](https://huggingface.co/TigreGotico/opus-mt-pt-mwl), Portuguese to Mirandese, at revision `f9b1e74a003a6ef2cb8a46341d1ecf8b9602446f`, with the prefix `>>mwl<<`.
- [`TigreGotico/opus-mt-mwl-pt`](https://huggingface.co/TigreGotico/opus-mt-mwl-pt), Mirandese to Portuguese, at revision `90afb08509b653af3f1045967e1af906163cb45e`, with the prefix `>>por<<`.

`scripts/opus_hyps.py` translates the gold files with beam 5 on the CPU and writes `bench/opus-mt-pt-mwl/` and `bench/opus-mt-mwl-pt/`. The forward columns score the output against the `mwl` column, as for the translator. The reverse columns score it against the `pt` column, as for `to_portuguese`. The model cards give other chrF values for some of these sets, because they use another scorer and other decoding settings.

![chrF2 of the opus-mt models against this package. Portuguese to Mirandese, Full system scores higher than opus-mt-pt-mwl on 4 of 6 sets; Mirandese to Portuguese, to_portuguese scores higher than opus-mt-mwl-pt on 1 of 6 sets. On tatoeba.tsv: opus-mt-pt-mwl 63.2 and Full system 64.3; opus-mt-mwl-pt 71.6 and to_portuguese 60.6.](img/opus.png)

`img/plot_opus.py` makes this figure from `bench/results.json`.

| Set | Rows | opus-mt-pt-mwl: exact | opus-mt-pt-mwl: chrF2 | Full system: chrF2 | opus-mt-mwl-pt: exact | opus-mt-mwl-pt: chrF2 | `to_portuguese`: chrF2 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `wikimedia_test.tsv` | 1,489 | 0.148 | 88.3 | 94.7 | 0.281 | 92.1 | 85.3 |
| `wikimedia_dev.tsv` | 493 | 0.144 | 88.4 | 94.2 | 0.272 | 92.8 | 84.2 |
| `tatoeba.tsv` | 35 | 0.371 | 63.2 | 64.3 | 0.514 | 71.6 | 60.6 |
| `convencao.tsv` | 76 | 0.868 | 90.3 | 96.1 | 0.882 | 94.2 | 95.1 |
| `sendim_sentences.tsv` | 86 | 0.140 | 75.0 | 73.9 | 0.198 | 77.9 | 70.1 |
| `sendim_vocab.tsv` | 254 | 0.504 | 63.8 | 63.1 | 0.543 | 62.3 | 54.5 |

```bash
uv run --with sacrebleu --with-editable . python scripts/evaluate.py gold/tatoeba.tsv --hyps bench/opus-mt-pt-mwl
```

Read the table with these limits in mind:

- The models are not independent of this package. The first training stage of both models used 986,878 pairs: Portuguese sentences from `TigreGotico/portuguese_diacritized_text`, with the output of pt2mirandese 0.3.5a2 as the Mirandese side. The second stage used two files of `TigreGotico/mwl-text`: `native_backtranslated` (56,589 pairs: Mirandese text by native writers, with a Portuguese side made by a language model) and `wikisource_literary_v2` (5,006 pairs: Mirandese translations of Portuguese literary works, aligned with the originals). A random 2 % of the native pairs was the dev set for early stopping. The Mirandese to Portuguese model used the same pairs with source and target swapped. The model cards (README revisions `dbbe4443c5391639b565d06de5baa102fcc841d1` and `e067bbdb263ef9f5c82b018407eab5bf15e67d5a`) state the filter: a training pair was removed when one of its sides was equal to a side of a test row after normalisation, or shared a word 6-gram with one. The test rows were those of `tatoeba.tsv`, `sendim_sentences.tsv` and `sendim_vocab.tsv`, 7 of the 76 rows of `convencao.tsv`, and 500 rows of `wikisource_literary_v2`. The filter did not check the wikimedia sets. It cannot remove a single word that a pair shares with a gold row. The overlap counts below are measured against the gold files of this repository.
- Some gold rows are in the training pairs (`bench/opus-mt-overlap.json`). In `wikimedia_test.tsv`, 66 rows of 1,489 have their Portuguese side in the first-stage pairs, and 28 have the whole pair. In `wikimedia_dev.tsv` the counts are 26 and 10 of 493. A Mirandese word 6-gram is shared with the first-stage pairs by 352 rows of `wikimedia_test.tsv` and 102 rows of `wikimedia_dev.tsv`, and with the second-stage pairs by 19 and 6 rows. In `convencao.tsv`, one row (R06) is in the second-stage pairs. No row of `tatoeba.tsv`, `sendim_sentences.tsv` or `sendim_vocab.tsv` is in the training pairs.
- The word lists of pt2mirandese come from all the gold files, so its columns describe text that the word lists contain. This favours pt2mirandese on every set. The first-stage pairs carry the output of an earlier pt2mirandese, so part of this effect can reach the models too.
- `sendim_vocab.tsv` holds single words, and the models translate sentences.

## L Palrador

L Palrador is a rule-based Portuguese to Mirandese translator by Sendim em Linha, at tradutor.sendim.net. The site states no licence, so the repository holds the scores only, in `bench/palrador.json`, and the SHA-256 hash of the file of its outputs (`102c5a7dc367250751e4a34146b48e8ddbf0a4f804de2f3f8e328da5dc85cfcb`). The output text is not stored. `scripts/compare_palrador.py` scores both systems on the rows that L Palrador translated, with the metrics and the normalisation of `scripts/evaluate.py`. It needs the file of outputs, one JSON object per row.

L Palrador was called with its default variety, at 1 request per second. Every row of the three sets was translated, so the row counts are those of the gold files.

![chrF2 of pt2mirandese against L Palrador: pt2mirandese is ahead on 2 of 3 sets and behind on tatoeba, where it scores 64.3 and L Palrador 77.2.](img/palrador.png)

`img/plot_palrador.py` makes this figure from `bench/palrador.json`.

| Set | Rows | pt2mirandese: exact | pt2mirandese: chrF2 | L Palrador: exact | L Palrador: chrF2 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `wikimedia_test` | 1,489 | 0.369 | 94.7 | 0.097 | 87.1 |
| `tatoeba` | 35 | 0.486 | 64.3 | 0.800 | 77.2 |
| `convencao` | 76 | 0.987 | 96.1 | 0.895 | 89.5 |

```bash
uv run --with sacrebleu --with-editable . python scripts/compare_palrador.py --runs palrador_gold.jsonl --write bench/palrador.json
```

Read the table with these limits in mind:

- The reference of `wikimedia_test.tsv` holds translations that editors made with Content Translation. pt2mirandese builds its word lists from the same corpus. This favours pt2mirandese.
- `tatoeba.tsv` holds sentences that contributors wrote. On this set L Palrador scores higher than pt2mirandese, on chrF2 and on exact matches.
- `convencao.tsv` holds the examples of the Convenção Ortográfica, and `pt2mirandese/data/convencao.tsv` gives pt2mirandese a word list from the same examples. This favours pt2mirandese too.
- `tatoeba.tsv` has only 35 rows, so its scores change by several points with a few sentences.

---
[← Articles and gender](articles-and-gender.md) · [Home](index.md) · [Sources →](sources.md)
