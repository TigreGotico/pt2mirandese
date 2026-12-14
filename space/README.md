---
title: Português para Mirandés
emoji: 🗣️
colorFrom: green
colorTo: yellow
sdk: static
app_file: index.html
pinned: false
license: apache-2.0
short_description: Portuguese and Mirandese translation, rules and neural
---

A rule-based translator from European Portuguese to Mirandese. The rules come from the *Convenção Ortográfica da
Língua Mirandesa* (1999). The word lists come from Mirandese Wikipedia, Wiktionary and the Lhenguabase, and are
CC-BY-SA 4.0.

A native speaker corrected some words and rules. No speaker has reviewed the rest of the output. The page runs the
Python package in the browser with Pyodide.

The page also offers two neural models that run in the browser with transformers.js, after a button press:
[TigreGotico/opus-mt-pt-mwl](https://huggingface.co/TigreGotico/opus-mt-pt-mwl) (Portuguese to Mirandese) and
[TigreGotico/opus-mt-mwl-pt](https://huggingface.co/TigreGotico/opus-mt-mwl-pt) (Mirandese to Portuguese).
The rule-based translator is the default. It translates in both directions: Portuguese to Mirandese, and Mirandese to Portuguese (`pt2mirandese.reverse`, from version 0.4.0a1).

Source code, rules, data and tests: [TigreGotico/pt2mirandese](https://github.com/TigreGotico/pt2mirandese).
