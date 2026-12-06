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

