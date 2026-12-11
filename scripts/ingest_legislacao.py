#!/usr/bin/env python3
# ingest_legislacao.py | Vitalia Kit v0.0.1 | 11-12-2026 17:09(GMT-04:00)
"""Pipeline didatico de ingestao de legislacao para PostgreSQL pgvector(768) usando Ollama.

Guia rapido para desenvolvedores juniores:
------------------------------------------
1. Por que quebramos o texto em "chunks" (blocos)?
   Modelos de embedding tem limite de tamanho (ex.: 2K tokens no `embeddinggemma`).
   No modo `--chunk-mode artigo` (padrao), preservamos cada artigo (`Art. Xº`),
   seus paragrafos (`§`) e incisos juntos, preenchendo `referencia_artigo` e as
   paginas (`pagina_inicio`, `pagina_fim`) quando o documento original for PDF.
2. Por que calculamos `content_hash` (SHA-256)?
   Para tornar o script **idempotente**: se voce rodar a ingestao duas vezes sobre
   o mesmo arquivo, o banco ignora duplicatas via `ON CONFLICT (content_hash) DO NOTHING`.
3. Por que validamos `len(embedding) == 768`?
   A coluna `embedding VECTOR(768)` do Postgres rejeita ou corrompe buscas se
   misturarmos vetores de dimensoes diferentes (ex.: 1024d de outro modelo).
4. Auditoria (P15):
   Cada documento processado grava um evento JSONL em `logs/pipeline_audit.jsonl`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audit_logger import DEFAULT_AUDIT_LOG_PATH, emit_audit_event
from extractors import get_extractor

EXPECTED_DIM = 768

# Detecta marcadores de pagina injetados pelo PdfExtractor (ex.: [[PAGE:12]])
_PAGE_MARKER_RE = re.compile(r"^\s*\[\[PAGE:(\d+)\]\]\s*$")

# Detecta inicio de dispositivo legal (ex.: "Art. 1º", "Art. 24.", "Art. 10-A")
_ARTICLE_HEADER_RE = re.compile(r"^\s*(Art\.\s*\d+[ºo°]?(?:-[A-Za-z])?)\b", re.IGNORECASE)

INSERT_SQL = """
INSERT INTO conhecimento_cmc201 (
  bloco,
  topico_edital,
  diploma_legal,
  referencia_artigo,
  pagina_inicio,
  pagina_fim,
  chunk_index,
  conteudo,
  content_hash,
  source_url,
  embedding_model,
  embedding
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
ON CONFLICT (content_hash) DO NOTHING;
"""


@dataclass(frozen=True)
class ArticleChunk:
    """Representa um bloco juridico extraido, com referencia e rastreio de paginas."""

    referencia_artigo: str
    conteudo: str
    pagina_inicio: int | None
    pagina_fim: int | None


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
    """Divide texto longo em blocos por janela fixa com sobreposicao (modo fallback)."""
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


def _split_long_article(
    ref: str,
    lines_with_pages: list[tuple[str, int | None]],
    max_chars: int,
) -> list[ArticleChunk]:
    """Subdivide um artigo muito longo em limites de linha preservando cabecalho e paginas."""
    result: list[ArticleChunk] = []
    buf_lines: list[str] = []
    buf_pages: list[int] = []
    part = 1

    def flush_buffer() -> None:
        nonlocal part
        if not buf_lines:
            return
        body = "\n".join(buf_lines).strip()
        if part > 1 and ref and not body.startswith(ref):
            body = f"[{ref} - cont.]\n{body}"
        p_ini = min(buf_pages) if buf_pages else None
        p_fim = max(buf_pages) if buf_pages else None
        result.append(
            ArticleChunk(
                referencia_artigo=ref,
                conteudo=body,
                pagina_inicio=p_ini,
                pagina_fim=p_fim,
            )
        )
        part += 1
        buf_lines.clear()
        buf_pages.clear()

    for line, page_num in lines_with_pages:
        projected_len = sum(len(x) + 1 for x in buf_lines) + len(line)
        if buf_lines and projected_len > max_chars:
            flush_buffer()
        buf_lines.append(line)
        if page_num is not None:
            buf_pages.append(page_num)

    flush_buffer()
    return result


def chunk_by_artigo(text: str, max_chars: int = 1200, default_ref: str = "") -> list[ArticleChunk]:
    """Segmenta texto juridico por artigo (`Art. Xº`), mantendo § e incisos juntos.

    Passo a passo da transformacao:
    1. Percorre linha a linha rastreando marcadores `[[PAGE:N]]` (quando originado de PDF).
    2. Remove os marcadores `[[PAGE:N]]` do texto final gravado no banco (`conteudo` limpo).
    3. Ao encontrar novo `Art. Xº`, fecha o bloco anterior e inicia novo dispositivo.
    4. Se um artigo exceder `max_chars`, subdivide nos limites de linha sem perder pagina/cabecalho.
    """
    current_page: int | None = None
    current_ref: str = default_ref
    current_lines: list[tuple[str, int | None]] = []
    all_chunks: list[ArticleChunk] = []

    def commit_article() -> None:
        if not current_lines:
            return
        text_only = "\n".join(ln for ln, _ in current_lines).strip()
        if not text_only:
            return
        if len(text_only) <= max_chars:
            pages = [pg for _, pg in current_lines if pg is not None]
            all_chunks.append(
                ArticleChunk(
                    referencia_artigo=current_ref,
                    conteudo=text_only,
                    pagina_inicio=min(pages) if pages else None,
                    pagina_fim=max(pages) if pages else None,
                )
            )
        else:
            all_chunks.extend(_split_long_article(current_ref, current_lines, max_chars))

    for raw_line in text.splitlines():
        page_match = _PAGE_MARKER_RE.match(raw_line)
        if page_match:
            # Atualiza pagina ativa sem incluir o marcador sintetico no conteudo verbatim
            current_page = int(page_match.group(1))
            continue

        stripped = raw_line.strip()
        art_match = _ARTICLE_HEADER_RE.match(stripped)
        if art_match:
            commit_article()
            current_lines = []
            # Normaliza referencia (ex.: "Art. 1º" ou "Art. 24")
            current_ref = re.sub(r"\s+", " ", art_match.group(1).strip())

        if stripped or current_lines:
            current_lines.append((stripped, current_page))

    commit_article()
    return [c for c in all_chunks if c.conteudo.strip()]


def chunk_by_markdown(text: str, max_chars: int = 1200, default_ref: str = "") -> list[ArticleChunk]:
    """Segmenta fichas tecnicas Markdown por secoes (## / ###), descartando secoes vazias."""
    heading_re = re.compile(r"^\s{0,3}#{2,3}\s+(.+?)\s*$")
    chunks: list[ArticleChunk] = []
    current_title = default_ref
    current_lines: list[str] = []

    def flush_section() -> None:
        nonlocal current_lines
        body = "\n".join(current_lines).strip()
        current_lines = []
        if not body:
            return
        ref = current_title or default_ref
        if len(body) <= max_chars:
            chunks.append(ArticleChunk(referencia_artigo=ref, conteudo=body, pagina_inicio=None, pagina_fim=None))
            return
        for part in chunk_text(body, max_chars=max_chars, overlap=150):
            chunks.append(ArticleChunk(referencia_artigo=ref, conteudo=part, pagina_inicio=None, pagina_fim=None))

    for raw_line in text.splitlines():
        m = heading_re.match(raw_line)
        if m:
            flush_section()
            current_title = m.group(1).strip()
            continue
        if raw_line.lstrip().startswith("# ") and not current_lines and not current_title:
            # Ignora titulo H1 solitario antes da primeira secao ##
            continue
        current_lines.append(raw_line)

    flush_section()
    return chunks


def fetch_ollama_embedding(text: str, base_url: str, model: str) -> list[float]:
    """Solicita o vetor de 768 dimensoes ao container Ollama via POST /api/embed."""
    url = f"{base_url.rstrip('/')}/api/embed"
    payload = json.dumps({"model": model, "input": text}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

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
    pagina_inicio: int | None = None,
    pagina_fim: int | None = None,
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
            pagina_inicio,
            pagina_fim,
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
    """Extrai texto limpo de arquivos .txt, .md, .html ou .pdf usando adaptadores unificados."""
    suffix = file_path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return file_path.read_text(encoding="utf-8")
    if suffix in {".html", ".htm"}:
        return get_extractor("html").extract(file_path.read_bytes()).text
    if suffix == ".pdf":
        return get_extractor("pdf").extract(file_path.read_bytes()).text
    raise ValueError(f"Formato nao suportado: {suffix}. Use .pdf, .html, .md ou .txt.")


def ingest_single_document(
    *,
    file_path: Path,
    bloco: str,
    topico_edital: str,
    diploma_legal: str,
    source_url: str,
    referencia: str,
    chunk_mode: str,
    database_url: str,
    ollama_url: str,
    embed_model: str,
    log_path: Path = DEFAULT_AUDIT_LOG_PATH,
) -> tuple[int, int, int]:
    """Executa chunking, geracao de embeddings 768d, upsert idempotente e log P15."""
    import psycopg  # type: ignore

    start_ts = time.perf_counter()
    text = extract_text_from_file(file_path)

    if chunk_mode == "artigo":
        chunks = chunk_by_artigo(text, default_ref=referencia)
    elif chunk_mode == "markdown":
        chunks = chunk_by_markdown(text, default_ref=referencia)
    else:
        chunks = [
            ArticleChunk(referencia_artigo=referencia, conteudo=c, pagina_inicio=None, pagina_fim=None)
            for c in chunk_text(text)
        ]

    inserted = 0
    skipped = 0

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            for idx, item in enumerate(chunks):
                vec = fetch_ollama_embedding(item.conteudo, ollama_url, embed_model)
                insert_chunk(
                    cur,
                    bloco=bloco,
                    topico_edital=topico_edital,
                    diploma_legal=diploma_legal,
                    referencia_artigo=item.referencia_artigo or referencia,
                    chunk_index=idx,
                    conteudo=item.conteudo,
                    source_url=source_url,
                    embedding_model=embed_model,
                    embedding=vec,
                    pagina_inicio=item.pagina_inicio,
                    pagina_fim=item.pagina_fim,
                )
                if cur.rowcount == 1:
                    inserted += 1
                else:
                    skipped += 1
        conn.commit()

    latency_ms = round((time.perf_counter() - start_ts) * 1000, 2)
    emit_audit_event(
        stage="ingest",
        status="ok",
        diploma_legal=diploma_legal,
        source_url=source_url,
        formato=file_path.suffix.lstrip(".").lower() or "txt",
        metrics={
            "chunk_mode": chunk_mode,
            "chunks_total": len(chunks),
            "inserted": inserted,
            "skipped": skipped,
            "latency_ms": latency_ms,
        },
        log_path=log_path,
    )
    return len(chunks), inserted, skipped


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser CLI com --help didatico e exemplos (P10)."""
    epilog = """
Exemplos de uso:
  1. Ingerir todas as normas normalizadas de um manifesto com chunking por artigo:
     python3 scripts/ingest_legislacao.py \\
       --manifest data/fontes_legislacao/manifesto_lote1.json \\
       --chunk-mode artigo

  2. Ingerir um arquivo especifico manualmente:
     python3 scripts/ingest_legislacao.py \\
       --file data/fontes_legislacao/normalized/lc_93_2003.txt \\
       --bloco ESPECIFICOS \\
       --topico LC_93_2003 \\
       --diploma "LC n. 93/2003 (Estatuto dos Servidores de Cuiaba)" \\
       --source-url "https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/C932003.html" \\
       --chunk-mode artigo
"""
    parser = argparse.ArgumentParser(
        description="Ingere legislacao local em PostgreSQL pgvector(768) usando Ollama.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--manifest", type=Path, default=None, help="Manifesto JSON para ingestao em lote.")
    parser.add_argument("--file", type=Path, default=None, help="Arquivo local (.pdf, .html, .md, .txt).")
    parser.add_argument("--bloco", choices=["BASICOS", "GERAIS", "ESPECIFICOS"], default="ESPECIFICOS")
    parser.add_argument("--topico", default="", help="Codigo do topico no edital (ex.: LC_93_2003).")
    parser.add_argument("--diploma", default="", help="Nome oficial do diploma legal.")
    parser.add_argument("--referencia", default="", help="Artigos/capitulo de referencia (opcional).")
    parser.add_argument("--source-url", default="", help="URL exata da fonte oficial original (FR-010).")
    parser.add_argument(
        "--chunk-mode",
        choices=["artigo", "janela", "markdown", "auto"],
        default="artigo",
        help="Estrategia de segmentacao: 'artigo', 'janela', 'markdown' ou 'auto' (por formato do manifesto).",
    )
    parser.add_argument(
        "--norm-dir",
        type=Path,
        default=Path("data/fontes_legislacao/normalized"),
        help="Diretorio com arquivos .txt normalizados quando usando --manifest.",
    )
    parser.add_argument(
        "--log-path",
        type=Path,
        default=DEFAULT_AUDIT_LOG_PATH,
        help="Caminho do ledger JSONL de auditoria.",
    )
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

    if args.manifest:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        fontes = manifest.get("fontes", [])
        if not fontes:
            print(f"ERRO: Manifesto vazio: {args.manifest}", file=sys.stderr)
            return 1
        for fonte in fontes:
            norm_file = args.norm_dir / f"{fonte['id']}.txt"
            if not norm_file.exists():
                print(f"ERRO: Arquivo normalizado ausente ({norm_file}). Rode fetch_legislacao.py antes.", file=sys.stderr)
                return 1
            effective_mode = args.chunk_mode
            if effective_mode == "auto":
                effective_mode = "markdown" if fonte.get("formato", "").lower() == "markdown" else "artigo"
            total, ins, skp = ingest_single_document(
                file_path=norm_file,
                bloco=fonte["bloco"],
                topico_edital=fonte["topico_edital"],
                diploma_legal=fonte["diploma_legal"],
                source_url=fonte["source_url"],
                referencia=args.referencia,
                chunk_mode=effective_mode,
                database_url=database_url,
                ollama_url=ollama_url,
                embed_model=embed_model,
                log_path=args.log_path,
            )
            print(f"OK [{fonte['id']}]: {total} chunks ({ins} inseridos, {skp} duplicados ignorados).")
        return 0

    if not (args.file and args.topico and args.diploma and args.source_url):
        print("ERRO: Informe --manifest OU (--file, --topico, --diploma e --source-url).", file=sys.stderr)
        return 1

    total, ins, skp = ingest_single_document(
        file_path=args.file,
        bloco=args.bloco,
        topico_edital=args.topico,
        diploma_legal=args.diploma,
        source_url=args.source_url,
        referencia=args.referencia,
        chunk_mode=args.chunk_mode,
        database_url=database_url,
        ollama_url=ollama_url,
        embed_model=embed_model,
        log_path=args.log_path,
    )
    print(f"OK: {total} chunks processados ({ins} inseridos, {skp} duplicados ignorados).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
