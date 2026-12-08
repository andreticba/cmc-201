# test_rag_query_768.py | Vitalia Kit v0.0.1 | 06-12-2026 06:37(GMT-04:00)
"""Testes [TEST:NEW] para scripts/rag_query_768.py (busca hibrida FTS + HNSW via RRF)."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "rag_query_768.py"


def test_rag_query_cli_help_succeeds() -> None:
    res = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, check=False)
    assert res.returncode == 0
    assert "Exemplos" in res.stdout or "exemplos" in res.stdout.lower()


def test_rag_query_rejects_non_768_embedding() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import rag_query_768 as rq

    with pytest.raises(ValueError, match="768"):
        rq.build_hybrid_search_params("posse 30 dias", [0.1] * 512, ["LC_93_2003"], 8)


def test_rag_query_returns_source_url_and_uses_parameterized_rrf() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import rag_query_768 as rq

    sql = rq.HYBRID_RRF_SQL
    assert "c.source_url" in sql
    assert "ativo = TRUE" in sql
    assert "plainto_tsquery('portuguese'" in sql
    assert "rrf_score" in sql
    params = rq.build_hybrid_search_params("posse 30 dias", [0.0] * 768, ["LC_93_2003"], 8)
    assert len(params) == 7


def test_rag_query_includes_page_columns_and_exposes_shared_functions() -> None:
    """[TEST:MIGRATION] Garante selecao de pagina_inicio/pagina_fim e funcoes compartilhadas."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import rag_query_768 as rq

    assert "c.pagina_inicio" in rq.HYBRID_RRF_SQL
    assert "c.pagina_fim" in rq.HYBRID_RRF_SQL
    assert callable(rq.search_hybrid)
    assert callable(rq.get_article_chunks)

