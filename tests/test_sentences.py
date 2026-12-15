"""Rules that need the words around a word: articles and contractions, the preposition a, elision, enclitics and
the object pronoun nos. Each expected form is printed in the Convenção (PDF page) or counted in the corpus."""
import pytest

from pt2mirandese import translate, word


@pytest.mark.parametrize("pt, mwl", [
    ("o livro", "l lhibro"),                    # article l, p. 23
    ("a alma", "l'alma"),                      # la > l' before a vowel, p. 21
    ("ao rei", "al rei"),                      # a + o > al, p. 24
    ("à porta", "a la puorta"),                # a + a stays apart, p. 24
    ("do rei", "de l rei"),                    # p. 24
    ("com os filhos", "culs filhos"),          # p. 25
    ("para o céu", "pa l cielo"),              # p. 25
    ("numa casa", "nua casa"),                 # p. 25, nũa written without the tilde
    ("de uma casa", "dua casa"),               # de um > dun, p. 25
])
def test_articles_and_contractions(pt, mwl):
    assert translate(pt) == mwl


def test_a_is_a_preposition_before_an_infinitive_and_an_article_before_a_noun():
    # Corpus: the preposition a before an infinitive 411 times; la before a noun.
    assert translate("começou a escrever a obra") == "ampeçou a screbir l'obra"


def test_a_before_a_numeral_is_a_preposition():
    assert translate("a 3 de maio") == "a 3 de maio"


def test_one_letter_abbreviations_stay():
    assert translate("no século V a.C.") == "ne l seclo V a.C."


def test_de_and_que_elide_before_a_lowercase_vowel_only():
    # Corpus: d' 629 against de 64 before a lowercase vowel; de 599 against d' 6 before a capital.
    assert translate("o nome de outro") == "l nome d'outro"
    assert translate("o rei de Espanha") == "l rei de Spanha"


def test_no_elision_before_an_accented_vowel():
    # Corpus, mwl side of gold/*.tsv: la, l, de 4,428 against l', d' 30 before an accented vowel.
    assert translate("a época") == "la época"
    assert translate("o único") == "l único"


def test_enclitic_pronouns_stay_after_the_hyphen():
    # p. 22: dá-me-lo; the indirect and the direct pronoun stay apart.
    assert translate("dá-mo") == "dá-me-lo"


def test_nos_before_the_verb_is_the_object_pronoun():
    # p. 25: mos in the pronoun table, fai-mos; Tatoeba 8406327: nun mos déixedes.
    assert translate("não nos deixes") == "nun mos deixes"


def test_nos_before_a_plural_noun_is_the_contraction():
    assert translate("já nos anos 80") == "yá ne ls anhos 80"


def test_a_before_a_feminine_possessive_is_the_article():
    # Corpus: la sue 195, a sue 0.
    assert translate("A sua obra") == "La sue obra"


def test_an_enclitic_does_not_elide_before_a_vowel():
    assert translate("comprá-la e") == "cumprá-la i"


def test_a_verb_before_lo_or_la_is_an_infinitive():
    # p. 20: perdé-lo; corpus: vê > bé 7 times.
    assert translate("quero vê-la") == "quiero bé-la"


def test_no_lo_is_mos_lo():
    # p. 26: mos-lo.
    assert translate("dá-no-lo") == "dá-mos-lo"


def test_sentence_final_e_is_a_verb():
    assert translate("assim é.") == "assi ye."


def test_addresses_and_acronyms_stay():
    assert translate("a TV e exemplo.pt/vida") == "la TV i exemplo.pt/vida"
    assert translate("escreva para eu@vida.pt") == "scriba para eu@vida.pt"


def test_all_caps_text_stays_in_capitals():
    assert translate("O LIVRO DO REI") == "L LHIBRO DE L REI"


def test_case_and_template_slots_are_kept():
    assert translate("O {name} vive em Lisboa.") == "L {name} bibe an Lisboua."


