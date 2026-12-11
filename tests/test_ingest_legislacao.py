# test_ingest_legislacao.py | Vitalia Kit v0.0.1 | 06-12-2026 06:37(GMT-04:00)
"""Testes [TEST:NEW] para scripts/ingest_legislacao.py (Ollama 768d + Postgres idempotente)."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "ingest_legislacao.py"


def test_ingest_cli_help_succeeds() -> None:
    res = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, check=False)
    assert res.returncode == 0
    assert "Exemplos" in res.stdout or "exemplos" in res.stdout.lower()


def test_compute_content_hash_is_deterministic() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import ingest_legislacao as ing

    h1 = ing.compute_content_hash("LC 93/2003", 0, "Art. 24. A posse dar-se-a em 30 dias.")
    h2 = ing.compute_content_hash("LC 93/2003", 0, "Art. 24. A posse dar-se-a em 30 dias.")
    h3 = ing.compute_content_hash("LC 93/2003", 1, "Art. 24. A posse dar-se-a em 30 dias.")
    assert len(h1) == 64
    assert h1 == h2
    assert h1 != h3


def test_validate_embedding_dimension_rejects_non_768() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import ingest_legislacao as ing

    ing.validate_embedding_dimension([0.1] * 768)
    with pytest.raises(ValueError, match="768"):
        ing.validate_embedding_dimension([0.1] * 1024)


def test_upsert_uses_parameterized_sql_and_on_conflict() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import ingest_legislacao as ing

    class FakeCursor:
        def __init__(self) -> None:
            self.executed: list[tuple[str, tuple]] = []

        def execute(self, query: str, params: tuple) -> None:
            self.executed.append((query, params))

    cur = FakeCursor()
    ing.insert_chunk(
        cur,
        bloco="BASICOS",
        topico_edital="LC_93_2003",
        diploma_legal="LC 93/2003",
        referencia_artigo="Art. 24",
        chunk_index=0,
        conteudo="Prazo de posse de 30 dias.",
        source_url="https://leismunicipais.com.br/estatuto-do-servidor-funcionario-publico-cuiaba-mt",
        embedding_model="embeddinggemma",
        embedding=[0.0] * 768,
    )
    assert len(cur.executed) == 1
    query, params = cur.executed[0]
    assert "ON CONFLICT (content_hash) DO NOTHING" in query
    assert "%s" in query
    assert params[0] == "BASICOS"


def test_chunk_by_artigo_preserves_incisos_and_page_markers() -> None:
    """[TEST:NEW] Garante chunking por artigo com referencia_artigo e pagina_inicio/pagina_fim."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import ingest_legislacao as ing

    texto = (
        "[[PAGE:3]]\n"
        "Art. 1º O Municipio de Cuiaba rege-se por esta Lei.\n"
        "§ 1º Todo poder emana do povo.\n"
        "I - soberania popular;\n"
        "[[PAGE:4]]\n"
        "II - cidadania.\n\n"
        "Art. 2º Sao Poderes do Municipio o Legislativo e o Executivo."
    )
    chunks = ing.chunk_by_artigo(texto, max_chars=1200)
    assert len(chunks) == 2

    c1, c2 = chunks[0], chunks[1]
    assert c1.referencia_artigo == "Art. 1º"
    assert c1.pagina_inicio == 3
    assert c1.pagina_fim == 4
    assert "[[PAGE:" not in c1.conteudo
    assert "I - soberania popular;" in c1.conteudo
    assert "II - cidadania." in c1.conteudo

    assert c2.referencia_artigo == "Art. 2º"
    assert c2.pagina_inicio == 4
    assert c2.pagina_fim == 4


def test_chunk_by_markdown_splits_headings_and_skips_empty_sections() -> None:
    """[TEST:NEW] Garante chunking por secoes Markdown preservando titulo como referencia."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import ingest_legislacao as ing

    md_text = (
        "# Lingua Portuguesa\n\n"
        "## Crase\n"
        "Nao ocorre crase antes de verbo ou palavra masculina.\n\n"
        "## Secao Vazia\n\n"
        "## Concordancia Verbal\n"
        "O verbo concorda em numero e pessoa com o sujeito."
    )
    chunks = ing.chunk_by_markdown(md_text, max_chars=1200)
    assert len(chunks) == 2
    assert chunks[0].referencia_artigo == "Crase"
    assert "Nao ocorre crase" in chunks[0].conteudo
    assert chunks[1].referencia_artigo == "Concordancia Verbal"
    assert "verbo concorda" in chunks[1].conteudo
    assert all(c.conteudo.strip() for c in chunks)


