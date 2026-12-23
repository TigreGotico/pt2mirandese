# pt2mirandese documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep '^| \[' docs/index.md | grep -o '([a-z0-9-]*\.md)' | tr -d '()' | sort) && python3 -c 'import re,ast; t=open("docs/index.md",encoding="utf-8").read(); ns={}; from pt2mirandese import translate; x,y=re.search(r"echo (\".*?\") \| pt2mirandese\n```\n\n```text\n(.*?)\n```",t).groups(); assert translate(ast.literal_eval(x))==y,(x,y)'
see: ../README.md
-->

`pt2mirandese` translates European Portuguese text into Mirandese with rules from the *Convenção Ortográfica da Língua Mirandesa* and word lists built from parallel text.

On `wikimedia_test.tsv`, the rules alone score chrF2 87.2 against 62.4 for copying the Portuguese. The full system, with its word lists, scores 94.7. Run `python scripts/evaluate.py gold/wikimedia_test.tsv [--no-lexicon]` to print them. See [Evaluation](evaluation.md).

## Quickstart

```bash
uv pip install -e .
echo "O livro do meu pai está na mesa." | pt2mirandese
```

```text
L lhibro de l miu pai stá na mesa.
```

## Pages

| Page | What you get there |
| :--- | :--- |
| [Quickstart](quickstart.md) | install, the command line, the three functions |
| [How it works](how-it-works.md) | the three layers, the steps of `translate` and the word lookup |
| [Articles and gender](articles-and-gender.md) | the article forms, the contractions, the gender rule and title case |
| [Evaluation](evaluation.md) | the gold sets, the scores and the commands that print them |
| [Sources and licence](sources.md) | the works and the data behind the rules and word lists |
| [Contributing](contributing.md) | add a rule, run the gold check, rebuild the word lists |