@pytest.mark.parametrize("pt, mwl", [
    ("vai a Santa Tecla", "bai a Santa Tecla"),               # a name, not tecla (boton)
    ("Santa Tecla é bonita", "Santa Tecla ye guapa"),
    ("Santo Agostinho", "Santo Agostico"),                  # a spelling of the name stays
])
def test_word_after_a_saint_is_a_name(pt, mwl):
    assert translate(pt) == mwl


def test_common_noun_is_still_translated():
    assert translate("Tecla") == "Boton"
    assert translate("A tecla está partida.") == "La boton stá partida."
    assert translate("Lisboa é bonita") == "Lisboua ye guapa"


def test_each_line_is_translated_on_its_own():
    assert translate("o livro\na casa") == "l lhibro\nla casa"


@pytest.mark.parametrize("pt, mwl", [
    ("lua", "lhuna"), ("livro", "lhibro"), ("livros", "lhibros"), ("lado", "lhado"), ("lugar", "lhugar"),
    ("leite", "lheite"), ("levar", "lhebar"), ("levou", "lhebou"), ("lembrar", "lhembrar"),
])
def test_traditional_words_take_lh(pt, mwl):
    # Convenção p. 15: initial l before a vowel is lh- in the traditional vocabulary (lhuna, lhibro, lhado).
    assert word(pt) == mwl


@pytest.mark.parametrize("pt, mwl", [("lógica", "lógica"), ("liberalismo", "liberalismo"), ("laboratório", "laboratório")])
def test_neologisms_keep_l(pt, mwl):
    # Convenção p. 15: l- stays in neologisms and loanwords.
    assert word(pt) == mwl


def test_personal_names_keep_v():
    # Convenção p. 17: proper names keep an official V (Virgílio). Place names in the word list keep their form.
    assert translate("Falei com o Virgílio e a Vera.") == "Falei cun Virgílio i la Vera."
    assert translate("Vamos a Vimioso.").startswith("Bamos")


def test_convencao_words_win_over_the_corpus():
    # A word the Convenção prints is the preferred form; the corpus writes scuola 593 times, dixe, eirie, canhona.
    assert [word(w) for w in ("escola", "disse", "iria", "depressa", "ovelha", "diferença")] == [
        "scola", "dixo", "irie", "depriessa", "oubeilha", "defrência"]


def test_a_convencao_gloss_does_not_take_the_other_sense():
    # The Convenção cites beran, they will see, and sala, that he leave; verão and saia are mostly summer and skirt.
    assert word("verão") != "beran"
    assert word("saia") != "sala"


def test_a_noun_in_ar_does_not_make_every_short_word_lh():
    # lhar (lar) is a noun; read as a verb, its stem lh- turned la, le and las into lha, lhe and lhas.
    assert translate("Ouviu a ópera La Traviata e Les Misérables.") == "Oubiu la ópera La Traviata i Les Misérables."


def test_native_speaker_corrections():
    # A native speaker's corrections win over every other source.
    assert [word(w) for w in ("enquanto", "bolo", "voo", "pó")] == ["mentes", "bolho", "bolo", "polbo"]
    assert [word(w) for w in ("brincar", "brincavam", "brinquei", "brincou", "quebrar", "quebrou")] == [
        "gaiar", "gaiában", "gaiei", "gaiou", "scachar", "scachou"]
    assert translate("As crianças brincavam na rua.").split()[2] == "gaiában"


def test_a_personal_name_takes_no_article():
    # After cun a name takes no article. As a subject it keeps the article (Isogloss 12(1)/8 p. 12). Places keep theirs.
    assert translate("Falei com o Virgílio.") == "Falei cun Virgílio."
    assert translate("O João foi à casa da Maria.").startswith("L João fui")
    assert translate("O João foi à casa da Maria.") == "L João fui a la casa de la Marie."
    assert "de la Ouropa" in translate("Ele gosta da Europa.")


