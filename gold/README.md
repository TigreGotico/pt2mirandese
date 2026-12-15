# Gold data

Every file has the same columns.

| Column | Content |
| --- | --- |
| `id` | `w` + line number in the OPUS release, `t` + Tatoeba sentence id, `R` + rule id, `m` + mined pair number, `u` + back-translated sentence number, `sx_` + text and position for a Sendim sentence, or `sv_` + number for a Sendim word |
| `pt` | the European Portuguese |
| `mwl` | the Mirandese reference |
| `alt` | other accepted forms, separated by `|` |
| `source` | where the pair comes from |
| `kind` | `word`, `phrase` or `sentence` |
| `class` | `closed`, `regular` or `lexical` for the Convenção rows |
| `note` | for the Convenção rows, whether the source prints the Portuguese or the Portuguese is a gloss |

## wikimedia_train.tsv, wikimedia_dev.tsv, wikimedia_test.tsv

These come from the OPUS wikimedia mwl-pt release v20260327: 9,709 sentence pairs from Wikipedia articles that editors translated from Portuguese into Mirandese with the Content Translation tool. `scripts/make_gold.py` builds them. It drops a pair when the two sides are the same (33), when a side has fewer than three words (1,105), when the length ratio shows a sentence cut on one side (334), when the Portuguese repeats an earlier pair (19), and when the Mirandese comes from a translation published since MinT machine drafts arrived in 2023 (481). That leaves 7,737 pairs. `cx_mint_era.tsv` lists those translations; `scripts/fetch_cx.py` writes it.

The first hex digit of the sha256 of the Portuguese side picks the split, so the split does not depend on the order of the release: 0 to 2 is test (1,489), 3 is dev (493) and the rest is train (5,755). The rules were tuned on dev; the test split was read only after each round of tuning. The word list learns from all three splits and from every other file here, because Mirandese text is scarce.

The Mirandese side is text that editors wrote, not checked against the Convenção. Its translators write *l-* where the Convenção asks for *lh-* in most words (*libro*, *léngua*), and some rows keep a Portuguese word.

The files are CC-BY-SA 4.0, as the OPUS release is. `OPUS_wikimedia_LICENSE` is the licence text from the release.

## wikipedia_mined.tsv

54,360 sentence pairs mined from Portuguese and Mirandese Wikipedia articles on the same subject. A pair links two sentences by character n-gram similarity, and it is kept when its margin over the next best link is 0.10 or more. In a labelled sample of 450 pairs, about 89% of the kept pairs are translations and 98% are translations or partial translations. The `source` column links the revision of the Mirandese article, and `note` gives the margin.

These articles follow the Convenção more often than the Content Translation pairs do: *lhéngua* is more frequent than *léngua* here. A large part of Mirandese Wikipedia was respelled from Portuguese by an automatic tool, which also respelled English titles (*History* > *Story*), so the Mirandese side is not all native writing.

The mining scripts and the labelled sample are in the knowledge wiki of the project, under `audits/kev-iberian/evidence/mirandese-pairs/`.

## wikipedia_backtranslated.tsv

51,045 Mirandese sentences from Wikipedia that the mining did not pair, each with a European Portuguese translation by Claude Haiku 5.5. The Mirandese side is Wikipedia text, with the same caveat as above; **the Portuguese side is machine translation**, as the `note` column says. The model had the instruction to translate faithfully into pt-PT, keep names and numbers, and copy text in other languages unchanged. A script checked that every input sentence has exactly one non-empty translation. Sentences that are Spanish or Asturian, not Mirandese, were dropped (78).

These pairs give the word list the Mirandese forms that Wikipedia writes. Use the Portuguese side as training input only with that caveat.

Wikipedia text is CC-BY-SA 4.0, so both files are CC-BY-SA 4.0.

## tatoeba.tsv

35 everyday sentences from Tatoeba with a link between Mirandese and Portuguese. When Tatoeba links one Portuguese sentence to several Mirandese ones (*Concordo*: *Stou d'acuordo*, *Cuncordo*), the first is the reference and the others are in `alt`. Six Portuguese sides on Tatoeba are Brazilian (*Papai Noel*, *Me chame*). Their `pt` is a pt-PT version written by hand, and `note` keeps the Tatoeba text. Tatoeba is CC-BY 2.0 FR.

## convencao.tsv

76 example pairs from the *Convenção Ortográfica da Língua Mirandesa* (1999), one per rule, each with its PDF page. The Mirandese is written in the spelling of the 2000 Adenda (*ie*, *uo*, *ye*). Most Portuguese sides are glosses of the printed Mirandese, as the `note` column says. Two rows follow other sources: 200 is *dous cientos* by a native-speaker ruling, with *duzientos* as an alternative, and the 3rd plural forms accept the form without an accent that the corpus writes.

The rules come from the same book, so this set measures coverage of the norm, not translation of unseen text.

## sendim_sentences.tsv, sendim_vocab.tsv

Native-written pairs from the course Sendim em Linha, by Amadeu Ferreira, at <https://sendim.net>. The Mirandese side is the Sendim variety of Mirandese, which the author wrote. The Portuguese side is the author's translation.

`sendim_sentences.tsv` has 86 sentence pairs from four lessons: lessons 127 and 129 (an idyll, 7 rows), 133 and 135 (a text on the *torga*, 24 rows), 145 and 146 (a parable of a father and seven sons, 33 rows) and 157 and 159 (a text on the ant, 22 rows). Each lesson prints a Mirandese text and its Portuguese translation. The `note` column says whether a pair joins one sentence of each text or one line of each text. The `source` column names the lesson. The `alt` column is empty.

`sendim_vocab.tsv` has 254 word and phrase pairs from the vocabulary lessons 84 (103 rows), 85 (147 rows) and 86 (4 rows). The Portuguese side is the gloss of the lesson, and the `note` column holds the part of speech that the lesson prints. The `kind` column is `phrase` when the Portuguese side has a space and `word` when it has none. The `alt` column holds an accepted variant in 11 rows (for example *raçon* for *racion*).

The word list in `pt2mirandese/data/lexicon.tsv` is built from these pairs, with the weight of a native text (3 in `scripts/learn_lexicon.py`). The Sendim variety has forms that differ from the Convenção, so a form from these files can differ from the one that the Convenção prints; the Convenção word list wins where both give a form.

No licence is stated by the author; published by the repository owner's decision.

## cx_mint_era.tsv

The Content Translation translations published since MinT drafts arrived. `scripts/make_gold.py` drops their pairs; the word list does not read this file.

## passing.txt

The ids of the dev rows that the translator gets exactly right. `tests/test_gold.py` fails when one of them stops passing. `scripts/pin_passing.py` rewrites the list.
