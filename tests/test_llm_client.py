# test_llm_client.py | Vitalia Kit v0.0.1 | 11-12-2026 17:15(GMT-04:00)
"""Testes [TEST:NEW] para scripts/llm_client.py (API externa + fallback Ollama + seguranca P06)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def test_extract_json_payload_strips_markdown_fences() -> None:
    import llm_client

    raw = 'Aqui esta o resultado:\n```json\n{"dia": 2, "ok": true}\n```\n'
    parsed = llm_client.extract_json_payload(raw)
    assert parsed == {"dia": 2, "ok": True}


def test_generate_json_falls_back_to_ollama_when_external_fails(monkeypatch) -> None:
    import llm_client

    calls: list[str] = []

    def _fake_post(url: str, *, json: dict, headers: dict | None = None, timeout: float = 60.0):
        calls.append(url)
        if "generativelanguage.googleapis.com" in url:
            req = httpx.Request("POST", url)
            resp = httpx.Response(503, request=req, text="Service Unavailable")
            raise httpx.HTTPStatusError("503", request=req, response=resp)
        req = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=req,
            json={"message": {"content": '```json\n{"dia": 2, "fonte": "ollama"}\n```'}},
        )

    monkeypatch.setattr(llm_client.httpx, "post", _fake_post)
    cfg = llm_client.LLMConfig(
        provider="gemini",
        api_key="super-secret-key-123",
        model="gemini-2.5-flash",
        ollama_base_url="http://localhost:11434",
        ollama_chat_model="qwen2.5:7b",
        timeout_seconds=10.0,
    )
    result = llm_client.generate_json("Gere JSON", config=cfg)
    assert result["data"] == {"dia": 2, "fonte": "ollama"}
    assert result["provider_used"] == "ollama"
    assert len(calls) == 2


def test_generate_json_never_leaks_api_key_when_all_providers_fail(monkeypatch) -> None:
    import llm_client

    secret = "AIzaSySecretTokenXYZ987"

    def _fake_post(url: str, *, json: dict, headers: dict | None = None, timeout: float = 60.0):
        raise httpx.ConnectError(f"Connection failed with key={secret}")

    monkeypatch.setattr(llm_client.httpx, "post", _fake_post)
    cfg = llm_client.LLMConfig(
        provider="openai",
        api_key=secret,
        model="gpt-4o-mini",
        ollama_base_url="http://localhost:11434",
        ollama_chat_model="qwen2.5:7b",
        timeout_seconds=5.0,
    )
    with pytest.raises(llm_client.LLMClientError) as exc_info:
        llm_client.generate_json("Gere JSON", config=cfg)

    assert secret not in str(exc_info.value)

