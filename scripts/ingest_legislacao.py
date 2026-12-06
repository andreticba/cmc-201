#!/usr/bin/env python3
# ingest_legislacao.py | Vitalia Kit v0.0.1 | 06-12-2026 06:38(GMT-04:00)
"""Pipeline didatico de ingestao de legislacao para PostgreSQL pgvector(768) usando Ollama.

Guia rapido para desenvolvedores juniores:
------------------------------------------
1. Por que quebramos o texto em "chunks" (blocos)?
   Modelos de embedding tem limite de tamanho (ex.: 2K tokens no `embeddinggemma`).
   Quebrar uma lei em trechos menores preserva a precisao da busca semantica.
2. Por que calculamos `content_hash` (SHA-256)?
   Para tornar o script **idempotente**: se voce rodar a ingestao duas vezes sobre
   o mesmo arquivo, o banco ignora duplicatas via `ON CONFLICT (content_hash) DO NOTHING`.
3. Por que validamos `len(embedding) == 768`?
   A coluna `embedding VECTOR(768)` do Postgres rejeita ou corrompe buscas se
   misturarmos vetores de dimensoes diferentes (ex.: 1024d de outro modelo).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

EXPECTED_DIM = 768

INSERT_SQL = """
INSERT INTO conhecimento_cmc201 (
  bloco,
  topico_edital,
  diploma_legal,
  referencia_artigo,
  chunk_index,
  conteudo,
  content_hash,
  source_url,
  embedding_model,
  embedding
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
ON CONFLICT (content_hash) DO NOTHING;
"""


def load_dotenv_file(env_path: Path = Path(".env")) -> None:
    """Carrega variaveis de .env sem depender de bibliotecas externas (P06/P11)."""
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        clean = line.strip()
        if not clean or clean.startswith("#") or "=" not in clean:
            continue
        key, value = clean.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def compute_content_hash(diploma_legal: str, chunk_index: int, conteudo: str) -> str:
    """Gera hash SHA-256 deterministico para deduplicacao na tabela conhecimento_cmc201."""
    normalized = re.sub(r"\s+", " ", conteudo.strip())
    raw = f"{diploma_legal.strip()}|{chunk_index}|{normalized}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def validate_embedding_dimension(embedding: list[float]) -> None:
    """Garante que o vetor retornado pelo Ollama tenha exatamente 768 dimensoes."""
    if len(embedding) != EXPECTED_DIM:
        raise ValueError(
            f"Dimensao de embedding invalida: esperado {EXPECTED_DIM}, recebido {len(embedding)}. "
            "Verifique OLLAMA_EMBED_MODEL (recomendado: embeddinggemma)."
        )


def chunk_text(text: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    """Divide texto longo em blocos com sobreposicao para nao cortar artigos no meio."""
    cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
    if not cleaned:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start = max(0, end - overlap)
    return [c for c in chunks if c]


def fetch_ollama_embedding(text: str, base_url: str, model: str) -> list[float]:
    """Solicita o vetor de 768 dimensoes ao container Ollama via POST /api/embed."""
    url = f"{base_url.rstrip('/')}/api/embed"
    payload = json.dumps({"model": model, "input": text}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    # A API /api/embed retorna {"embeddings": [[...]]}
    embeddings = data.get("embeddings") or []
    if not embeddings or not isinstance(embeddings[0], list):
        raise ValueError(f"Resposta inesperada do Ollama em {url}: {data}")
    vec = [float(x) for x in embeddings[0]]
    validate_embedding_dimension(vec)
    return vec


def insert_chunk(
    cursor: Any,
    *,
    bloco: str,
    topico_edital: str,
    diploma_legal: str,
    referencia_artigo: str,
    chunk_index: int,
    conteudo: str,
    source_url: str,
    embedding_model: str,
    embedding: list[float],
) -> str:
    """Insere um chunk no PostgreSQL usando query 100% parametrizada (anti-SQL Injection)."""
    validate_embedding_dimension(embedding)
    content_hash = compute_content_hash(diploma_legal, chunk_index, conteudo)
    vector_literal = "[" + ",".join(f"{v:.8f}" for v in embedding) + "]"
    cursor.execute(
        INSERT_SQL,
        (
            bloco,
            topico_edital,
            diploma_legal,
            referencia_artigo,
            chunk_index,
            conteudo,
            content_hash,
            source_url,
            embedding_model,
            vector_literal,
        ),
    )
    return content_hash


def extract_text_from_file(file_path: Path) -> str:
    """Extrai texto limpo de arquivos .txt, .md, .html ou .pdf."""
    suffix = file_path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return file_path.read_text(encoding="utf-8")
    if suffix in {".html", ".htm"}:
        raw = file_path.read_text(encoding="utf-8", errors="ignore")
        return re.sub(r"<[^>]+>", " ", raw)
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError as exc:
            raise RuntimeError("Para ingerir PDFs, instale `pypdf` no ambiente Python.") from exc
        reader = PdfReader(str(file_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    raise ValueError(f"Formato nao suportado: {suffix}. Use .pdf, .html, .md ou .txt.")


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser CLI com --help didatico e exemplos (P10)."""
    epilog = """
Exemplos de uso:
  1. Ingerir a Lei Complementar 93/2003 (Estatuto dos Servidores de Cuiaba):
     python3 scripts/ingest_legislacao.py \\
       --file data/fontes_legislacao/lc_93_2003.html \\
       --bloco BASICOS \\
       --topico LC_93_2003 \\
       --diploma "LC n. 93/2003 (Estatuto dos Servidores de Cuiaba)" \\
       --source-url "https://leismunicipais.com.br/estatuto-do-servidor-funcionario-publico-cuiaba-mt"

  2. Ingerir a Lei Organica de Cuiaba:
     python3 scripts/ingest_legislacao.py \\
       --file data/fontes_legislacao/lei_organica.html \\
       --bloco ESPECIFICOS \\
       --topico T06_PODER_LEGISLATIVO \\
       --diploma "Lei Organica do Municipio de Cuiaba" \\
       --source-url "https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html_impressao/O11990.html"
"""
    parser = argparse.ArgumentParser(
        description="Ingere legislacao local em PostgreSQL pgvector(768) usando Ollama.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--file", type=Path, required=True, help="Arquivo local (.pdf, .html, .md, .txt).")
    parser.add_argument("--bloco", choices=["BASICOS", "GERAIS", "ESPECIFICOS"], required=True)
    parser.add_argument("--topico", required=True, help="Codigo do topico no edital (ex.: LC_93_2003).")
    parser.add_argument("--diploma", required=True, help="Nome oficial do diploma legal.")
    parser.add_argument("--referencia", default="", help="Artigos/capitulo de referencia (opcional).")
    parser.add_argument("--source-url", required=True, help="URL exata da fonte oficial original (FR-010).")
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

    text = extract_text_from_file(args.file)
    chunks = chunk_text(text)
    print(f"Processando {len(chunks)} chunks de {args.file} usando {embed_model}...")

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            for idx, chunk in enumerate(chunks):
                vec = fetch_ollama_embedding(chunk, ollama_url, embed_model)
                insert_chunk(
                    cur,
                    bloco=args.bloco,
                    topico_edital=args.topico,
                    diploma_legal=args.diploma,
                    referencia_artigo=args.referencia,
                    chunk_index=idx,
                    conteudo=chunk,
                    source_url=args.source_url,
                    embedding_model=embed_model,
                    embedding=vec,
                )
        conn.commit()

    print(f"OK: {len(chunks)} chunks processados com sucesso em conhecimento_cmc201.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

