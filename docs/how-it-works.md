# How it works
<!-- agent-hint
covers: the steps translate applies, the word lookup order and the three layers of rules and lists
source: pt2mirandese/__init__.py:translate, word, rules; pt2mirandese/data/
generated: no
verify: d=$(mktemp -d) && sed '/^```/d' docs/how-it-works.md > $d/p.txt && python3 -m doctest $d/p.txt && python3 -c 'import re; t=open("docs/how-it-works.md",encoding="utf-8").read(); n=lambda f: sum(1 for _ in open("pt2mirandese/data/%s.tsv"%f,encoding="utf-8"))-1; w=re.search(r"holds ([\d,]+) words that the Conven.*?lexicon.tsv` holds ([\d,]+) words.*?lhenguabase.tsv` adds (\d+) words.*?wiktionary.tsv` adds (\d+) more",t).groups(); assert [int(x.replace(",","")) for x in w]==[n("convencao"),n("lexicon"),n("lhenguabase"),n("wiktionary")],w'
see: articles-and-gender.md
-->

`translate` takes one line of European Portuguese and returns one line of Mirandese. Text with line breaks goes through line by line.

## The three layers

The translator works in three layers. A word goes to the first layer that has it.

Before the layers, `data/native.tsv` holds the corrections of a native speaker. They win over every other source. Some are false friends: Portuguese *brincar* is Mirandese *gaiar*, because Mirandese *brincar* means *saltar*. Portuguese *bolo* is *bolho*, because Mirandese *bolo* is *voo*. A verb row covers every form of the verb (*brincavam* > *gaiában*, *quebrou* > *scachou*).

