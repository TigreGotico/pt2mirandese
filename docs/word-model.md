# Word model
<!-- agent-hint
covers: the optional word 3-gram model, its training text, the leak guard, the choice points and the licence
source: pt2mirandese/lm.py, pt2mirandese/__init__.py:_choose, scripts/build_lm.py, pt2mirandese/data/lm.tsv.gz
generated: pt2mirandese/data/lm.tsv.gz and bench/lm_train_hashes.txt come from scripts/build_lm.py
verify: python3 -c "from pt2mirandese import translate as t; assert t('Ele disse que não.')==t('Ele disse que não.', lm=False)"
see: evaluation.md
-->

`translate(text)` does not use the word model. `translate(text, lm=True)` does: the rules still translate every word, but at each choice point they also offer the other form, and a word 3-gram model of Mirandese picks the likelier sentence.

## The model

`pt2mirandese/lm.py` holds a word 3-gram model with interpolated Kneser-Ney smoothing, in pure Python. `data/lm.tsv.gz` holds its trigram counts, and the model loads them on the first call with `lm=True`. A word is a lowercase run of letters. An elided word keeps its apostrophe, so *l'alma* is the words *l'* and *alma*.

## Choice points

A choice point lists the form of the rules first and then each other form. The model settles the points from left to right. For each point it scores the whole line with each form, keeps the form with the highest log probability, and keeps the form of the rules in a tie.

- *a*: the article *la* or the preposition *a*.
- *a*, *o*, *do*, *da*, *no*, *na*, *ao*, *à*, *pelo*, *pela* before a name: the form that drops the article, the preposition alone, or the contraction.
- *com o*, *para o*, *de um*, *em um* and their forms: the contraction (*cul*, *pa l*, *dun*, *nun*) or the two words (*cun l*, *para l*, *de un*, *an un*).
- *muito*: *muito* or *mui*.
- *não*: *nó* or *nun*.
- *nos* before a verb: *mos* or *ne ls*.
- A word that two word lists spell in different ways: each form.
- The elision of *la*, *l*, *de* and *que* before a vowel, after the other points: *l'alma* or *l alma*.

## Skipping choice points

`translate(text, lm=True, lm_skip=frozenset({"elision"}))` leaves the named choice points to the form of the rules. The names are `article` (*a*, both cases), `name` (before a name), `contraction`, `muito`, `nao`, `nos`, `variant` (words with two spellings in the word lists) and `elision`.

The environment variable `PT2MWL_LM_PATH` names another count file in the format of `data/lm.tsv.gz`. The model reads it in place of the shipped file, on first use.

## Training text and leak guard

`scripts/build_lm.py` reads the Mirandese Wikipedia sentences of the `mwl-tts-text` dataset. It drops a sentence in three cases, in this order:

1. The normalised text (NFC, lowercase, single spaces) is the same as the Mirandese side of a row, or of an alternative, in any file of `gold/`.
2. It has a run of 5 words that a gold sentence has too.
3. The character trigrams of the sentence and of a gold sentence have a Jaccard similarity of 0.8 or more.

The script prints the number of rows in, the number each rule removes and the number out. `bench/lm_train_hashes.txt` holds the SHA-1 of each kept sentence, and `tests/test_lm.py` checks that no gold sentence has one of these hashes. The data file stays under 5 MB; `--min-count` drops rare trigrams.

```bash
python scripts/build_lm.py path/to/sentences.tsv
```

The text of Terreiro and of RTP is never used.

## Licence

The counts derive from the Mirandese Wikipedia, which is CC-BY-SA 4.0. `data/lm.tsv.gz` is CC-BY-SA 4.0 too. See [Sources and licence](sources.md).

---
[← Articles and gender](articles-and-gender.md) · [Home](index.md) · [Evaluation →](evaluation.md)
