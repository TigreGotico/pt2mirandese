"""The optional word 3-gram model: Kneser-Ney values, the leak guard, and the default output."""
import csv
import hashlib
import math
import random
import sys
from pathlib import Path

import pytest

import pt2mirandese
from pt2mirandese import lm

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_lm

GOLD = ROOT / "gold"


def read(name):
    return list(csv.DictReader((GOLD / name).read_text(encoding="utf-8").splitlines(), delimiter="\t"))


# The toy corpus is the sentences "a b" and "a c". Each is padded as <s> <s> w1 w2 </s>, so the trigrams are
# (<s> <s> a) 2, (<s> a b) 1, (a b </s>) 1, (<s> a c) 1, (a c </s>) 1.
# Every discount is 0.5. Counts used below:
#   words: V = 4 (a, b, c, </s>); bigram types: 5, so P1(w) = (n1(w) - 0.5) / 5 + 0.5 * 4 / 5 / (4 + 1)
#   n1(a) = n1(b) = n1(c) = 1, n1(</s>) = 2     ->  P1(a) = P1(b) = P1(c) = 0.1 + 0.08 = 0.18, P1(</s>) = 0.3 + 0.08 = 0.38
#   P2(b|a): n2(a b) = 1, 2 bigram contexts a x, 2 types:  (1 - 0.5) / 2 + 0.5 * 2 / 2 * P1(b) = 0.25 + 0.09 = 0.34
#   P3(b|<s> a): c = 1 of 2, 2 types:                      (1 - 0.5) / 2 + 0.5 * 2 / 2 * P2(b|a) = 0.25 + 0.17 = 0.42
#   P2(</s>|b) = 0.5 + 0.5 * 1 * 0.38 = 0.69;  P3(</s>|a b) = 0.5 + 0.5 * 1 * 0.69 = 0.845
#   P2(a|<s>) = 0.5 + 0.5 * 0.18 = 0.59;       P3(a|<s> <s>) = (2 - 0.5) / 2 + 0.5 * 1 / 2 * 0.59 = 0.8975
#   an unseen word z:  P1(z) = 0.08, P2(z|a) = 0.5 * 2 / 2 * 0.08 = 0.04, P3(z|<s> a) = 0.5 * 2 / 2 * 0.04 = 0.02
#   an unseen context (b a): P3(c|b a) = P2(c|a) = (0 - 0.5 clipped to 0) / 2 + 0.5 * 2 / 2 * 0.18 + 0.25 = 0.34
@pytest.fixture
def toy():
    return lm.KneserNey(lm.count_trigrams([["a", "b"], ["a", "c"]]), discounts=(0.5, 0.5, 0.5))


def test_kneser_ney_values_of_the_toy_corpus(toy):
    assert toy.p1("b") == pytest.approx(0.18)
    assert toy.p1("</s>") == pytest.approx(0.38)
    assert toy.p2("a", "b") == pytest.approx(0.34)
    assert toy.p3("<s>", "a", "b") == pytest.approx(0.42)
    assert toy.p3("a", "b", "</s>") == pytest.approx(0.845)
    assert toy.p3("<s>", "<s>", "a") == pytest.approx(0.8975)
    assert toy.p3("<s>", "a", "z") == pytest.approx(0.02)
    assert toy.p3("b", "a", "c") == pytest.approx(0.34)


def test_the_probabilities_of_a_context_sum_to_one(toy):
    # The words of the model, the end mark and one unseen word that stands for the rest of the vocabulary.
    total = sum(toy.p3("<s>", "a", w) for w in ("a", "b", "c", "</s>", "z"))
    assert total == pytest.approx(1.0)


def test_the_log_probability_of_a_sentence_is_the_sum_over_its_words(toy):
    assert toy.logprob(["a", "b"]) == pytest.approx(math.log(0.8975 * 0.42 * 0.845))


def test_tokens_keep_an_elision_mark():
    assert lm.tokens("L’alma d'hoije, Ye 5 l-ha.") == ["l'", "alma", "d'", "hoije", "ye", "l-ha"]


# The guard.
def test_the_guard_drops_an_exact_a_shared_run_and_a_near_copy():
    gold = {"l miu pai bai a la scuola cada die de la semana", "casa grande de pedra antiga"}
    guard = build_lm.Guard(gold)
    assert guard.reason("l miu pai bai a la scuola cada die de la semana") == "exact"
    assert guard.reason("ye berdade que l miu pai bai a la scuola cada die") == "5-gram"
    assert guard.reason("casa grande de pedra antigas") == "jaccard"
    assert guard.reason("outra frase que nun se parece cun nanhua") is None


def test_the_jaccard_prefix_filter_finds_every_pair_a_full_scan_finds():
    rng = random.Random(7)
    words = ["la", "casa", "ye", "granda", "l", "miu", "pai", "bai", "scuola", "die", "outro", "puorta", "mui"]
    gold = {" ".join(rng.choices(words, k=rng.randint(3, 5))) for _ in range(300)}
    guard = build_lm.Guard(gold)
    guard.runs = set()
    for _ in range(300):
        s = " ".join(rng.choices(words, k=rng.randint(3, 5)))
        by_scan = any(len(t := build_lm.trigrams(s)) and len(t & guard.sets[g]) / len(t | guard.sets[g]) >= 0.8
                      for g in gold)
        assert (guard.reason(s) is not None) == by_scan, s


