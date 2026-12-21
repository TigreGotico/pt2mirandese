"""to_portuguese reads the word lists in reverse. Expected Portuguese comes from the gold files and the Convenção tables."""
import pytest

from pt2mirandese import WORD
from pt2mirandese.reverse import MWL_TO_PT, to_portuguese, word_to_portuguese


@pytest.mark.parametrize("mwl, pt", [
    # gold/convencao.tsv R04, R05, R06 (Convenção p. 24 and 23)
    ("a la purmeira fila", "à primeira fila"),
    ("alhebantando pa l cielo ls uolhos", "levantando para o céu os olhos"),
    ("i bai-se culs filhos i la mulhier", "e vai-se com os filhos e a mulher"),
    # gold/tatoeba.tsv t5848034, t8406322, t5978206, t12578550, t12611476, t12611479
    ("Uolho por uolho, diente por diente.", "Olho por olho, dente por dente."),
    ("Pai nuosso, que stais ne l cielo.", "Pai nosso, que estais no céu."),
    ("Auga ye bida.", "Água é vida."),
    ("L'home chubiu las scaleiras", "O homem subiu as escadas"),
    ("Alguien eiqui sabe mirandés?", "Alguém aqui sabe mirandês?"),
    ("Esto stá screbido an mirandés.", "Isto está escrito em mirandês."),
])
def test_a_gold_row_comes_back_as_its_portuguese(mwl, pt):
    assert to_portuguese(mwl) == pt


@pytest.mark.parametrize("mwl, pt", [
    ("dun", "de um"), ("dua", "de uma"),  # data/article_after.tsv
    ("ne l", "no"), ("ne ls", "nos"), ("de l", "do"), ("de la", "da"), ("de ls", "dos"),  # data/closed.tsv, gold R07
    ("pa l", "para o"), ("pa la", "para a"), ("culs", "com os"),  # data/article_after.tsv
])
def test_a_contraction_splits_or_joins_as_the_tables_say(mwl, pt):
    assert to_portuguese(mwl) == pt


def test_an_elided_article_takes_its_gender_from_the_noun():
    # gold/convencao.tsv R01 and R02: l'auga is a água, l'alma is a alma.
    assert to_portuguese("l'auga") == "a água"
    assert to_portuguese("l'alma") == "a alma"
    assert to_portuguese("de l'home") == "do homem"
    assert to_portuguese("L'home") == "O homem"


def test_case_is_kept():
    assert to_portuguese("L miu pai") == "O meu pai"
    assert to_portuguese("L MIU PAI") == "O MEU PAI"


def test_a_url_and_a_slot_stay():
    assert to_portuguese("Ye http://appbooks.org/ {nome}") == "É http://appbooks.org/ {nome}"
    assert to_portuguese("L miu pai ye an https://exemplo.pt/l/miu.") == "O meu pai é em https://exemplo.pt/l/miu."


def test_a_name_inside_a_sentence_and_an_unknown_word_stay():
    assert to_portuguese("L miu pai ye Marie") == "O meu pai é Marie"
    assert to_portuguese("xyzzy") == "xyzzy"


def test_the_ending_con_is_cao():
    # Convenção p. 19: coraçon is coração. Neither word below is in a table, so the ending rule gives the form.
    assert to_portuguese("petiçon") == "petição"
    assert to_portuguese("petiçones") == "petições"


def test_a_sourced_table_wins_over_the_lexicon_count():
    # data/closed.tsv gives el > ele, and data/native.tsv gives gaiar > brincar.
    assert MWL_TO_PT["gaiar"] == "brincar"
    assert MWL_TO_PT["el"] == "ele"


def test_a_conjugated_verb_form_goes_back_to_its_stem():
    # data/native.tsv: brincar > gaiar, and the forward translator gives brincavam > gaiában.
    from pt2mirandese import translate
    assert translate("brincavam") == "gaiában"
    assert to_portuguese("gaiában") == "brincavam"


def test_lines_are_translated_one_by_one():
    assert to_portuguese("L miu pai\nLa mie mai") == "O meu pai\nA minha mãe"


@pytest.mark.parametrize("mwl, pt", [
    # gold/convencao.tsv R50: nun is não. data/closed.tsv reads num and não as nun, and em um as nun.
    ("Nun sei.", "Não sei."),
    ("You nun quiero.", "Eu não quero."),
    ("nun", "não"),
    # The forward translator leaves passado alone, so the stray lexicon row passada > passado does not apply.
    ("Passado l reinado.", "Passado o reinado."),
    ("passado", "passado"),
    # data/article_after.tsv: de um > dun.
    ("dun", "de um"),
    ("Dun home", "De um homem"),
])
def test_the_reading_is_one_that_the_forward_translator_gives_back(mwl, pt):
    assert to_portuguese(mwl) == pt


def test_the_tilde_spelling_of_ua_is_uma():
    # gold/convencao.tsv R03 (Convenção p. 19 and 24): ũa is uma. data/closed.tsv lists ua.
    assert to_portuguese("ũa casa") == "uma casa"
    assert to_portuguese("Ũa mulhier") == "Uma mulher"


def test_tilde_words_in_the_convencao_table_keep_their_reading():
    # gold/convencao.tsv: algũas is algumas, ningũas is nenhumas.
    assert to_portuguese("algũas") == "algumas"
    assert to_portuguese("ningũas") == "nenhumas"


@pytest.mark.parametrize("mwl, pt, table", [
    ("el", "ele", "closed"),  # data/closed.tsv
    ("gaiar", "brincar", "native"),  # data/native.tsv
    ("gaiában", "brincavam", "native"),  # a form of a data/native.tsv verb
    ("camino", "caminho", "convencao"),  # data/convencao.tsv
    ("acumpanhar", "acompanhar", "lexicon"),  # data/lexicon.tsv, by count
    ("dun", "de um", "article_after"),  # data/article_after.tsv: one word, two Portuguese words
    ("ũa", "uma", "closed"),  # Convenção p. 19: ũa is a spelling of ua
    ("petiçon", "petição", "suffix"),  # Convenção p. 19: coraçon is coração
    ("xyzzy", "xyzzy", None),
    ("Gaiar", "Brincar", "native"),
    ("AUGA", "ÁGUA", "convencao"),
])
def test_one_word_gives_its_portuguese_and_the_table(mwl, pt, table):
    assert word_to_portuguese(mwl) == (pt, table)


def test_one_word_has_no_two_word_form_or_elision():
    # to_portuguese joins "de l" to do and reads l' from the noun; one word reads alone.
    assert to_portuguese("de l") == "do"
    assert [word_to_portuguese(w)[0] for w in ("de", "l")] == ["de", "o"]


def test_each_word_of_the_map_reads_the_same_alone_in_to_portuguese():
    words = [m for m in MWL_TO_PT if WORD.fullmatch(m)]
    assert words
    assert [to_portuguese(m) for m in words] == [word_to_portuguese(m)[0] for m in words]