def test_mui_goes_before_an_adjective_or_adverb_and_muito_elsewhere():
    # A native speaker: mui before adjectives and adverbs (mui grande, el bai mui debrebe), muito for the rest,
    # mainly nouns (Fai muitos dies).
    assert translate("É muito grande.") == "Ye mui grande."
    assert translate("Gosto muito de ti.").split()[1] == "muito"
    assert translate("Ele trabalha muito.") == "El trabalha muito."
    assert translate("Há muito tempo que não chove.").split()[1] == "muito"
    assert translate("Faz muito frio.").split()[1] == "muito"
    assert translate("Tive muito sucesso.").split()[1] == "muito"
    assert translate("É muito mais fácil.").split()[1] == "mui"


def test_nao_without_a_verb_is_no():
    # A native speaker: nó against nun, as mui against muito. The corpus writes nó before a pause: que nó.
    assert translate("Ele disse que não.") == "El dixo que nó."
    assert translate("Não, obrigado.").split()[0] == "Nó,"
    assert translate("Não sei.") == "Nun sei."


def test_ali_is_eilhi():
    # Convenção p. 29-30 allows alhi, eilhi and eili; the corpus writes eilhi 171 times and alhi never.
    assert translate("Ele mora ali.") == "El mora eilhi."


def test_a_given_name_follows_the_corpus_spelling():
    # The corpus adapts Constantino (Custantino 79 times) and keeps João (387 times against Joon once).
    assert translate("Falei com o João e o Constantino.") == "Falei cun João i l Custantino."


def test_a_before_a_masculine_name_is_the_preposition():
    assert translate("Escreveu a Marco Aurélio.") == "Screbiu a Marco Aurélio."
    assert translate("Vi a Ana.") == "Bi la Ana."


def test_a_verb_with_another_stem_keeps_it_in_every_form():
    # The word list gives ficar > quedar and continuar > cuntinar; the corpus writes quedórun 119 times and ficórun
    # never.
    assert word("ficaram") == "quedórun"
    assert word("continuaram") == "cuntinórun"
    assert word("estabeleceram") == "stablecírun"



# The article follows the ending of the Mirandese noun, as in Spanish and Asturian. Vasconcelos, Estudos de Philologia
# Mirandesa II: defender la tierra, comiu l caldo todo.
@pytest.mark.parametrize("pt, mwl", [("o solo é bom", "la tierra ye buono"),
                                     ("os solos", "las tierras"),
                                     ("O solo", "La tierra"),
                                     ("a criança", "l nino"),
                                     ("as crianças", "ls ninos"),
                                     ("o caldo", "l caldo")])
def test_the_article_follows_the_gender_of_the_mirandese_noun(pt, mwl):
    assert translate(pt) == mwl


# A native speaker gives the gender of nouns whose ending does not show it: La fin, L'árble.
@pytest.mark.parametrize("pt, mwl", [("O fim", "La fin"), ("os fins", "las fines"), ("a árvore grande", "l'arble grande"),
                                     ("as árvores", "ls arbles"), ("O nariz", "Las narizes"),
                                     ("os narizes", "las narizes"), ("nariz", "nariç"),
                                     ("O calor", "La calor"), ("os calores", "las calores"), ("A cor", "L quelor"),
                                     ("as cores", "ls quelores"), ("A dor", "L delor")])
def test_a_listed_noun_takes_its_gender(pt, mwl):
    assert translate(pt) == mwl


# A contraction that ends in the article follows the noun too.
@pytest.mark.parametrize("pt, mwl", [("do calor", "de la calor"), ("no nariz", "nas narizes"), ("pela cor", "pul quelor"),
                                     ("da criança", "de l nino"), ("do solo", "de la tierra"), ("com o calor", "cula calor"),
                                     ("do dia", "de l die"), ("ao fim", "a la fin"), ("ao solo", "a la tierra"),
                                     ("aos solos", "a las tierras"), ("à dor", "al delor"), ("às dores", "als delores")])
def test_a_contraction_follows_the_gender_of_the_noun(pt, mwl):
    assert translate(pt) == mwl