def gold_sentences():
    return build_lm.gold_sentences(GOLD)


def test_no_training_sentence_is_a_gold_sentence():
    # bench/lm_train_hashes.txt has the SHA-1 of each training sentence, in the form the guard compares.
    trained = set((ROOT / "bench" / "lm_train_hashes.txt").read_text().split())
    assert trained
    leaked = [g for g in gold_sentences() if hashlib.sha1(g.encode("utf-8")).hexdigest() in trained]
    assert leaked == []


def test_the_model_file_is_small_and_loads():
    path = ROOT / "pt2mirandese" / "data" / "lm.tsv.gz"
    assert path.stat().st_size < 5_000_000
    model = lm.model()
    assert model.score("el ye la casa") < 0


# The default output.
#: SHA-256 of the output lines of origin/dev for each file, from a checkout of dev before this change.
DEV_OUTPUT = {
    "convencao.tsv": "5826151bab25127d013026c842a79c41b70e7112cf7dcaf568cd9ed533601d43",
    "tatoeba.tsv": "2e94f0925978eefa1920d558482d84207a25f91f869ade5685f0207ee044608a",
    "wikimedia_dev.tsv": "5f27d623225c95c698775900b3e369b5106bc65470a4cb7929d72654105bfa25",
    "wikimedia_test.tsv": "f309c8cbc6516d0b5c9b8706e6e56891f1b3076244d60a941364336d5300b408",
    "wikimedia_train.tsv": "fda67fa9e5b09fbd1e4e52e37d54feedcc6faf139ad1f5466b20e1900e32c08c",
    "wikipedia_mined.tsv": "bb6b5a5f8f4f67da6e6a7d0ee8a0f6c712fcb1f3d93504b7d43763e56055537a",
    "wikipedia_backtranslated.tsv": "4495a0c0422489d6606510be7cecb122c691871c5980451e5b820a58f97ef657",
}


@pytest.mark.parametrize("name", [pytest.param(n, marks=pytest.mark.slow) if "wikipedia_" in n else n
                                  for n in DEV_OUTPUT])
def test_without_the_model_every_gold_row_translates_as_on_dev(name):
    h = hashlib.sha256()
    for r in read(name):
        h.update(pt2mirandese.translate(r["pt"], lm=False).encode("utf-8") + b"\n")
    assert h.hexdigest() == DEV_OUTPUT[name]


def test_the_model_is_off_by_default():
    assert pt2mirandese.translate("Ele disse que não.") == pt2mirandese.translate("Ele disse que não.", lm=False)


# The choice points. A model that has seen one form only picks it.
@pytest.fixture
def model_of(monkeypatch):
    def use(*sentences):
        monkeypatch.setattr(lm, "_MODEL", lm.KneserNey(lm.count_trigrams(lm.tokens(s) for s in sentences * 5)))
    return use


@pytest.mark.parametrize("sentences, pt, rule, picked", [
    (["el dixo que nun."], "Ele disse que não.", "El dixo que nó.", "El dixo que nun."),
    (["bou cun l miu pai."], "Vou com o meu pai.", "Bou cul miu pai.", "Bou cun l miu pai."),
    (["bou para l miu pai."], "Vou para o meu pai.", "Bou pa l miu pai.", "Bou para l miu pai."),
    (["eilha fui a lisboua."], "Ela foi a Lisboa.", "Eilha fui la Lisboua.", "Eilha fui a Lisboua."),
    (["gusto mui de ti."], "Gosto muito de ti.", "Gusto muito de ti.", "Gusto mui de ti."),
    (["bi la auga."], "Vi a água.", "Bi l'auga.", "Bi la auga."),
    (["falei al joão."], "Falei ao João.", "Falei a João.", "Falei al João."),
])
def test_the_model_picks_the_form_it_has_seen(model_of, sentences, pt, rule, picked):
    assert pt2mirandese.translate(pt) == rule
    model_of(*sentences)
    assert pt2mirandese.translate(pt, lm=True) == picked


def test_a_skipped_choice_point_is_not_rescored(model_of, monkeypatch):
    model_of("bi la auga.")
    assert pt2mirandese.translate("Vi a água.", lm=True) == "Bi la auga."
    calls = []
    monkeypatch.setattr(pt2mirandese, "_elide_choice", lambda text: calls.append(text) or text)
    assert pt2mirandese.translate("Vi a água.", lm=True, lm_skip=frozenset({"elision"})) == "Bi l'auga."
    assert calls == []
    assert pt2mirandese.translate("Vi a água.", lm=True, lm_skip=frozenset({"elision", "article"})) == "Bi l'auga."


def test_the_model_path_comes_from_the_environment(tmp_path, monkeypatch):
    path = tmp_path / "x.tsv.gz"
    lm.write(lm.count_trigrams([["a", "b"]]), path)
    monkeypatch.setattr(lm, "_MODEL", None)
    monkeypatch.setenv("PT2MWL_LM_PATH", str(path))
    assert lm.model().c3 == {("<s>", "<s>", "a"): 1, ("<s>", "a", "b"): 1, ("a", "b", "</s>"): 1}
