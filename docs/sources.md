# Sources and licence
<!-- agent-hint
covers: where the rules, word lists and gold data come from, and under which licence
source: pt2mirandese/data/; gold/README.md; scripts/
generated: no
verify: diff <(head -3 pt2mirandese/data/convencao.tsv) <(awk '/^```/{f=0} /^```text$/{f=1;next} f' docs/sources.md) && ! grep -oE '`(gold|scripts|rules|pt2mirandese)/[a-zA-Z_./]*`' docs/sources.md | tr -d '`' | while read -r f; do test -e "$f" || echo "$f"; done | grep .
see: contributing.md
-->

This page lists the works and the data that the rules and the word lists come from. `gold/README.md` describes each gold file and how it was built, and `rules/README.md` explains the citation ledger.

## Example

The Convenção word list names the page of each word:

```bash
head -3 pt2mirandese/data/convencao.tsv
```

```text
pt	mwl	source
abaixo	abaixo	Convenção 1999 p. 24
abril	abril	Convenção 1999 p. 55
```

## Sources

- *Convenção Ortográfica da Língua Mirandesa* (1999). Câmara Municipal de Miranda do Douro and Centro de Linguística da Universidade de Lisboa.
- Ferreira, M. B. (2003). "Resposta a uma recensão crítica da Convenção Ortográfica da Língua Mirandesa". *Revista de Filoloxía Asturiana* 3-4, 327-343. It states what the 2000 Adenda changed.
- OPUS wikimedia mwl-pt, release v20260327 (CC-BY-SA 4.0). J. Tiedemann (2012), "Parallel Data, Tools and Interfaces in OPUS", LREC.
- Portuguese and Mirandese Wikipedia (CC-BY-SA 4.0), for the mined and back-translated pairs.
- Wiktionary, Portuguese edition, Mirandese entries (CC-BY-SA 4.0).
- Lhenguabase, the Mirandese lexical database on Wikibase Cloud (CC-BY-SA 4.0). `scripts/fetch_lhenguabase.py` downloads it.
- Tatoeba (CC-BY 2.0 FR).
- Amadeu Ferreira, Sendim em Linha, <https://sendim.net>: lesson texts and vocabulary lessons in the Sendim variety of Mirandese (`gold/sendim_sentences.tsv`, `gold/sendim_vocab.tsv`).
- Wikidata (CC0), for the given names.

## Licence

The code is Apache-2.0. The word lists in `pt2mirandese/data/` and the Wikipedia gold files come from CC-BY-SA 4.0 sources and are CC-BY-SA 4.0. They also draw on the two Sendim files. The author of those files states no licence, and the repository owner decided to publish them. `gold/tatoeba.tsv` is CC-BY 2.0 FR.

---
[← Evaluation](evaluation.md) · [Home](index.md) · [Contributing →](contributing.md)