# Issue #16: a heading capitalises every word, so a common noun that is also a given name keeps its article.
@pytest.mark.parametrize("pt, mwl", [("À Dor", "Al Delor"), ("falei com a Maria", "falei cun Marie"), ("à Maria", "a Marie")])
def test_a_common_noun_in_title_case_keeps_its_article(pt, mwl):
    assert translate(pt) == mwl


def test_a_before_a_proper_name_is_a_preposition():
    # Convenção p. 24: a contracts only with the masculine article (al, als); with the feminine it stays apart.
    # Vasconcellos 1901, vol. 2 p. 334: «Se fures a Miranda», a before a place name after a motion verb.
    out = translate("vou a Lisboa")
    assert out.startswith("bou a ")
    assert " la " not in out


@pytest.mark.parametrize("pt, mirandese", [
    ("Eles foram a Lisboa ver o mar", "Eilhes fúrun a Lisboua ber l mar"),
    ("foram a Lisboa ver", "fúrun a Lisboua ber"),
    ("Fomos a Lisboa e a Porto", "Fumos a Lisboua i a Porto"),
])
def test_a_before_a_place_stays_a_when_words_follow(pt, mirandese):
    # Convenção p. 24 and Vasconcellos 1901, vol. 2 p. 334 («Se fures a Miranda»): a place after a verb of motion
    # takes the preposition a. Inference, no source: the Portuguese has no article here, so a stays a preposition
    # before a purpose infinitive and in a second place after e.
    assert translate(pt) == mirandese


@pytest.mark.parametrize("pt, mirandese", [
    ("Foram a Lisboa e a Madrid", "Fúrun a Lisboua i a Madrid"),
    ("Foram a Lisboa e a Bruxelas", "Fúrun a Lisboua i a Bruxelas"),
    ("foram a Lisboa ver o mar e a Porto", "fúrun a Lisboua ber l mar i a Porto"),
    ("Foram a Lisboa ver o mar ou a Porto", "Fúrun a Lisboua ber l mar ó a Porto"),
    ("Foram a Lisboa e a São Paulo", "Fúrun a Lisboua i a São Paulo"),
    ("Foram a Lisboa e a Nova Iorque", "Fúrun a Lisboua i a Nuoba Iorque"),
    ("Fomos a Lisboa ou a Rio de Janeiro", "Fumos a Lisboua ó a Riu de Janeiro"),
    ("Foram a Lisboa e a Nova Iorque.", "Fúrun a Lisboua i a Nuoba Iorque."),
    ("Foram a Lisboa e a Porto ver o mar", "Fúrun a Lisboua i a Porto ber l mar"),
    ("Foram a Lisboa e a Porto ver", "Fúrun a Lisboua i a Porto ber"),
    ("Fomos a Lisboa e a Braga ontem", "Fumos a Lisboua i a Braga onte"),
    ("Fomos a Lisboa e a Braga, chegou.", "Fumos a Lisboua i a Braga, chegou."),
    ("Fomos a Lisboa e a Braga; chegou", "Fumos a Lisboua i a Braga; chegou"),
])
def test_a_second_place_after_e_keeps_a(pt, mirandese):
    # Convenção p. 24 and Vasconcellos 1901, vol. 2 p. 334: a before a place after a verb of motion. Inference, no
    # source: a capital in the place list, and a second place after a purpose infinitive phrase, repeat that a.
    assert translate(pt) == mirandese


@pytest.mark.parametrize("pt, mirandese", [
    ("Fomos a Lisboa e a Braga chegou.", "Fumos a Lisboua i la Braga chegou."),
    ("Fomos a Lisboa e a Santa Maria chegou.", "Fumos a Lisboua i la Santa Marie chegou."),
    ("Fomos a Lisboa e a Santa Maria Madalena chegou.", "Fumos a Lisboua i la Santa Marie Madalena chegou."),
    ("Fomos a Lisboa e a Braga chegaram cedo", "Fumos a Lisboua i la Braga chegórun cedo"),
])
def test_a_second_name_before_a_finite_verb_is_a_subject(pt, mirandese):
    # Inference, no source: a finite verb after the name shows a subject, as in Ela foi a Lisboa e a Joana ficou.
    assert translate(pt) == mirandese


