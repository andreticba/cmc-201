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


def test_fetch_supports_local_path_markdown_without_network(tmp_path: Path, monkeypatch) -> None:
    local_md = tmp_path / "portugues.md"
    local_md.write_text("# Lingua Portuguesa\n\n## Crase\nNao ocorre crase antes de verbo.", encoding="utf-8")

    manifest_path = tmp_path / "manifesto_local.json"
    manifest_path.write_text(
        json.dumps(
            {
                "lote": "lote2_test",
                "fontes": [
                    {
                        "id": "sintese_portugues",
                        "bloco": "BASICOS",
                        "topico_edital": "LINGUA_PORTUGUESA",
                        "diploma_legal": "Ficha Tecnica - Lingua Portuguesa",
                        "formato": "markdown",
                        "local_path": str(local_md),
                        "source_url": "https://selecon-mt.selecao.net.br/informacoes/102/",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def _fail_network(*args, **kwargs):
        raise AssertionError("Nao deve chamar download_bytes quando local_path esta definido")

    monkeypatch.setattr(fetch_legislacao, "download_bytes", _fail_network)

    out_dir = tmp_path / "fontes"
    log_path = tmp_path / "logs" / "pipeline_audit.jsonl"
    results = fetch_legislacao.process_manifest(manifest_path, out_dir=out_dir, log_path=log_path)

    assert len(results) == 1
    assert results[0]["formato"] == "markdown"
    norm_txt = (out_dir / "normalized" / "sintese_portugues.txt").read_text(encoding="utf-8")
    assert "## Crase" in norm_txt
    assert "Nao ocorre crase antes de verbo." in norm_txt


def test_download_bytes_sends_browser_user_agent(monkeypatch) -> None:
    captured_headers: dict[str, str] = {}

    class _FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self) -> bytes:
            return b"ok"

    def _fake_urlopen(req, timeout=30):
        captured_headers.update({k.lower(): v for k, v in req.header_items()})
        return _FakeResp()

    monkeypatch.setattr(fetch_legislacao.urllib.request, "urlopen", _fake_urlopen)
    data = fetch_legislacao.download_bytes("https://www.gov.br/trabalho-e-emprego/nr-01.pdf")
    assert data == b"ok"
    assert "mozilla/5.0" in captured_headers.get("user-agent", "").lower()


def test_manifesto_lote2_is_valid_and_p03_compliant() -> None:
    """[TEST:NEW] Garante que manifesto_lote2.json atende P03 e possui local_path validos."""
    manifesto_path = ROOT / "data" / "fontes_legislacao" / "manifesto_lote2.json"
    data = json.loads(manifesto_path.read_text(encoding="utf-8"))
    fontes = data.get("fontes", [])
    assert len(fontes) >= 16

    topicos = {f["topico_edital"] for f in fontes}
    assert "DIREITO_CONSTITUCIONAL" in topicos
    assert "LINGUA_PORTUGUESA" in topicos
    assert "SEGURANCA_TRABALHO_NRS" in topicos

    for f in fontes:
        assert f["bloco"] in {"BASICOS", "GERAIS", "ESPECIFICOS"}
        assert f["formato"] in {"html", "pdf", "markdown"}
        assert f["source_url"].startswith("https://")
        if "local_path" in f:
            local_file = ROOT / f["local_path"]
            assert local_file.exists(), f"local_path ausente: {local_file}"
            assert len(local_file.read_text(encoding="utf-8").strip()) > 50
        else:
            assert "www4.planalto.gov.br" not in f["source_url"]
            assert "cidades.ibge.gov.br" not in f["source_url"]

