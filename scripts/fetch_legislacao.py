#!/usr/bin/env python3
# fetch_legislacao.py | Vitalia Kit v0.0.1 | 11-12-2026 17:08(GMT-04:00)
"""Coleta oficial e normalizacao unificada (HTML/PDF) a partir de manifesto P03 (P10 / P15).

Guia didatico:
--------------
1. Este script le um arquivo manifesto JSON (ex.: `data/fontes_legislacao/manifesto_lote1.json`)
   cujas URLs ja foram auditadas com HTTP 200 pelo `vitalia-researcher` (P03).
2. Para cada norma do manifesto:
   - Baixa os bytes originais para `data/fontes_legislacao/raw/<id>.<formato>`.
   - Seleciona automaticamente o adaptador (`HtmlExtractor` ou `PdfExtractor`).
   - Grava o texto limpo em `data/fontes_legislacao/normalized/<id>.txt` e os
     metadados (`bloco`, `topico_edital`, `diploma_legal`, `source_url`, `total_pages`)
     em `<id>.meta.json`.
   - Emite um evento JSONL em `logs/pipeline_audit.jsonl` para auditoria completa.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

from audit_logger import DEFAULT_AUDIT_LOG_PATH, emit_audit_event
from extractors import get_extractor


BROWSER_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def download_bytes(url: str, timeout: int = 30) -> bytes:
    """Baixa o conteudo bruto da URL oficial com User-Agent de navegador."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": BROWSER_USER_AGENT},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def process_manifest(
    manifest_path: Path,
    *,
    out_dir: Path = Path("data/fontes_legislacao"),
    log_path: Path = DEFAULT_AUDIT_LOG_PATH,
) -> list[dict[str, Any]]:
    """Processa todas as fontes de um manifesto, salvando raw, normalized e log de auditoria."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    fontes = manifest.get("fontes", [])
    if not fontes:
        raise ValueError(f"Manifesto sem fontes declaradas: {manifest_path}")

    raw_dir = out_dir / "raw"
    norm_dir = out_dir / "normalized"
    raw_dir.mkdir(parents=True, exist_ok=True)
    norm_dir.mkdir(parents=True, exist_ok=True)

    processed: list[dict[str, Any]] = []
    for fonte in fontes:
        start_ts = time.perf_counter()
        doc_id = fonte["id"]
        formato = fonte["formato"].strip().lower()
        source_url = fonte["source_url"]
        diploma_legal = fonte["diploma_legal"]

        try:
            local_path_str = fonte.get("local_path")
            if local_path_str:
                local_file = Path(local_path_str)
                if not local_file.exists():
                    raise FileNotFoundError(f"Fonte local nao encontrada: {local_file}")
                raw_bytes = local_file.read_bytes()
            else:
                raw_bytes = download_bytes(source_url)

            ext = "md" if formato == "markdown" else formato
            raw_file = raw_dir / f"{doc_id}.{ext}"
            raw_file.write_bytes(raw_bytes)

            if formato == "markdown":
                extracted_text = raw_bytes.decode("utf-8")
                extracted_formato = "markdown"
                total_pages = None
            else:
                # Aplica o adaptador adequado (HTML ou PDF) produzindo texto normalizado unico
                extractor = get_extractor(formato)
                extracted = extractor.extract(raw_bytes)
                extracted_text = extracted.text
                extracted_formato = extracted.formato
                total_pages = extracted.total_pages

            norm_file = norm_dir / f"{doc_id}.txt"
            norm_file.write_text(extracted_text, encoding="utf-8")

            meta_payload = {
                "id": doc_id,
                "bloco": fonte["bloco"],
                "topico_edital": fonte["topico_edital"],
                "diploma_legal": diploma_legal,
                "formato": extracted_formato,
                "total_pages": total_pages,
                "source_url": source_url,
                "raw_file": str(raw_file),
                "normalized_file": str(norm_file),
            }
            meta_file = norm_dir / f"{doc_id}.meta.json"
            meta_file.write_text(json.dumps(meta_payload, ensure_ascii=False, indent=2), encoding="utf-8")

            latency_ms = round((time.perf_counter() - start_ts) * 1000, 2)
            emit_audit_event(
                stage="fetch",
                status="ok",
                diploma_legal=diploma_legal,
                source_url=source_url,
                formato=extracted_formato,
                metrics={
                    "pages": total_pages,
                    "chars": len(extracted_text),
                    "latency_ms": latency_ms,
                },
                log_path=log_path,
            )
            processed.append(meta_payload)
        except Exception as exc:
            latency_ms = round((time.perf_counter() - start_ts) * 1000, 2)
            emit_audit_event(
                stage="fetch",
                status="error",
                diploma_legal=diploma_legal,
                source_url=source_url,
                formato=formato,
                metrics={"latency_ms": latency_ms},
                detail=str(exc),
                log_path=log_path,
            )
            raise

    return processed


def build_parser() -> argparse.ArgumentParser:
    """Constroi parser CLI com --help didatico e exemplos de uso (P10)."""
    epilog = """
Exemplos de uso:
  1. Baixar e normalizar todas as normas do Lote 1 (Legislacao Municipal de Cuiaba):
     python3 scripts/fetch_legislacao.py \\
       --manifest data/fontes_legislacao/manifesto_lote1.json

  2. Salvar em diretorio customizado:
     python3 scripts/fetch_legislacao.py \\
       --manifest data/fontes_legislacao/manifesto_lote1.json \\
       --out-dir data/fontes_legislacao
"""
    parser = argparse.ArgumentParser(
        description="Baixa e extrai normas oficiais (HTML/PDF) a partir de manifesto P03.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--manifest", type=Path, required=True, help="Caminho para o manifesto JSON de fontes.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/fontes_legislacao"),
        help="Diretorio raiz para raw/ e normalized/ (padrao: data/fontes_legislacao).",
    )
    parser.add_argument(
        "--log-path",
        type=Path,
        default=DEFAULT_AUDIT_LOG_PATH,
        help="Caminho do arquivo JSONL de auditoria (padrao: logs/pipeline_audit.jsonl).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.manifest.exists():
        print(f"ERRO: Manifesto nao encontrado: {args.manifest}", file=sys.stderr)
        return 1
    results = process_manifest(args.manifest, out_dir=args.out_dir, log_path=args.log_path)
    print(f"Coleta concluida: {len(results)} norma(s) normalizada(s) em {args.out_dir / 'normalized'}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