@pytest.mark.parametrize("pt, mirandese", [
    ("Vi a Lisboa e a Porto", "Bi la Lisboua i la Porto"),
    ("Fomos a Lisboa e a Maria", "Fumos a Lisboua i la Marie"),
    ("Ela foi a Lisboa e a Joana ficou", "Eilha fui a Lisboua i la Joana quedou"),
    ("A Lisboa vai crescer", "La Lisboua bai crecer"),
    ("Vi a Lisboa e a São Paulo", "Bi la Lisboua i la São Paulo"),
    ("Foram a Lisboa. Vi a Nova Iorque e a São Paulo", "Fúrun a Lisboua. Bi la Nuoba Iorque i la São Paulo"),
    ("Fomos a Lisboa e a Maria José", "Fumos a Lisboua i la Marie José"),
    ("Fomos a Lisboa e a Madeira", "Fumos a Lisboua i la Madeira"),   # RTP Ensina: «als Açores i a la Madeira»
    ("Foram a Lisboa. Vi a Lisboa e a Porto", "Fúrun a Lisboua. Bi la Lisboua i la Porto"),
    ("Foram a Lisboa; amo a Braga e a Porto", "Fúrun a Lisboua; amo la Braga i la Porto"),
    ("Foram a Lisboa porque amam a Lisboa e a Porto", "Fúrun a Lisboua porque aman la Lisboua i la Porto"),
    ("Foi a Lisboa. Comer a Braga e a Porto", "Fui a Lisboua. Comer la Braga i la Porto"),
    ("Foram a Lisboa, ver o mar e a Porto", "Fúrun a Lisboua, ber l mar i la Porto"),
])
def test_a_second_name_keeps_the_article_without_a_motion_place(pt, mirandese):
    assert translate(pt) == mirandese


def test_a_before_a_capital_at_the_start_of_a_sentence_stays_an_article():
    assert translate("A Lisboa é grande.").startswith("La ")


def test_a_contracted_with_the_article_stays_after_a_motion_verb():
    # RTP Ensina: «que mos lhebórun als Açores i a la Madeira».
    assert " a la " in translate("foram à China")
    assert translate("foram à Madeira").endswith("a la Madeira")
    assert translate("foram aos Açores").startswith("fúrun als ")


@pytest.mark.parametrize("pt, start", [
    ("foi a Primeira Guerra Mundial", "fui la Purmeira"),               # gold m20015: foi is also ser
    ("Foi a Chefe de Relações Internacionais", "Fui la Xefe"),          # gold w07285
    ("foi a Carolina quem ganhou", "fui la Carolina"),
    ("voltou a Assembleia a reunir", "boltou la "),           # a noun subject, not a place
    ("voltou a Assembleia reunir", "boltou la "),
])
def test_a_stays_the_article_when_the_name_is_not_a_place(pt, start):
    assert translate(pt).startswith(start)


