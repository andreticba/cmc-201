# test_audit_logger.py | Vitalia Kit v0.0.1 | 06-12-2026 21:08(GMT-04:00)
"""Testes [TEST:NEW] para scripts/audit_logger.py (P06 sanitizacao e P15 JSONL GMT-04:00)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from audit_logger import emit_audit_event, sanitize_secrets  # noqa: E402


def test_sanitize_secrets_masks_database_credentials() -> None:
    raw = "Erro ao conectar em postgresql://ai-control_admin:segredo_super_forte@localhost:5432/concurso_cmc201"
    clean = sanitize_secrets(raw)
    assert "segredo_super_forte" not in clean
    assert "ai-control_admin:***@localhost:5432/concurso_cmc201" in clean


def test_emit_audit_event_writes_jsonl_with_gmt_minus_4_and_sanitizes(tmp_path: Path) -> None:
    log_file = tmp_path / "pipeline_audit.jsonl"
    emit_audit_event(
        stage="ingest",
        status="ok",
        diploma_legal="LC 93/2003",
        source_url="https://user:segredo_url@legislativo.camaracuiaba.mt.gov.br/doc.html",
        formato="html",
        metrics={"chunks_total": 12, "inserted": 12, "skipped": 0, "latency_ms": 42.5},
        log_path=log_file,
    )

    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["stage"] == "ingest"
    assert record["status"] == "ok"
    assert "(GMT-04:00)" in record["timestamp"]
    assert "segredo_url" not in lines[0]
    assert record["metrics"]["inserted"] == 12

