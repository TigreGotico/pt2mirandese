"""Tags pass through; a line in capitals gives a line in capitals."""
import pytest

from pt2mirandese import translate


@pytest.mark.xfail(strict=True, reason="#40: a @handle passing through changes a gold row (@PastorChrisLive)")
def test_handle_and_capitals():
    assert translate("@utilizador ISTO É UM AVISO") == "@utilizador ESTO YE UN ABISO"


def test_tag_and_capitals():
    assert translate("#etiqueta ISTO É UM AVISO") == "#etiqueta ESTO YE UN ABISO"


@pytest.mark.parametrize("pt, mwl", [
    ("ISTO É UM AVISO", "ESTO YE UN ABISO"),
    ("A ÁGUA DO RIO", "L'AUGA DE L RIU"),
    ("OS MENINOS FORAM À ESCOLA", "LS NINOS FÚRUN A LA SCOLA"),
    ("O LOBO É GRANDE", "L LHOBO YE GRANDE"),
    ("NÃO HÁ PÃO", "NUN HAI PAN"),
])
def test_capitals_line(pt, mwl):
    assert translate(pt) == mwl
    assert translate(pt.lower()).upper() == mwl


@pytest.mark.parametrize("pt, mwl", [
    ("A CASA, 2 PORTAS E {nome}.", "LA CASA, 2 PUORTAS I {nome}."),
    ("VEJA #festa AGORA", "BEIA #festa AGORA"),
    ("Segue #etiqueta e #toiros2024 hoje.", "Segue #etiqueta i #toiros2024 hoije."),
    ("O lobo de #miranda come.", "L lhobo de #miranda come."),
    ("A casa de #o lobo", "La casa de #l lhobo"),
])
def test_token_unchanged(pt, mwl):
    assert translate(pt) == mwl