# #39: the forms ir shares with ser read as motion only when the whole name is in data/places.txt.
@pytest.mark.parametrize("pt, mwl", [
    ("foram a Lisboa", "fúrun a Lisboua"),
    ("foi a Lisboa", "fui a Lisboua"),
    ("fomos a Rio de Janeiro.", "fumos a Riu de Janeiro."),
    ("Galileu foi a Roma para apresentar", "Galileu fui a Roma para apersentar"),
    ("foi a Rússia, em 1889", "fui la Rússia, an 1889"),
    ("foram a França e a Inglaterra", "fúrun la Fráncia i la Anglaterra"),
    ("foi a Portugal em 1934", "fui la Pertual an 1934"),   # a country after foi reads as ser
    ("vou a Portugal", "bou a Pertual"),
    ("A pior derrota foi a Vitória.", "La pior derrota fui la Bitória."),
    ("O prémio foi a Esperança.", "L prémio fui la Sperança."),
    ("O prémio foi a Glória.", "L prémio fui la Glória."),
    ("A capital foi a Luz.", "La capital fui la Lhuç."),
    ("Foi a Paris de comboio.", "Fui a Paris de camboio."),
    ("foram a Primeira Guerra Mundial", "fúrun la Purmeira Guerra Mundial"),
    ("vai a Santa Eulália falar", "bai la Santa Eulália falar"),   # saint name, not in the place list
    ("vai a Santa Teresa falar", "bai a Santa Teresa falar"),   # Santa Teresa is in the place list
    ("Foram a São Paulo ver o mar", "Fúrun a São Paulo ber l mar"),   # saint name, in the place list
    ("Foram a São Francisco ver o mar.", "Fúrun a São Francisco ber l mar."),
    ("Foram a São Paulo, ver o mar", "Fúrun a São Paulo, ber l mar"),
    ("Foram a São Paulo que viram o mar", "Fúrun la São Paulo que bíran l mar"),
    ("Foram a São Paulo porque queriam ver o mar", "Fúrun a São Paulo porque querien ber l mar"),
    ("vai a Santa Tecla", "bai a Santa Tecla"),
    ("chegou a Nova Rainha.", "chegou la Nuoba Reina."),   # not in the place list
    ("chegou a Nova Iorque.", "chegou a Nuoba Iorque."),   # in the place list
])
def test_a_place_needs_the_place_list(pt, mwl):
    assert translate(pt) == mwl


@pytest.mark.xfail(strict=True, reason="#39: Formosa is class city, so a after foi stays a preposition")
def test_a_word_name_that_is_also_a_city_keeps_the_article():
    assert translate("O vencedor foi a Formosa.") == "L bencedor fui la Formosa."


def test_a_stays_the_article_before_a_name_of_several_words_and_an_infinitive():
    assert translate("voltou a Câmara Municipal a decidir").startswith("boltou la Cámara Municipal")


@pytest.mark.parametrize("pt, out", [
    ("chegou a Maria José", "chegou la Marie José"),
    ("vai a Ana Maria", "bai la Ana Marie"),
    ("voltou a Maria José a cantar", "boltou la Marie José a cantar"),
    ("voltou a Ana Maria.", "boltou la Ana Marie."),
    ("chegou a Maria Silva ontem", "chegou la Marie Silba onte"),
    ("chegou a Ana Rita e o Pedro", "chegou la Ana Rita i l Pedro"),
])
def test_a_subject_name_of_several_words_keeps_its_article(pt, out):
    assert translate(pt) == out


@pytest.mark.parametrize("pt, out", [
    ("vou a Rio de Janeiro amanhã", "bou a Riu de Janeiro manhana"),
    ("chegou a Nova Iorque.", "chegou a Nuoba Iorque."),
])
def test_a_stays_the_preposition_before_a_place_of_several_words(pt, out):
    assert translate(pt) == out


# Issue #39. Subject: the article stays, Guedes de Oliveira & Fernández Rei, Isogloss 12(1)/8 (2026) p. 12, «se la Marie
# chegou depois de bós». Object of a verb of giving or saying: bare a, Vasconcellos 1901 II p. 41, «cumprei a Antonho
# Grigúiro la caſa».
@pytest.mark.parametrize("pt, mwl", [
    ("chegou a Maria.", "chegou la Marie."),
    ("A Maria chegou.", "La Marie chegou."),
    ("foi a Maria quem ganhou", "fui la Marie quien ganhou"),
    ("chegou o João", "chegou l João"),
    ("chegou a Beatriz", "chegou la Beatriz"),
    ("Disse que a Maria chegou", "Dixo que la Marie chegou"),
    ("Disse-lhe a Maria", "Dixo-le la Marie"),
    ("Levou a Maria a casa", "Lhebou la Marie la casa"),
    ("deixou a Maria sair", "deixou la Marie salir"),
    ("Deixou a Ana em casa", "Deixou la Ana an casa"),
    ("casa da Maria", "casa de la Marie"),
    ("filho do João", "filho de l João"),
])
def test_a_name_as_a_subject_keeps_its_article(pt, mwl):
    assert translate(pt) == mwl


