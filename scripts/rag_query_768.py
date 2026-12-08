#!/usr/bin/env python3
# rag_query_768.py | Vitalia Kit v0.0.1 | 06-12-2026 21:16(GMT-04:00)
"""Consulta hibrida (Vetorial 768d + Full-Text Search via RRF) na tabela conhecimento_cmc201.

Guia rapido para desenvolvedores juniores:
------------------------------------------
1. Por que usamos Busca Hibrida (Vetorial + FTS com RRF)?
   - Busca **vetorial** (HNSW / `<=>`) encontra trechos semanticamente parecidos mesmo
     quando o usuario usa sinonimos.
   - Busca **textual** (`plainto_tsquery('portuguese', ...)`) encontra palavras exatas
     como "30 dias", "art. 24" ou "LC 93/2003".
   - O algoritmo **RRF (Reciprocal Rank Fusion)** soma `1 / (60 + posicao)` dos dois
     rankings, trazendo os trechos mais relevantes junto com `c.source_url`,
     `c.referencia_artigo`, `c.pagina_inicio` e `c.pagina_fim` para conferencia direta.
2. Este modulo e compartilhado entre a CLI (`python3 scripts/rag_query_768.py`) e a API
   local FastAPI (`scripts/rag_api.py`), evitando duplicacao de regras de busca.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from audit_logger import DEFAULT_AUDIT_LOG_PATH, emit_audit_event
from ingest_legislacao import EXPECTED_DIM, fetch_ollama_embedding, load_dotenv_file, validate_embedding_dimension

# Query RRF padrao (7 parametros via build_hybrid_search_params)
HYBRID_RRF_SQL = """
WITH vec AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <=> %s::vector) AS r_vec
  FROM conhecimento_cmc201
  WHERE ativo = TRUE AND topico_edital = ANY(%s)
  ORDER BY embedding <=> %s::vector
  LIMIT 20
),
fts AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY ts_rank_cd(tsv, plainto_tsquery('portuguese', %s)) DESC) AS r_fts
  FROM conhecimento_cmc201
  WHERE ativo = TRUE AND topico_edital = ANY(%s)
    AND tsv @@ plainto_tsquery('portuguese', %s)
  LIMIT 20
)
SELECT
  c.id,
  c.bloco,
  c.topico_edital,
  c.diploma_legal,
  c.referencia_artigo,
  c.pagina_inicio,
  c.pagina_fim,
  c.source_url,
  c.conteudo,
  (COALESCE(1.0 / (60 + vec.r_vec), 0.0) + COALESCE(1.0 / (60 + fts.r_fts), 0.0)) AS rrf_score
FROM conhecimento_cmc201 c
LEFT JOIN vec ON vec.id = c.id
LEFT JOIN fts ON fts.id = c.id
WHERE vec.id IS NOT NULL OR fts.id IS NOT NULL
ORDER BY rrf_score DESC
LIMIT %s;
"""

# Query RRF com filtro opcional por diploma_legal (9 parametros)
HYBRID_RRF_FILTERED_SQL = """
WITH vec AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <=> %s::vector) AS r_vec
  FROM conhecimento_cmc201
  WHERE ativo = TRUE AND topico_edital = ANY(%s) AND diploma_legal ILIKE %s
  ORDER BY embedding <=> %s::vector
  LIMIT 20
),
fts AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY ts_rank_cd(tsv, plainto_tsquery('portuguese', %s)) DESC) AS r_fts
  FROM conhecimento_cmc201
  WHERE ativo = TRUE AND topico_edital = ANY(%s) AND diploma_legal ILIKE %s
    AND tsv @@ plainto_tsquery('portuguese', %s)
  LIMIT 20
)
SELECT
  c.id,
  c.bloco,
  c.topico_edital,
  c.diploma_legal,
  c.referencia_artigo,
  c.pagina_inicio,
  c.pagina_fim,
  c.source_url,
  c.conteudo,
  (COALESCE(1.0 / (60 + vec.r_vec), 0.0) + COALESCE(1.0 / (60 + fts.r_fts), 0.0)) AS rrf_score
FROM conhecimento_cmc201 c
LEFT JOIN vec ON vec.id = c.id
LEFT JOIN fts ON fts.id = c.id
WHERE vec.id IS NOT NULL OR fts.id IS NOT NULL
ORDER BY rrf_score DESC
LIMIT %s;
"""

ARTICLE_LOOKUP_SQL = """
SELECT
  c.id,
  c.bloco,
  c.topico_edital,
  c.diploma_legal,
  c.referencia_artigo,
  c.pagina_inicio,
  c.pagina_fim,
  c.source_url,
  c.conteudo
FROM conhecimento_cmc201 c
WHERE c.ativo = TRUE
  AND c.diploma_legal ILIKE %s
  AND c.referencia_artigo ILIKE %s
