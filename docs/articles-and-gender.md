# Articles and gender
<!-- agent-hint
covers: the article forms, the contractions, the gender rule and title case
source: pt2mirandese/__init__.py:CLOSED, ARTICLE_AFTER, ARTICLE_FORMS, NOUN_GENDER, PLURAL_AFTER_ARTICLE, _article_gender
generated: no
verify: d=$(mktemp -d) && sed '/^```/d' docs/articles-and-gender.md > $d/p.txt && python3 -m doctest $d/p.txt && python3 -c 'import re; from pt2mirandese import CLOSED; t=open("docs/articles-and-gender.md",encoding="utf-8").read().split("\n## The article agrees")[0]; r=[p for a,b in re.findall(r"^\| ([^|]+) \| ([^|]+) \|$",t,re.M) for p in zip(a.split(", "),b.split(", ")) if p[0] in CLOSED]; bad=[(p,CLOSED[p[0]]) for p in r if CLOSED[p[0]]!=p[1]]; print(len(r)); assert len(r)>=20 and not bad,bad'
see: evaluation.md
-->

## Definite articles

| Portuguese | Mirandese |
| --- | --- |
| o | l |
| a | la |
| os | ls |
| as | las |

## Contractions

| Portuguese | Mirandese |
| --- | --- |
| ao, à, aos, às | al, a la, als, a las |
| do, da, dos, das | de l, de la, de ls, de las |
| no, na, nos, nas | ne l, na, ne ls, nas |
| pelo, pela, pelos, pelas | pul, pula, puls, pulas |
| com o, com a, com os, com as | cul, cula, culs, culas |
| para o, para a, para os, para as | pa l, pa la, pa ls, pa las |
| num, numa, nuns, numas | nun, nua, nuns, nuas |
| dum, duma, duns, dumas | dun, dua, duns, duas |
| de um, de uma | dun, dua |
| em um, em uma | nun, nua |

*la*, *l* and *de* elide before an unaccented vowel or *h* (*l'alma*, *l'home*), but not before a capital.
Before an accented vowel they keep the full form: *la época*, *l único*, *de África*. Before an accented vowel, the Mirandese side of the gold sets has 4,428 full forms and 30 elided forms. The three `wikimedia_*.tsv` files alone, which hold sentences that editors translated before machine drafts arrived, have 261 full forms and 4 elided forms.

## The article agrees with the Mirandese noun

Mirandese noun gender follows the ending: *-o* is masculine and *-a* is feminine. Sometimes the word list gives a Mirandese noun whose ending has the other gender than the Portuguese noun. Then the article changes to agree with the Mirandese noun. The same change applies to a contraction that ends in an article.

```python
>>> from pt2mirandese import translate
>>> translate("O solo é bom.")
'La tierra ye buono.'
>>> translate("A criança brinca.")
'L nino gaie.'
>>> translate("Do solo.")
'De la tierra.'
>>> translate("No solo.")
'Na tierra.'
>>> translate("Pelo solo.")
'Pula tierra.'
>>> translate("Com o solo.")
'Cula tierra.'
>>> translate("Ao solo.")
'A la tierra.'
```

The rule changes the article only when both nouns end in *-o* or *-a* (or *-os*, *-as* in the plural) and the two endings differ. Otherwise the article stays.

### Nouns with a fixed gender

Some nouns have an ending that does not show the gender. A native speaker gives the gender of these nouns:

| Mirandese noun | Gender |
| --- | --- |
| fin | feminine |
| calor | feminine |
| nariç, narizes | feminine |
| árble | masculine |
| quelor | masculine |
| delor | masculine |

```python
>>> translate("Vi o fim do filme.")
'Bi la fin de l filme.'
>>> translate("A dor passou.")
'L delor passou.'
```

After an article, *nariç* becomes the plural *narizes*, and the article becomes plural too:

```python
>>> translate("O nariz dói.")
'Las narizes duole.'
```

## Articles before given names

The article before a given name in `data/names.txt` changes as follows. *o*, *a*, *do* and *da* keep the article. The other forms lose it:

| Portuguese | Mirandese |
| --- | --- |
| o, a | l, la |
| do, da | de l, de la |
| no, na | an |
| ao, à | a |
| pelo, pela | por |
| com o, com a | cun |

```python
>>> translate("A casa da Maria.")
'La casa de la Marie.'
>>> translate("Falei na Maria.")
'Falei an Marie.'
>>> translate("Falei com o Virgílio.")
'Falei cun Virgílio.'
```

*a* before a name that does not end in *-a* is the preposition, and stays *a*:

```python
>>> translate("Dedicados a Symmachus.")
'Dedicados a Symmachus.'
```

## A place after a verb of motion

*a* before a capitalised name after a verb of motion is the preposition, with no article: *Se fures a Miranda* (Vasconcellos 1901, vol. 2 p. 334). *foi*, *foram*, *fui*, *fomos* and *foste* are also forms of *ser*, so after them *a* is a preposition only when the whole name is a city in `data/places.txt`. A country after them reads as the predicate of *ser*: *foi a Rússia, em 1889* keeps the article. `data/places.txt` has the class of each name in a second column. The list holds Portuguese labels of Wikidata (CC0) for countries, capitals, capitals of sovereign states, municipalities of Portugal and Brazil, and cities of 500,000 inhabitants or more. A name that is also a given name in `data/names.txt` is left out. `scripts/build_places.py` writes the list. A second place in the list after *e* or *ou* keeps *a* when a verb of motion governs the first *a* and only a purpose infinitive phrase stands between them: *foram a Lisboa ver o mar e a Porto*. No source states this rule: it extends the first.

```python
>>> translate("Foram a Lisboa.")
'Fúrun a Lisboua.'
>>> translate("Foi a Primeira Guerra Mundial.")
'Fui la Purmeira Guerra Mundial.'
```

## Title case

`translate` sets an internal `title_case` flag when the line has two words or more and each word starts with a capital, as in a heading. It is not an argument: the caller cannot set it.

In title case, a word that is a given name and also a common noun in `data/lexicon.tsv` is the noun. The article before it stays an article. *Dor* is a given name in `data/names.txt`:

```python
>>> translate("Escrevi à Dor.")
'Screbi a Delor.'
>>> translate("À Dor")
'Al Delor'
>>> translate("À Maria")
'A Marie'
```

In the sentence, *Dor* is a name and *à* becomes *a*. In the heading, *Dor* is the noun *delor*, so *à* becomes *al*, the masculine form for *delor*. A name that is not in the word list, such as *Maria*, stays a name in title case.

---
[← How it works](how-it-works.md) · [Home](index.md) · [Evaluation →](evaluation.md)
