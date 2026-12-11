#!/usr/bin/env python3
# llm_client.py | Vitalia Kit v0.0.1 | 11-12-2026 17:37(GMT-04:00)
"""Cliente LLM agnostico via .env (P11) com fallback automatico para Ollama local (P06 / P12)."""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from audit_logger import DEFAULT_AUDIT_LOG_PATH, emit_audit_event, sanitize_secrets


class LLMClientError(RuntimeError):
    """Erro sanitizado ao falhar geracao em todos os provedores configurados."""


@dataclass(frozen=True)
class LLMConfig:
    """Configuracao hardware-agnostic carregada a partir de variaveis de ambiente."""

    provider: str
    api_key: str
    model: str
    ollama_base_url: str
    ollama_chat_model: str
    timeout_seconds: float = 120.0
    max_retries: int = 1

    @classmethod
    def from_env(cls) -> LLMConfig:
        return cls(
            provider=os.environ.get("LLM_PROVIDER", "gemini").strip().lower(),
            api_key=os.environ.get("LLM_API_KEY", "").strip(),
            model=os.environ.get("LLM_MODEL", "gemini-3.5-flash-lite").strip(),
            ollama_base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").strip().rstrip("/"),
            ollama_chat_model=os.environ.get("OLLAMA_CHAT_MODEL", "qwen2.5:3b").strip(),
            timeout_seconds=float(os.environ.get("LLM_TIMEOUT_SECONDS", "120")),
            max_retries=int(os.environ.get("LLM_MAX_RETRIES", "3")),
        )


def _redact_secret(text: str, secret: str) -> str:
    """Remove qualquer ocorrencia literal da chave de API e aplica sanitizacao padrao."""
    cleaned = sanitize_secrets(text)
    if secret:
        cleaned = cleaned.replace(secret, "***REDACTED***")
    return cleaned


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    """Extrai objeto JSON valido mesmo quando o modelo envolve a resposta em blocos Markdown."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()

    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        text = text[first_brace : last_brace + 1]

    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("Resposta LLM deve ser um objeto JSON raiz.")
    return parsed


def _call_gemini(prompt: str, config: LLMConfig) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{config.model}:generateContent?key={config.api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    resp = httpx.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=config.timeout_seconds)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _call_openai(prompt: str, config: LLMConfig) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": config.model,
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {config.api_key}",
    }
    resp = httpx.post(url, json=payload, headers=headers, timeout=config.timeout_seconds)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def _call_ollama(prompt: str, config: LLMConfig) -> str:
    url = f"{config.ollama_base_url}/api/chat"
    payload = {
        "model": config.ollama_chat_model,
        "messages": [{"role": "user", "content": prompt}],
        "format": "json",
        "stream": False,
    }
    resp = httpx.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=config.timeout_seconds)
    resp.raise_for_status()
    data = resp.json()
    return data["message"]["content"]


def generate_json(
    prompt: str,
    *,
    config: LLMConfig | None = None,
    log_path: Path = DEFAULT_AUDIT_LOG_PATH,
) -> dict[str, Any]:
    """Tenta API externa configurada e realiza fallback automatico para Ollama local."""
    cfg = config or LLMConfig.from_env()
    external_error = ""

    if cfg.provider in {"gemini", "openai"} and cfg.api_key:
        attempts = max(1, cfg.max_retries)
        for attempt in range(attempts):
            try:
                raw = _call_gemini(prompt, cfg) if cfg.provider == "gemini" else _call_openai(prompt, cfg)
                parsed = extract_json_payload(raw)
                emit_audit_event(
                    stage="llm",
                    status="ok",
                    diploma_legal=f"provider={cfg.provider}",
                    source_url="https://localhost/llm",
                    formato="json",
                    metrics={"model": cfg.model, "fallback": False, "attempt": attempt + 1},
                    log_path=log_path,
                )
                return {"data": parsed, "provider_used": cfg.provider, "model_used": cfg.model}
            except json.JSONDecodeError as exc:
                external_error = _redact_secret(str(exc), cfg.api_key)
                if attempt + 1 < attempts:
                    continue
            except httpx.HTTPStatusError as exc:
                external_error = _redact_secret(str(exc), cfg.api_key)
                if exc.response.status_code in {429, 500, 502, 503, 504} and attempt + 1 < attempts:
                    time.sleep(2 * (attempt + 1))
                    continue
                break
            except Exception as exc:
                external_error = _redact_secret(str(exc), cfg.api_key)
                break

        emit_audit_event(
            stage="llm",
            status="fallback",
            diploma_legal=f"provider={cfg.provider}",
            source_url=cfg.ollama_base_url,
            formato="json",
            detail=f"Fallback para Ollama acionado: {external_error}",
            log_path=log_path,
        )

    try:
        raw_ollama = _call_ollama(prompt, cfg)
        parsed_ollama = extract_json_payload(raw_ollama)
        emit_audit_event(
            stage="llm",
            status="ok",
            diploma_legal="provider=ollama",
            source_url=cfg.ollama_base_url,
            formato="json",
            metrics={"model": cfg.ollama_chat_model, "fallback": bool(external_error)},
            log_path=log_path,
        )
        return {"data": parsed_ollama, "provider_used": "ollama", "model_used": cfg.ollama_chat_model}
    except Exception as exc:
        ollama_error = _redact_secret(str(exc), cfg.api_key)
        raise LLMClientError(
            f"Falha ao gerar JSON via provedor externo ({external_error or 'nao configurado'}) "
            f"e fallback Ollama ({ollama_error})."
        ) from None
