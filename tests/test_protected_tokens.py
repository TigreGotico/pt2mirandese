"""Handles and tags pass through translate() unchanged, and the case of a word carries to its translation."""
import time

import pytest

from pt2mirandese import translate


@pytest.mark.parametrize("text", ["@utilizador", "#vida", "@maria_silva", "#vida_boa", "@joao.silva"])
def test_handle_unchanged(text):
    assert translate(text) == text


def test_handle_inside_text_keeps_handle_and_translates_the_rest():
    assert translate("O rei escreveu a @utilizador sobre #vida") == \
        translate("O rei escreveu a X sobre Y").replace("X", "@utilizador").replace("Y", "#vida")


def test_email_address_still_unchanged():
    assert translate("maria.silva@example.com") == "maria.silva@example.com"


def test_all_capitals_line_gives_all_capitals():
    assert translate("@utilizador ISTO É UM AVISO") == "@utilizador ESTO YE UN ABISO"


@pytest.mark.parametrize("text, expected", [
    ("É UM AVISO", "YE UN ABISO"),
    ("É um aviso", "Ye un abiso"),
    ("tEsTe", "teste"),
])
def test_case_follows_the_source_word(text, expected):
    assert translate(text) == expected


@pytest.mark.parametrize("text", [
    "192.168.0.1:8080/história",
    "192.168.0.1",
    "/home/ana/história.md",
    r"C:\Users\Ana\história.md",
])
def test_address_and_path_forms_unchanged(text):
    assert translate(text) == text


@pytest.mark.parametrize("text, expected", [
    ("Abre /home/ana/história.md e lê.", "Abre /home/ana/história.md i lé."),
    (r"Abre C:\Users\Ana\casa.txt e /home/ana/história.md", r"Abre C:\Users\Ana\casa.txt i /home/ana/história.md"),
    ("Vê 192.168.0.1:8080/história, depois.", "Bei 192.168.0.1:8080/história, depuis."),
    ("Vê 192.168.0.1.", "Bei 192.168.0.1."),
    (r"Vê C:\Users\Ana\casa.txt.", r"Bei C:\Users\Ana\casa.txt."),
])
def test_address_and_path_forms_in_a_sentence(text, expected):
    assert translate(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Escolhe a ou b e/ou c.", "Scolhe la ó b i/ó c."),
    ("Abre a casa e/ou o pão.", "Abre la casa i/ó l pan."),
    ("São 10/12/2024 às 10:30.", "Son 10/12/2024 a las 10:30."),
    ("Hora:10", "Hora:10"),
    ("Fica a nota:isto.", "Queda la nota:esto."),
    ("O Dr.Silva/Costa", "L Dr.Silba/Cuosta"),
    ("Sobre o 'e', indica o som /e/.", "Subre l 'i', andica l sonido /i/."),
])
def test_slash_colon_and_dot_words_are_not_frozen(text, expected):
    assert translate(text) == expected


def test_many_path_segments_translate_in_linear_time():
    start = time.perf_counter()
    translate("/a" * 20000)
    assert time.perf_counter() - start < 0.5


def test_path_with_a_hidden_folder_unchanged():
    assert translate("Abre /home/ana/.config/história.md.") == "Abre /home/ana/.config/história.md."


@pytest.mark.parametrize("text, expected", [
    ("TV", "TV"),
    ("A TV", "LA TV"),
    ("ONU", "ONU"),
    ("UM", "UN"),
    ("CASA", "CASA"),
])
def test_in_a_line_of_capitals_only_an_acronym_without_a_vowel_stays(text, expected):
    assert translate(text) == expected
