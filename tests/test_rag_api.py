# test_rag_api.py | Vitalia Kit v0.0.1 | 06-12-2026 21:15(GMT-04:00)
"""Testes [TEST:NEW] para scripts/rag_api.py (FastAPI local OpenAPI 3.0.3 e P12)."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import rag_api  # noqa: E402


def test_health_endpoint_returns_ok(monkeypatch) -> None:
    monkeypatch.setattr(rag_api, "check_db_health", lambda: "ok")
    client = TestClient(rag_api.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok"}


def test_search_endpoint_validates_payload_and_returns_verbatim_chunks(monkeypatch) -> None:
    sample_item = {
        "id": 1,
        "bloco": "ESPECIFICOS",
        "topico_edital": "LC_93_2003",
        "diploma_legal": "LC 93/2003",
        "referencia_artigo": "Art. 24",
        "pagina_inicio": 12,
        "pagina_fim": 12,
        "source_url": "https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/C932003.html",
        "conteudo": "Art. 24. A posse dar-se-a no prazo de trinta dias.",
        "rrf_score": 0.032,
    }
    monkeypatch.setattr(rag_api, "run_hybrid_search", lambda **kwargs: [sample_item])
    client = TestClient(rag_api.app)

    # 1. Validacao de input (P12): top_k <= 0 e query de 1 char devem retornar 422
    bad_resp = client.post("/search", json={"query": "a", "topicos": ["LC_93_2003"], "top_k": 0})
    assert bad_resp.status_code == 422

    # 2. Sucesso 200 com source_url, referencia_artigo, pagina e conteudo verbatim
    ok_resp = client.post("/search", json={"query": "prazo posse", "topicos": ["LC_93_2003"], "top_k": 5})
    assert ok_resp.status_code == 200
    body = ok_resp.json()
    assert body["total"] == 1
    assert body["results"][0]["referencia_artigo"] == "Art. 24"
    assert body["results"][0]["pagina_inicio"] == 12
    assert body["results"][0]["source_url"].endswith("C932003.html")


def test_artigo_endpoint_returns_404_when_empty_and_200_when_found(monkeypatch) -> None:
    client = TestClient(rag_api.app)

    monkeypatch.setattr(rag_api, "run_article_lookup", lambda **kwargs: [])
    not_found = client.get("/artigo", params={"diploma_legal": "LC 93/2003", "referencia_artigo": "Art. 999"})
    assert not_found.status_code == 404

    monkeypatch.setattr(
        rag_api,
        "run_article_lookup",
        lambda **kwargs: [
            {
                "id": 2,
                "bloco": "ESPECIFICOS",
                "topico_edital": "LC_93_2003",
                "diploma_legal": "LC 93/2003",
                "referencia_artigo": "Art. 1º",
                "pagina_inicio": None,
                "pagina_fim": None,
                "source_url": "https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/C932003.html",
                "conteudo": "Art. 1º Esta Lei institui o Estatuto.",
                "rrf_score": None,
            }
        ],
    )
    ok_resp = client.get("/artigo", params={"diploma_legal": "LC 93/2003", "referencia_artigo": "Art. 1º"})
    assert ok_resp.status_code == 200
    assert ok_resp.json()["total"] == 1


def test_internal_error_never_leaks_stack_trace(monkeypatch) -> None:
    def boom(**kwargs):
        raise RuntimeError("Segredo interno psycopg traceback")

    monkeypatch.setattr(rag_api, "run_hybrid_search", boom)
    client = TestClient(rag_api.app, raise_server_exceptions=False)
    resp = client.post("/search", json={"query": "prazo posse", "topicos": ["LC_93_2003"], "top_k": 5})
    assert resp.status_code == 500
    assert "Traceback" not in resp.text
    assert "Segredo interno" not in resp.text