ORDER BY c.chunk_index ASC;
"""


def build_hybrid_search_params(
    query_text: str,
    embedding: list[float],
    topicos: list[str],
    top_k: int,
) -> tuple:
    """Valida dimensao 768 e monta tupla segura de parametros para HYBRID_RRF_SQL."""
    validate_embedding_dimension(embedding)
    vector_literal = "[" + ",".join(f"{v:.8f}" for v in embedding) + "]"
    return (
        vector_literal,
        topicos,
        vector_literal,
        query_text,
        topicos,
        query_text,
        top_k,
    )


def _rows_to_dicts(rows: list[tuple[Any, ...]], *, has_score: bool = True) -> list[dict[str, Any]]:
    """Converte tuplas do PostgreSQL em dicionarios padronizados para CLI e FastAPI."""
    results: list[dict[str, Any]] = []
    for r in rows:
        item: dict[str, Any] = {
            "id": r[0],
            "bloco": r[1],
            "topico_edital": r[2],
            "diploma_legal": r[3],
            "referencia_artigo": r[4],
            "pagina_inicio": r[5],
            "pagina_fim": r[6],
            "source_url": r[7],
            "conteudo": r[8],
            "rrf_score": float(r[9]) if has_score and r[9] is not None else None,
        }
        results.append(item)
    return results


def search_hybrid(
    *,
    query_text: str,
    topicos: list[str],
    top_k: int = 8,
    diploma_legal: str | None = None,
    database_url: str,
    ollama_url: str,
    embed_model: str,
    log_path: Path = DEFAULT_AUDIT_LOG_PATH,
) -> list[dict[str, Any]]:
    """Executa busca hibrida RRF (768d + FTS PT-BR) e registra evento de auditoria."""
    import psycopg  # type: ignore

    start_ts = time.perf_counter()
    embedding = fetch_ollama_embedding(query_text, ollama_url, embed_model)
    validate_embedding_dimension(embedding)
    vector_literal = "[" + ",".join(f"{v:.8f}" for v in embedding) + "]"

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            if diploma_legal:
                diploma_like = f"%{diploma_legal.strip()}%"
                params = (
                    vector_literal,
                    topicos,
                    diploma_like,
                    vector_literal,
                    query_text,
                    topicos,
                    diploma_like,
                    query_text,
                    top_k,
                )
                cur.execute(HYBRID_RRF_FILTERED_SQL, params)
            else:
                params = build_hybrid_search_params(query_text, embedding, topicos, top_k)
                cur.execute(HYBRID_RRF_SQL, params)
            rows = cur.fetchall()

    results = _rows_to_dicts(rows, has_score=True)
    latency_ms = round((time.perf_counter() - start_ts) * 1000, 2)
    emit_audit_event(
        stage="query",
        status="ok",
        diploma_legal=diploma_legal or ",".join(topicos),
        metrics={"top_k": top_k, "results": len(results), "latency_ms": latency_ms},
        log_path=log_path,
    )
    return results


def get_article_chunks(
    *,
    diploma_legal: str,
    referencia_artigo: str,
    database_url: str,
    log_path: Path = DEFAULT_AUDIT_LOG_PATH,
) -> list[dict[str, Any]]:
    """Extrai diretamente todos os chunks de um artigo especifico ordenados por chunk_index."""
    import psycopg  # type: ignore

    start_ts = time.perf_counter()
    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                ARTICLE_LOOKUP_SQL,
                (f"%{diploma_legal.strip()}%", f"%{referencia_artigo.strip()}%"),
            )
            rows = cur.fetchall()

    results = _rows_to_dicts(rows, has_score=False)
    latency_ms = round((time.perf_counter() - start_ts) * 1000, 2)
    emit_audit_event(
        stage="query",
        status="ok",
        diploma_legal=f"{diploma_legal} ({referencia_artigo})",
        metrics={"results": len(results), "latency_ms": latency_ms},
        log_path=log_path,
    )
    return results


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser CLI com --help didatico e exemplos (P10)."""
    epilog = """
Exemplos de uso:
  1. Buscar trechos da LC 93/2003 sobre prazo de posse e exercicio:
     python3 scripts/rag_query_768.py \\
       --query "prazo posse exercicio exoneracao" \\
       --topicos LC_93_2003 \\
       --top-k 8

  2. Extrair diretamente um artigo especifico:
     python3 scripts/rag_query_768.py \\
       --diploma "LC n. 093" \\
       --artigo "Art. 24"
"""
    parser = argparse.ArgumentParser(
        description="Executa busca hibrida (HNSW 768d + FTS portugues via RRF) em conhecimento_cmc201.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--query", default="", help="Texto da pergunta ou topico a pesquisar.")
    parser.add_argument("--topicos", nargs="+", default=[], help="Lista de topico_edital para pre-filtro.")
    parser.add_argument("--diploma", default=None, help="Filtro opcional por diploma_legal.")
    parser.add_argument("--artigo", default=None, help="Extracao direta por referencia_artigo (ex.: 'Art. 24').")
    parser.add_argument("--top-k", type=int, default=8, help="Quantidade maxima de trechos (padrao: 8).")
    parser.add_argument("--out", type=Path, default=None, help="Arquivo JSON opcional para salvar os resultados.")
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv_file()
    args = build_parser().parse_args(argv)

    database_url = os.environ.get("DATABASE_URL")
    ollama_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    embed_model = os.environ.get("OLLAMA_EMBED_MODEL", "embeddinggemma")

    if not database_url:
        print("ERRO: DATABASE_URL nao definido no .env.", file=sys.stderr)
        return 1

    if args.artigo and args.diploma:
        results = get_article_chunks(
            diploma_legal=args.diploma,
            referencia_artigo=args.artigo,
            database_url=database_url,
        )
    elif args.query and args.topicos:
        results = search_hybrid(
            query_text=args.query,
            topicos=args.topicos,
            top_k=args.top_k,
            diploma_legal=args.diploma,
            database_url=database_url,
            ollama_url=ollama_url,
            embed_model=embed_model,
        )
    else:
        print("ERRO: Informe (--query e --topicos) OU (--diploma e --artigo).", file=sys.stderr)
        return 1

    output_json = json.dumps(results, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output_json, encoding="utf-8")
        print(f"OK: {len(results)} trechos salvos em {args.out}.")
    else:
        print(output_json)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
