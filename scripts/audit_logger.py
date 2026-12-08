#!/usr/bin/env python3
# audit_logger.py | Vitalia Kit v0.0.1 | 06-12-2026 21:09(GMT-04:00)
"""Logger estruturado em JSONL para auditoria do pipeline RAG (P06 / P10 / P15).

Guia didatico:
--------------
1. Por que gravamos logs em formato JSONL (um objeto JSON por linha)?
   Permite auditoria automatizada (ex.: contar quantos chunks foram inseridos
   vs. ignorados, rastrear latencia e URLs oficiais) sem precisar parsear texto livre.
2. Por que sanitizamos segredos antes de gravar (`sanitize_secrets`)?
   Em conformidade com P06, nenhuma senha de banco (`DATABASE_URL`) ou credencial
   em URL pode vazar para arquivos de log ou stdout.
3. Fuso horario imutavel (P04):
   Todos os timestamps usam GMT-04:00 (America/Cuiaba).
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

GMT_MINUS_4 = timezone(timedelta(hours=-4))
DEFAULT_AUDIT_LOG_PATH = Path("logs/pipeline_audit.jsonl")

# Mascara credenciais no formato scheme://usuario:senha@host -> scheme://usuario:***@host
_CREDENTIAL_URL_RE = re.compile(r"([a-zA-Z][a-zA-Z0-9+.-]*://[^:\s/@]+:)([^@\s/]+)(@)")

_console_logger = logging.getLogger("cmc201_pipeline")
if not _console_logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s %(message)s"))
    _console_logger.addHandler(_handler)
    _console_logger.setLevel(logging.INFO)


def now_gmt_minus_4() -> str:
    """Retorna o timestamp atual formatado no padrao Vitalia GMT-04:00."""
    return datetime.now(GMT_MINUS_4).strftime("%d-%m-%Y %H:%M:%S(GMT-04:00)")


def sanitize_secrets(text: str) -> str:
    """Remove senhas em strings de conexao (ex.: postgres://user:pass@host) antes de logar."""
    return _CREDENTIAL_URL_RE.sub(r"\1***\3", text)


def _sanitize_recursive(value: Any) -> Any:
    """Aplica sanitizacao recursiva em strings, listas e dicionarios de metricas."""
    if isinstance(value, str):
        return sanitize_secrets(value)
    if isinstance(value, dict):
        return {k: _sanitize_recursive(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize_recursive(item) for item in value]
    return value


def emit_audit_event(
    *,
    stage: str,
    status: str,
    diploma_legal: str,
    source_url: str = "",
    formato: str | None = None,
    metrics: dict[str, Any] | None = None,
    detail: str | None = None,
    log_path: Path = DEFAULT_AUDIT_LOG_PATH,
) -> dict[str, Any]:
    """Registra um evento estruturado no ledger JSONL e no logger de console.

    Parametros:
        stage: Etapa do pipeline ('fetch', 'extract', 'chunk', 'ingest', 'query', 'api').
        status: Resultado ('ok' ou 'error').
        diploma_legal: Nome da norma juridica ou escopo consultado.
        source_url: URL oficial de origem (sanitizada contra vazamento de credenciais).
        formato: 'html', 'pdf' ou None.
        metrics: Dicionario com contagens (pages, articles, chunks_total, inserted, skipped, latency_ms).
        detail: Mensagem complementar opcional (ex.: erro sanitizado).
        log_path: Caminho do arquivo JSONL de auditoria.
    """
    record: dict[str, Any] = {
        "timestamp": now_gmt_minus_4(),
        "stage": stage,
        "status": status,
        "diploma_legal": sanitize_secrets(diploma_legal),
        "source_url": sanitize_secrets(source_url),
        "formato": formato,
        "metrics": _sanitize_recursive(metrics or {}),
    }
    if detail:
        record["detail"] = sanitize_secrets(detail)

    # Garante criacao atomica do diretorio pai antes de gravar a linha JSONL
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    _console_logger.info(
        "stage=%s status=%s diploma=%r metrics=%s",
        stage,
        status,
        record["diploma_legal"],
        json.dumps(record["metrics"], ensure_ascii=False),
    )
    return record

