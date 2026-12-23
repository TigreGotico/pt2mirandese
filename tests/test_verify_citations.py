"""scripts/verify_citations.py checks every row of rules/citations.tsv."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
SCRIPT = ROOT / "scripts" / "verify_citations.py"
HEADER = "id\trule\tclass\tsource\tsection\tpdf_page\tquote\tpt\tmwl\tpt_basis\tin_wiktionary\n"


def run(tmp_path, rows):
    text = tmp_path / "text.txt"
    text.write_text("=== PDF page 17 ===\nO  som  [v]  não  existe  em  mirandês.\n=== PDF page 18 ===\nnada\n", encoding="utf-8")
    tsv = tmp_path / "citations.tsv"
    tsv.write_text(HEADER + "".join(rows), encoding="utf-8")
    return subprocess.run([sys.executable, str(SCRIPT), str(text), str(tsv)], capture_output=True, text=True)


def row(rid, page, quote, source="Convenção 1999"):
    return f"{rid}\tr\tregular\t{source}\ts\t{page}\t{quote}\tvida\tbida\tgloss\tyes\n"


def test_all_rows_pass(tmp_path):
    out = run(tmp_path, [row("R1", "17", "O som [v] não existe em mirandês."), row("R2", "18;17", "não existe"),
                         row("R3", "5", "any", source="Vasconcelos 1900 vol. I")])
    assert "3 rows in, 2 quote-checked, 1 presence-only, 0 failed" in out.stdout


def test_removed_quote_fails(tmp_path):
    out = run(tmp_path, [row("R1", "17", "O som [v] não existe em mirandês."), row("R2", "17", "")])
    assert out.returncode == 1
    assert "2 rows in, 2 quote-checked, 0 presence-only, 1 failed" in out.stdout
    assert "R2: no page or no quote" in out.stdout


def test_quote_on_wrong_page_fails(tmp_path):
    out = run(tmp_path, [row("R1", "18", "O som [v] não existe em mirandês.")])
    assert out.returncode == 1
    assert "R1: quote not on p. 18" in out.stdout


def test_default_tsv_is_the_repo_file(tmp_path):
    rows = (ROOT / "rules" / "citations.tsv").read_text(encoding="utf-8").splitlines()[1:]
    text = tmp_path / "empty.txt"
    text.write_text("", encoding="utf-8")
    out = subprocess.run([sys.executable, str(SCRIPT), str(text)], capture_output=True, text=True)
    quoted = sum("\tConvenção 1999\t" in r for r in rows)
    assert f"{len(rows)} rows in, {quoted} quote-checked, {len(rows) - quoted} presence-only" in out.stdout
