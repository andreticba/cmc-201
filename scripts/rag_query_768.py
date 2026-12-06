#!/usr/bin/env python3
# rag_query_768.py | Vitalia Kit v0.0.1 | 06-12-2026 06:38(GMT-04:00)
"""Consulta hibrida (Vetorial 768d + Full-Text Search via RRF) na tabela conhecimento_cmc201.

Guia rapido para desenvolvedores juniores:
------------------------------------------
Por que usamos Busca Hibrida (Vetorial + FTS com RRF)?
- Busca **vetorial** (HNSW / `<=>`) encontra trechos semanticamente parecidos mesmo
  quando o usuario usa sinonimos.
- Busca **textual** (`plainto_tsquery('portuguese', ...)`) encontra palavras exatas
  como "30 dias", "art. 24" ou "LC 93/2003".
- O algoritmo **RRF (Reciprocal Rank Fusion)** soma `1 / (60 + posicao)` dos dois
  rankings, trazendo os trechos mais relevantes junto com `c.source_url` para
  conferencia direta da fonte oficial (FR-010).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from ingest_legislacao import EXPECTED_DIM, fetch_ollama_embedding, load_dotenv_file, validate_embedding_dimension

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


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser CLI com --help didatico e exemplos (P10)."""
    epilog = """
Exemplos de uso:
  1. Buscar trechos da LC 93/2003 sobre prazo de posse e exercicio:
     python3 scripts/rag_query_768.py \\
       --query "prazo posse exercicio exoneracao" \\
       --topicos LC_93_2003 \\
       --top-k 8

  2. Salvar contexto recuperado em JSON para uso nas skills:
     python3 scripts/rag_query_768.py \\
       --query "Mesa Diretora comissoes permanentes" \\
       --topicos T06_PODER_LEGISLATIVO \\
       --out tmp/contexto_dia_03.json
"""
    parser = argparse.ArgumentParser(
        description="Executa busca hibrida (HNSW 768d + FTS portugues via RRF) em conhecimento_cmc201.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--query", required=True, help="Texto da pergunta ou topico a pesquisar.")
    parser.add_argument("--topicos", nargs="+", required=True, help="Lista de topico_edital para pre-filtro.")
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

    try:
        import psycopg  # type: ignore
    except ImportError:
        print("ERRO: Instale `psycopg[binary]` para conectar ao PostgreSQL.", file=sys.stderr)
        return 1

    embedding = fetch_ollama_embedding(args.query, ollama_url, embed_model)
    params = build_hybrid_search_params(args.query, embedding, args.topicos, args.top_k)

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(HYBRID_RRF_SQL, params)
            rows = cur.fetchall()

    results = [
        {
            "id": r[0],
            "bloco": r[1],
            "topico_edital": r[2],
            "diploma_legal": r[3],
            "referencia_artigo": r[4],
            "source_url": r[5],
            "conteudo": r[6],
            "rrf_score": float(r[7]),
        }
        for r in rows
    ]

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

