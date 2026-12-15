"""Translate the gold files with an opus-mt model of TigreGotico on Hugging Face, and write OUT/<gold file> (id, hyp).
Decoding: beam 5, max_new_tokens 300, batch 16, inputs cut at 512 tokens, CPU. PREFIX goes before the source text.

    python scripts/opus_hyps.py TigreGotico/opus-mt-pt-mwl f9b1e74a003a6ef2cb8a46341d1ecf8b9602446f pt ">>mwl<< " gold bench/opus-mt-pt-mwl
    python scripts/opus_hyps.py TigreGotico/opus-mt-mwl-pt 90afb08509b653af3f1045967e1af906163cb45e mwl ">>por<< " gold bench/opus-mt-mwl-pt

It needs torch, transformers and sentencepiece, which are not dependencies of this package. It translates the six
sets of SETS in GOLD_DIR. The files in bench/ come from torch 2.15.0+cpu,
transformers 5.27.1 and Python 3.14."""
import csv, os, sys, torch, transformers
from transformers import MarianMTModel, MarianTokenizer
repo, rev, col, prefix, gold, out = sys.argv[1:7]
torch.set_num_threads(2)
tok = MarianTokenizer.from_pretrained(repo, revision=rev); m = MarianMTModel.from_pretrained(repo, revision=rev).eval()
print(repo, rev, "torch", torch.__version__, "transformers", transformers.__version__, flush=True)
os.makedirs(out, exist_ok=True)
SETS = ("convencao.tsv", "sendim_sentences.tsv", "sendim_vocab.tsv", "tatoeba.tsv", "wikimedia_dev.tsv", "wikimedia_test.tsv")
for name in SETS:
    rows = list(csv.DictReader(open(f"{gold}/{name}", encoding="utf-8", newline=""), delimiter="\t"))
    hyps = []
    for k in range(0, len(rows), 16):
        b = tok([prefix + r[col] for r in rows[k:k + 16]], return_tensors="pt", padding=True, truncation=True, max_length=512)
        with torch.no_grad():
            hyps += tok.batch_decode(m.generate(**b, num_beams=5, max_new_tokens=300), skip_special_tokens=True)
    with open(f"{out}/{name}", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["id", "hyp"]); w.writerows([r["id"], " ".join(h.split())] for r, h in zip(rows, hyps))
    print(name, "rows in", len(rows), "hyps out", len(hyps), flush=True)
print("HYPEND", flush=True)
