# AGENTS.md

pt2mirandese translates European Portuguese into Mirandese with hand-written rules and word lists. It has no runtime dependencies.

## Map

| Path | Content |
| :--- | :--- |
| `pt2mirandese/__init__.py` | `translate`, `word`, `rules` and the `pt2mirandese` command |
| `pt2mirandese/reverse.py` | `to_portuguese` and `word_to_portuguese` |
| `pt2mirandese/data/` | word lists and tables |
| `gold/` | parallel data, described in `gold/README.md` |
| `scripts/` | list builders, the evaluation script and the citation check |
| `rules/` | citation ledger of the Convenção rules |
| `bench/` | evaluation result files and system outputs |
| `space/` | source of the browser demo |
| `docs/` | user documentation, reading order in `docs/index.md` |

## Setup and tests

```bash
uv venv
uv pip install -e . pytest sacrebleu
.venv/bin/python -m pytest -q
```

## Rules that tests enforce

- `pt2mirandese/data/lexicon.sources` holds the sha256 of `pt2mirandese/__init__.py`. After an edit, rebuild the word lists (`docs/contributing.md`).
- Each row in `gold/passing.txt` must continue to pass.
- The result file `bench/results.json` backs the score tables in `docs/evaluation.md`.

Every rule cites its source: a page of the Convenção Ortográfica da Língua Mirandesa, a corpus count or another work. Never edit `pt2mirandese/version.py`.
