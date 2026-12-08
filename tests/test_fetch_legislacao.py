# test_fetch_legislacao.py | Vitalia Kit v0.0.1 | 06-12-2026 21:08(GMT-04:00)
"""Testes [TEST:NEW] para scripts/fetch_legislacao.py (manifesto P03, normalizacao e log P15)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import fetch_legislacao  # noqa: E402


def test_fetch_from_manifest_writes_normalized_files_and_audit_log(tmp_path: Path, monkeypatch) -> None:
    manifest_path = tmp_path / "manifesto.json"
    manifest_path.write_text(
        json.dumps(
            {
                "lote": "lote1_test",
                "fontes": [
                    {
                        "id": "lc_93_2003",
                        "bloco": "ESPECIFICOS",
                        "topico_edital": "LC_93_2003",
                        "diploma_legal": "Lei Complementar n. 093/2003",
                        "formato": "html",
                        "source_url": "https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/C932003.html",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    sample_html = b"<html><body><p>Art. 1\xba Esta Lei institui o Estatuto.</p></body></html>"
    monkeypatch.setattr(fetch_legislacao, "download_bytes", lambda url, timeout=30: sample_html)

    out_dir = tmp_path / "fontes"
    log_path = tmp_path / "logs" / "pipeline_audit.jsonl"

    results = fetch_legislacao.process_manifest(manifest_path, out_dir=out_dir, log_path=log_path)
    assert len(results) == 1

    norm_txt = out_dir / "normalized" / "lc_93_2003.txt"
    meta_json = out_dir / "normalized" / "lc_93_2003.meta.json"
    assert "Art. 1º Esta Lei institui o Estatuto." in norm_txt.read_text(encoding="utf-8")

    meta = json.loads(meta_json.read_text(encoding="utf-8"))
    assert meta["bloco"] == "ESPECIFICOS"
    assert meta["topico_edital"] == "LC_93_2003"
    assert meta["formato"] == "html"
    assert meta["source_url"].endswith("C932003.html")

    log_record = json.loads(log_path.read_text(encoding="utf-8").strip().splitlines()[0])
    assert log_record["stage"] == "fetch"
    assert log_record["status"] == "ok"

