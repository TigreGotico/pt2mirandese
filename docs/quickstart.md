# Quickstart
<!-- agent-hint
covers: how to install pt2mirandese and call translate, to_portuguese, word_to_portuguese, word and rules
source: pt2mirandese/__init__.py:translate, word, rules, main; pt2mirandese/reverse.py:to_portuguese, word_to_portuguese; pyproject.toml
generated: no
verify: python3 -c 'import re,ast; t=open("docs/quickstart.md",encoding="utf-8").read(); ns={}; b="\n".join(re.findall(r"```python\n(.*?)```",t,re.S)); exec("\n".join(re.findall(r"^from .*",b,re.M)),ns); e=re.findall(r"^(\w+\(.*?\)) *\n?# ?(\(.*\)|\x27[^\x27]*\x27)",b,re.M); bad=[(x,y,eval(x,ns)) for x,y in e if eval(x,ns)!=ast.literal_eval(y)]; assert len(e)==8 and not bad,(len(e),bad); from pt2mirandese import translate; x,y=re.search(r"echo (\".*?\") \| pt2mirandese\n```\n\n```text\n(.*?)\n```",t).groups(); assert translate(ast.literal_eval(x))==y,(x,y)'
see: how-it-works.md
-->

This page shows how to install the package and call it from the shell and from Python. The package has no dependencies and needs no network.

## Example

```bash
uv pip install -e .
echo "O livro do meu pai está na mesa." | pt2mirandese
```

```text
L lhibro de l miu pai stá na mesa.
```

```python
from pt2mirandese import translate, word

translate("Ela foi com o irmão para a escola e começou a escrever um poema.")
# 'Eilha fui cul armano pa la scola i ampeçou a screbir un poema.'
word("história")   # 'stória'
```

`to_portuguese` goes the other way. It takes one Mirandese sentence or line and keeps a word that no word list holds:

```python
from pt2mirandese.reverse import to_portuguese

to_portuguese("L lhibro de l miu pai stá na mesa.")
# 'O livro do meu pai está na mesa.'
```

`word_to_portuguese` reads one word with no context and also gives the table that holds it: a data file name (`native`, `closed`, `convencao`, `article_after`, `lhenguabase`, `wiktionary`, `lexicon`, `verbs`), `suffix` for the ending rule (-çon is -ção), or `None` when the word stays as it is. It joins no two words (de l) and reads no elision (l'auga):

```python
from pt2mirandese.reverse import word_to_portuguese

word_to_portuguese("gaiar")
# ('brincar', 'native')
word_to_portuguese("petiçon")
# ('petição', 'suffix')
```

## Steps

1. Install from a clone of the repository: `uv pip install -e .`. The package needs Python 3.11 or later.
2. Pipe Portuguese into `pt2mirandese`. The command reads standard input and prints one Mirandese line for each line it reads.
3. Or import `translate` in Python. It takes one sentence or line.
4. For a dialog file, call `translate` on each line. A template slot such as `{name}` and an e-mail address stay as they are:

```python
translate("Olá {name}, escreve para ana@exemplo.pt")
# 'Oulá {name}, scribe para ana@exemplo.pt'
```

## Reference

| Name | Takes | Returns |
| :--- | :--- | :--- |
| `translate(text)` | one sentence or line of European Portuguese; a text with line breaks goes through line by line | the Mirandese text |
| `word(w)` | one lowercase word, no context | the Mirandese word, from the word lists and the rules |
| `rules(w, name=False)` | one lowercase word | the spelling by the regular rules alone, with no word list. With `name=True` the word keeps its *v* |
| `main()` | standard input | prints `translate(line)` for each line; this is the `pt2mirandese` command |

```python
from pt2mirandese import rules, word

word("terra")    # 'tierra'  (the word list)
rules("terra")   # 'terra'   (the rules alone)
```

A browser demo of the same package runs on Hugging Face: [TigreGotico/pt2mirandese](https://huggingface.co/spaces/TigreGotico/pt2mirandese). The page in `space/` loads the package with Pyodide.

---
[Home](index.md) · [How it works →](how-it-works.md)