@pytest.mark.parametrize("pt, mwl", [
    ("Dei a Maria o livro.", "Dei a Marie l lhibro."),
    ("Dei o livro a Maria", "Dei l lhibro a Marie"),
    ("Escrevi a Ana.", "Screbi a Ana."),
    ("Disse a Maria que sim", "Dixo a Marie que si"),
    ("Pediu a Maria", "Pediu a Marie"),
    ("Ensinei a Ana", "Ansinei a Ana"),
    ("Paguei a Maria", "Paguei a Marie"),
])
def test_a_name_after_a_verb_of_giving_or_saying_takes_a_bare_a(pt, mwl):
    assert translate(pt) == mwl


# Issue #39: after a verb of motion a name that opens like a place keeps the bare preposition, Vasconcellos II p. 334.
@pytest.mark.parametrize("pt, mwl", [("vai a Santa Tecla", "bai a Santa Tecla"), ("Vou a Santa Maria", "Bou a Santa Marie")])
def test_a_place_that_opens_with_a_saint_keeps_the_bare_a(pt, mwl):
    assert translate(pt) == mwl


@pytest.mark.xfail(strict=True, reason="#39: deixar takes a direct or an indirect object, and the verb alone cannot tell")
def test_a_name_after_deixar_as_an_indirect_object_takes_a_bare_a():
    assert translate("Deixou a Átila o reino") == "Deixou a Átila l reino"


def test_apos_is_the_preposition_apuis():
    # Convenção p. 24 lists apuis among the essential prepositions.
    out = translate("Após a guerra, voltou.")
    assert "apuis" in out.lower()
    assert "passado" not in out


@pytest.mark.parametrize("pt, mwl", [
    ("A lenha está seca.", "La lheinha stá seca."),                 # Vasconcellos 1900 §166; Ferreira 2004 p. 28
    ("Os anticorpos estão no sangue.", "Ls anticuorpos stan ne l sangre."),  # La Fala Screbida (2024)
    ("O sapatinho é pequenino.", "L çapatico ye pequeinho."),       # La Fala Screbida (2024); Vasconcellos p. 332
    ("Os sapatinhos estão secos.", "Ls çapaticos stan secos."),
])
def test_sourced_words(pt, mwl):
    assert translate(pt) == mwl


@pytest.mark.parametrize("pt, mwl", [
    # The article takes the gender of a Mirandese noun with a sourced gender when the Portuguese noun shows none.
    # la carreira, the bus: La Fala Screbida (ALCM 2024), alcm2024_la_fala_screbida_aemd.html, La spalda, "I toca, la
    # carreira a çpejar garotos a bozear"; t2s_frolesmirandesas_cuontas-andrento-outras-cuontas-modos.html, "la
    # carreira apuis de çcarregar bagaiges i passageiros ne l Porto"; Sendim grammar, preguntas.md l. 352.
    ("Perdi o ônibus.", "Perdi la carreira."),
    ("Perdi o autocarro.", "Perdi la carreira."),                         # guard: the -o ending already decides
    ("Vi o ônibus espacial.", "Bi l carreira spacial."),                  # l baibén in the corpus: stays masculine
])
def test_article_follows_the_sourced_mirandese_noun_gender(pt, mwl):
    assert translate(pt) == mwl


