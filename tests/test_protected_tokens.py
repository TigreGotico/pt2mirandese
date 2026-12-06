"""Handles and tags pass through translate() unchanged, and the case of a word carries to its translation."""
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
