#!/usr/bin/env python3
# rag_api.py | Vitalia Kit v0.0.1 | 06-12-2026 21:16(GMT-04:00)
"""API local FastAPI (127.0.0.1) para busca hibrida RRF e extracao de artigos (P10 / P11 / P12).

Guia didatico:
--------------
1. Por que esta API roda apenas em 127.0.0.1?
   Por decisao explicita do usuario para estudo estritamente local, nao ha autenticacao;
   vincular o servidor a `127.0.0.1` impede exposicao acidental na rede.
2. O que cada endpoint entrega?
   - `GET /health`: verifica conectividade com o banco isolado `concurso_cmc201`.
   - `POST /search`: executa busca hibrida RRF retornando trecho exato, `referencia_artigo`,
     `pagina_inicio`/`pagina_fim` (quando PDF) e `source_url` oficial.
   - `GET /artigo`: extrai diretamente todos os chunks de um artigo especifico.
3. Seguranca (P12):
   Payloads sao validados pelo Pydantic e erros internos nunca vazam stack traces ao cliente.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Garante importacao dos modulos irmaos quando iniciado via `uvicorn scripts.rag_api:app`
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from ingest_legislacao import load_dotenv_file  # noqa: E402
from rag_query_768 import get_article_chunks, search_hybrid  # noqa: E402

load_dotenv_file()

app = FastAPI(
    title="CMC-201 RAG Local API",
    version="1.0.0",
    description="API local (127.0.0.1) para busca hibrida RRF e extracao verbatim de legislacao.",
)


class SearchRequest(BaseModel):
    """Contrato de entrada validado para busca hibrida RRF (P12)."""

    query: str = Field(..., min_length=2, description="Texto da consulta juridica.")
    topicos: list[str] = Field(..., min_length=1, description="Lista de topico_edital para pre-filtro.")
    diploma_legal: str | None = Field(default=None, description="Filtro opcional por diploma legal.")
    top_k: int = Field(default=8, ge=1, le=50, description="Quantidade maxima de trechos (1 a 50).")


class ChunkResult(BaseModel):
    """Contrato de saida com trecho verbatim, artigo, pagina e source_url oficial."""

    id: int
    bloco: str
    topico_edital: str
    diploma_legal: str
    referencia_artigo: str | None = None
    pagina_inicio: int | None = None
    pagina_fim: int | None = None
    source_url: str
    conteudo: str
    rrf_score: float | None = None


class SearchResponse(BaseModel):
    """Envelope de resposta para /search e /artigo."""

    total: int
    results: list[ChunkResult]


@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Bloqueia vazamento de stack traces ou segredos em erros 500 (P06 / P12)."""
    return JSONResponse(status_code=500, content={"detail": "Erro interno ao processar consulta local."})


def _get_runtime_config() -> tuple[str, str, str]:
    """Le configuracoes de conexao a partir das variaveis de ambiente."""
    load_dotenv_file()
    database_url = os.environ.get("DATABASE_URL", "")
    ollama_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    embed_model = os.environ.get("OLLAMA_EMBED_MODEL", "embeddinggemma")
    if not database_url:
        raise RuntimeError("DATABASE_URL nao configurado no .env.")
    return database_url, ollama_url, embed_model


def check_db_health() -> str:
    """Executa SELECT 1 no PostgreSQL para confirmar disponibilidade."""
    import psycopg  # type: ignore

    database_url, _, _ = _get_runtime_config()
    with psycopg.connect(database_url, connect_timeout=3) as conn:
        conn.execute("SELECT 1;")
    return "ok"


def run_hybrid_search(
    *,
    query: str,
    topicos: list[str],
    top_k: int,
    diploma_legal: str | None = None,
) -> list[dict[str, Any]]:
    """Wrapper testavel que delega a busca RRF para rag_query_768.search_hybrid."""
    database_url, ollama_url, embed_model = _get_runtime_config()
    return search_hybrid(
        query_text=query,
        topicos=topicos,
        top_k=top_k,
        diploma_legal=diploma_legal,
        database_url=database_url,
        ollama_url=ollama_url,
        embed_model=embed_model,
    )


def run_article_lookup(*, diploma_legal: str, referencia_artigo: str) -> list[dict[str, Any]]:
    """Wrapper testavel que delega a extracao por artigo para rag_query_768.get_article_chunks."""
    database_url, _, _ = _get_runtime_config()
    return get_article_chunks(
        diploma_legal=diploma_legal,
        referencia_artigo=referencia_artigo,
        database_url=database_url,
    )


@app.get("/health")
def health_endpoint() -> dict[str, str]:
    """Verifica saude da API e conexao com PostgreSQL."""
    db_status = check_db_health()
    return {"status": "ok", "database": db_status}


@app.post("/search", response_model=SearchResponse)
def search_endpoint(payload: SearchRequest) -> SearchResponse:
    """Executa busca hibrida RRF (HNSW 768d + FTS portugues)."""
    items = run_hybrid_search(
        query=payload.query,
        topicos=payload.topicos,
        top_k=payload.top_k,
        diploma_legal=payload.diploma_legal,
    )
    return SearchResponse(total=len(items), results=[ChunkResult(**it) for it in items])


@app.get("/artigo", response_model=SearchResponse)
def artigo_endpoint(
    diploma_legal: str = Query(..., min_length=2, description="Nome ou parte do diploma legal."),
    referencia_artigo: str = Query(..., min_length=2, description="Referencia do dispositivo (ex.: Art. 24)."),
) -> SearchResponse:
    """Extrai diretamente todos os trechos do artigo solicitado ordenados por chunk_index."""
    items = run_article_lookup(diploma_legal=diploma_legal, referencia_artigo=referencia_artigo)
    if not items:
        raise HTTPException(status_code=404, detail="Nenhum trecho encontrado para o dispositivo informado.")
    return SearchResponse(total=len(items), results=[ChunkResult(**it) for it in items])