@pytest.mark.parametrize("pt, mwl", [
    # The plural, the indefinite article and the demonstratives follow the sourced noun gender too. Sources in
    # Papers/Languages/Iberian/Mirandese/: la carreira (the bus) is feminine in the two texts cited above; las carreiras,
    # sendim_gramatica/preguntas.md l. 352; the indefinite article, un uns / ua uas, sendim_gramatica/artigo.md
    # l. 289-291; este estes / esta estas, sendim_gramatica/pornomes.md l. 501-502, and "esta panadeira", abc.md l. 580.
    ("Perdi os ônibus.", "Perdi las carreiras."),                         # ônibus is also the Portuguese plural
    ("Perdi um ônibus.", "Perdi ua carreira."),
    ("Perdi uns ônibus.", "Perdi uas carreiras."),
    ("Perdi este ônibus.", "Perdi esta carreira."),
    ("Perdi estes ônibus.", "Perdi estas carreiras."),
    ("Perdi um autocarro.", "Perdi ua carreira."),                        # the -o ending decides the Portuguese gender
    ("Perdi o livro.", "Perdi l lhibro."),                                # guard: the gender does not change
    ("Vi um ônibus espacial.", "Bi un carreira spacial."),                # l baibén in the corpus: stays masculine
    ("Vi um Ônibus.", "Bi un Carreira."),                                 # guard: a name stays masculine
])
def test_determiners_follow_the_sourced_mirandese_noun_gender(pt, mwl):
    assert translate(pt) == mwl


@pytest.mark.parametrize("pt, mwl", [
    ("Dei àquele homem.", "Dei a aquel home."),
    ("àquela casa", "a aqueilha casa"),
    ("àqueles homens", "a aqueilhes homes"),
    ("àquelas casas", "a aqueilhas casas"),
    ("Chegou àquilo.", "Chegou a aquilho."),
])
def test_a_plus_demonstrative_stays_apart(pt, mwl):
    # Vasconcellos, Estudos II (1901), note to v. 185, printed p. 307: "Como em mirandês não se faz crase de a + a
    # (vid. Grammatica, § 38), o ms. tem a quel = a (a)quel"; Philologia I (1900) §38, printed p. 210.
    # Sendim grammar, preguntas: "solo stou a respunder a aqueilhes casos de que falei arriba". Pornomes 3.1-3.3:
    # only de and an/ne fuse with a demonstrative (daquel, naquel). The singular and neuter spellings follow the
    # attested plural pattern.
    assert translate(pt) == mwl


@pytest.mark.parametrize("pt, mwl", [
    ("Dá razão àquilo que dizes.", "Dá rezon al que dizes."),
    ("Àquilo que disse não respondeu.", "Al que dixo nun respundiu."),
])
def test_aquilo_que_is_al_que(pt, mwl):
    # Sendim grammar, preguntas: "dá toda la rezon al que dizes", "Algo aparecido al que se passou"; La Fala
    # Screbida (ALCM 2024): "cun bós i al que calhaba"; Convenção p. 24: a + l > al.
    assert translate(pt) == mwl


def test_ate_stays_ate_for_until_and_even():
    # Convenção p. 24 lists até/ anté. La Fala Screbida: até 16, anté 5; Sendim, Preguntas: até 34, anté 1.
    assert translate("Fui até Lisboa.") == "Fui até Lisboua."
    assert translate("Ele ficou até tarde.") == "El quedou até tarde."
    assert translate("Até o presidente veio.") == "Até l persidente bieno."


@pytest.mark.parametrize("pt, mwl", [
    ("Fui àquele sítio.", "Fui a aquel sítio."),
    ("Fui àquela casa.", "Fui a aqueilha casa."),
    ("Dei àqueles homens.", "Dei a aqueilhes homes."),
    ("Dei àquelas mulheres.", "Dei a aqueilhas mulhieres."),
])
def test_a_stays_apart_from_a_demonstrative(pt, mwl):
    # Convenção 1999 p. 24: «a preposição a contrai-se apenas com o artigo masculino»; p. 27 lists
    # aquel, aqueilha, aqueilhes, aqueilhas. Vasconcellos 1901 vol. II p. 307: «em mirandês não se
    # faz crase de a + a».
    assert translate(pt) == mwl
