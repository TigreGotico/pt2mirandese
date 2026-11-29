# How it works

<!-- agent-hint: source is translate() and word() in pt2mirandese/__init__.py. -->

`translate` takes one line of European Portuguese and returns one line of Mirandese. Text with line breaks goes through line by line.

## Steps

1. Normalize the text to Unicode NFC.
2. Split the text into tokens: words, spaces, punctuation, template slots (`{name}`), web addresses and e-mail addresses. Slots and addresses stay as they are.
3. Find title case. When the line has two words or more and each word starts with a capital, the line is a heading. See [Articles and gender](articles-and-gender.md#title-case).
4. For each word, apply the first rule that matches:
   1. Keep a one-letter abbreviation (*a.C.*) and a Roman numeral.
   2. Write *com o* or *com a* before a given name as *cun*.
   3. Drop the article before a given name: *do* > *de*, *no* > *an*, *ao* > *a*, *pelo* > *por*.
   4. Join *com*, *para*, *de* and *em* with the article after them: *com o* > *cul*, *para a* > *pa la*, *de um* > *dun*.
   5. Write *muito* as *mui* before an adjective or an adverb, and as *muito* before a noun, a preposition or a pause.
   6. Write *não* as *nó* before a pause.
   7. Keep *a* as the preposition before an infinitive, a numeral or a pronoun.
   8. Write *nos* before a verb as the pronoun *mos*.
   9. Keep an acronym (*TV*) in mixed-case text.
   10. Spell a capitalized word inside a sentence as a proper name: it keeps its *V* and its initial *l-*.
   11. Otherwise, look up the word (see the next section).
5. Change each article to agree with the Mirandese noun after it. See [Articles and gender](articles-and-gender.md).
6. Elide *la*, *l*, *de* and *que* before an unaccented vowel or *h*: *l'alma*, *d'outro*, *qu'el*.

## Word lookup

`word` converts one lowercase word with no context. It uses the first source that has the word:

1. `data/native.tsv`, the corrections of a native speaker.
2. The closed classes in the code: articles, contractions, pronouns and other short words.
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

**Read next:** [Articles and gender](articles-and-gender.md) · [Index](index.md)
