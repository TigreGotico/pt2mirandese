# pt2mirandese
<!-- agent-hint
covers: what pt2mirandese does, how to install it and where the docs are
source: pt2mirandese/__init__.py; pyproject.toml
generated: no
verify: python3 -c 'import re,ast; t=open("README.md",encoding="utf-8").read(); ns={}; b="\n".join(re.findall(r"```python\n(.*?)```",t,re.S)); exec("\n".join(re.findall(r"^from .*",b,re.M)),ns); e=re.findall(r"^(\w+\(.*?\)) *\n?# ?(\(.*\)|\x27[^\x27]*\x27)",b,re.M); bad=[(x,y,eval(x,ns)) for x,y in e if eval(x,ns)!=ast.literal_eval(y)]; assert len(e)==2 and not bad,(len(e),bad); from pt2mirandese import translate; x,y=re.search(r"echo (\".*?\") \| pt2mirandese\n```\n\n```text\n(.*?)\n```",t).groups(); assert translate(ast.literal_eval(x))==y,(x,y); from pt2mirandese.reverse import to_portuguese; x,y=re.search(r"to_portuguese\((\".*?\")\)` gives `(.*?)`",t).groups(); assert to_portuguese(ast.literal_eval(x))==y,(x,y)'
see: docs/index.md
-->

`pt2mirandese` translates European Portuguese text into Mirandese with hand-written rules and word lists. It is a baseline for a language with few resources: it needs no model and no network.

[Mirandese](https://en.wikipedia.org/wiki/Mirandese_language) (*lhéngua mirandesa*, ISO 639-3 `mwl`) is an Astur-Leonese language of the Terra de Miranda in north-east Portugal. It has fewer than 4,000 speakers and is co-official with Portuguese in its region. Its spelling follows the *Convenção Ortográfica da Língua Mirandesa* (1999).

## Install and use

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

`to_portuguese`, from `pt2mirandese.reverse`, translates Mirandese into Portuguese with the same word lists in reverse: `to_portuguese("L lhibro de l miu pai stá na mesa.")` gives `O livro do meu pai está na mesa.`

`translate` takes one sentence or line and keeps template slots such as `{name}`. `word` converts one lowercase word with no context. A demo runs in the browser: [TigreGotico/pt2mirandese](https://huggingface.co/spaces/TigreGotico/pt2mirandese) on Hugging Face. The page runs this package with Pyodide, and `space/` holds its source.

## Documentation

| Page | Content |
| :--- | :--- |
| [Quickstart](docs/quickstart.md) | install, command line, Python, the three functions |
| [How it works](docs/how-it-works.md) | the three layers, the steps of `translate` and the word lookup |
| [Articles and gender](docs/articles-and-gender.md) | article forms, contractions, the gender rule, title case |
| [Evaluation](docs/evaluation.md) | the gold sets, the scores and the commands that print them |
| [Sources and licence](docs/sources.md) | the works and the data behind the rules and word lists |
| [Contributing](docs/contributing.md) | add a rule, run the gold check, rebuild the word lists |

The code is Apache-2.0. The word lists and the Wikipedia gold files are CC-BY-SA 4.0. See [Sources and licence](docs/sources.md).