1. **Closed classes** come from the tables of the Convenção: articles (*l*, *la*, *ls*, *las*), contractions (*de l*, *al*, *cul*, *pa l*), pronouns, possessives, demonstratives, prepositions, adverbs and the present tense of the irregular verbs. Each group in `data/closed.tsv` names its source: a page of the Convenção, a corpus count or another cited work, such as Vasconcellos 1900.
2. **Word lists.** `data/convencao.tsv` comes first: it holds 1,699 words that the Convenção prints, such as *scola*, *dixo* and *irie*, and its form wins over the corpus. Claude Opus 5.5 glossed each Mirandese word on each page into Portuguese, and a second pass checked each gloss against its page. A gloss stays only when the word is Mirandese, the gloss is right, and the Portuguese word has no other common sense that Mirandese writes differently: *verão* is summer as well as *beran*, they will see. `scripts/build_convencao.py` builds the list. `data/lexicon.tsv` holds 10,106 words whose Mirandese form the rules do not give, such as *tierra*, *muorte* and *anho*. `scripts/learn_lexicon.py` builds them from every parallel pair in `gold/`: 113,593 rows, of which 109,990 are different pairs. Each pair counts with the weight of its source file, because native writing is the authority and Mirandese Wikipedia is partly machine translation: the Convenção rows count 5, the Tatoeba sentences and the Sendim pairs count 3, and every Wikipedia file counts 1 (the editor-translated pairs, the mined pairs and the back-translated pairs). A pair that is in more than one file counts once, with its highest weight. `count` and `total` in the file are weighted sums, so a form that two Tatoeba sentences give (6) outweighs a form that Wikipedia gives five times (5). A form needs at least two occurrences to enter the word list, whatever its weight, so a single sentence adds no word. `scripts/learn_lexicon.py` stops on a gold file that has no weight. Where the writers disagree (*lhéngua* and *léngua*), the form with the highest weighted count wins. `data/lhenguabase.tsv` adds 296 words from the [Lhenguabase](https://lhenguabase.wikibase.cloud) that the parallel data does not check, such as *gabilanes* and *majaricones*. The Lhenguabase glosses a lemma, so Claude Opus 5.5 gave each Mirandese form the Portuguese word in the same gender and number. `data/wiktionary.tsv` adds 176 more from the Portuguese Wiktionary. A verb that a word list spells with another stem gives that stem to its other forms: *ficar* > *quedar*, so *ficaram* > *quedórun*. `data/verbs.tsv` keeps only the verbs whose forms the parallel data writes that way, because a vowel that changes only under stress does not carry (*buoltar*, but *boltou*). `scripts/build_verbs.py` builds it after each rebuild of the word list.
3. **Spelling rules** convert the rest. Among them: *v* > *b*, *-ção* > *-çon*, final *-z* > *-ç*, initial *es-* > *s-*, *en-*/*in-* > *an-*, pretonic *con-* > *cun-*, stressed final *-ia* > *-ie*, *-mento* > *-miento*, and the verb endings of the Convenção tables (*cantórun*, *cantában*, *comie*, *cantarie*, *canteste*, *cantáren*, *comisse*, *comíssen*). Where the parallel data writes an ending another way, the rules keep the Portuguese ending until a native speaker decides: *cantassen* or *cantássen*, *cantaríamos* or *cantariemos*.

Some rules need the words around a word. *muito* is *mui* before an adjective or an adverb (*mui grande*) and *muito* before a noun, a preposition or a pause (*gusto muito de ti*, *hai muito tiempo*), as a native speaker reports. *não* is *nun* before a verb and *nó* before a pause, Convenção p. 30: *el dixo que nó*. *a* is the article *la* except before an infinitive, a numeral or a pronoun. *la*, *l*, *de* and *que* elide before a vowel (*l'alma*, *d'outro*, *qu'el*). *nos* before the verb is the pronoun *mos*. A personal name takes no article after *no*, *ao*, *pelo* or *com o*: *falei com o Virgílio* > *falei cun Virgílio*. *o*, *a*, *do* and *da* keep the article: *a casa da Maria* > *la casa de la Marie*. `data/names.txt` lists the given names from Wikidata. A name that the Portuguese side of the gold files writes after an article more often than after a bare preposition is a place, which keeps its article (*de la Ouropa*), and is left out. `scripts/build_names.py` builds the list. A given name in the list also keeps its spelling. Roman numerals, acronyms (*TV*), one-letter abbreviations (*a.C.*), web and e-mail addresses and template slots stay as they are.

The spelling follows the 2000 Adenda to the Convenção, which writes *ie*, *uo* and *ye* without the circumflex.

## Steps

1. Normalize the text to Unicode NFC.
2. Split the text into tokens: words, spaces, punctuation, template slots (`{name}`), web addresses and e-mail addresses. Slots and addresses stay as they are.
3. Find title case. When the line has two words or more and each word starts with a capital, the line is a heading. See [Articles and gender](articles-and-gender.md#title-case).
4. For each word, apply the first rule that matches:
   1. Keep a one-letter abbreviation (*a.C.*) and a Roman numeral.
   2. Write *com o* or *com a* before a given name as *cun*.
   3. Drop the article before a given name after a preposition: *no* > *an*, *ao* > *a*, *pelo* > *por*. *do* > *de l* and *da* > *de la* keep it.
   4. Join *com*, *para*, *de* and *em* with the article after them: *com o* > *cul*, *para a* > *pa la*, *de um* > *dun*.
   5. Write *muito* as *mui* before an adjective or an adverb, and as *muito* before a noun, a preposition or a pause.
   6. Write *não* as *nó* before a pause.
   7. Keep *a* as the preposition before an infinitive, a numeral or a pronoun.
   8. Write *nos* before a verb as the pronoun *mos*.
   9. Keep an acronym (*TV*) in mixed-case text.
   10. Spell a capitalized word inside a sentence as a proper name: it keeps its *V* and its initial *l-*.
   11. Otherwise, look up the word (see the next section).
5. Change each article to agree with the Mirandese noun after it. See [Articles and gender](articles-and-gender.md).
6. In a line of capitals with two words or more, write every word in capitals, so that a changed article (*O* > *LA*) keeps the case of the line.
7. Elide *la*, *l*, *de* and *que* before an unaccented vowel or *h*: *l'alma*, *d'outro*, *qu'el*.

## Word lookup

`word` converts one lowercase word with no context. It uses the first source that has the word:

1. `data/native.tsv`, the corrections of a native speaker.
2. The closed classes in `data/closed.tsv`: articles, contractions, pronouns and other short words.
3. The verbs of `data/native.tsv`, in all their forms.
4. `data/convencao.tsv`, the words that the Convenção prints.
5. `data/lexicon.tsv`, the words that the parallel data gives.
6. The verbs of `data/verbs.tsv`, in all their forms.
7. For a word with a hyphen, the verb and each object pronoun one by one.
8. The spelling rules in `rules()`: for example *v* > *b*, *-ção* > *-çon*, initial *es-* > *s-*.

## Examples

```python
>>> from pt2mirandese import translate, word
>>> translate("O livro do meu pai está na mesa.")
'L lhibro de l miu pai stá na mesa.'
>>> translate("Ela foi com o irmão para a escola e começou a escrever um poema.")
'Eilha fui cul armano pa la scola i ampeçou a screbir un poema.'
>>> translate("Falei com o Virgílio.")
'Falei cun Virgílio.'
>>> translate("A alma e o homem.")
"L'alma i l'home."
>>> word("história")
'stória'
```

The command line reads one line at a time from standard input:

```console
$ echo "O livro do meu pai está na mesa." | pt2mirandese
L lhibro de l miu pai stá na mesa.
```

---
[← Quickstart](quickstart.md) · [Home](index.md) · [Articles and gender →](articles-and-gender.md)
