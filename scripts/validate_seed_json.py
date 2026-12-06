#!/usr/bin/env python3
# validate_seed_json.py | Vitalia Kit v0.0.1 | 06-12-2026 06:29(GMT-04:00)
"""Validador estrito de pacotes diarios `seed_dia_XX.json` (Sprint CMC-201).

Por que este script existe?
---------------------------
O frontend React consome arquivos JSON diarios (`seed_dia_XX.json`). Se um
arquivo vier com campos faltando, menos de 4 alternativas, assunto excluido
pela Retificacao n. 01/2026 ("Nocoes de Fotografia") ou sem o link direto da
fonte oficial (`fonte_url` / `fontes_originais`), a interface pode quebrar ou
apresentar conteudo juridicamente nao auditavel.

Este script garante uma barreira automatizada ("fail-closed") antes de o JSON
ser entregue ao aplicativo.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

# Padrao simples para garantir que todo link aponte para uma URL web real (http/https).
URL_PATTERN = re.compile(r"^https?://\S+$", re.IGNORECASE)

# Expressao proibida conforme a Retificacao n. 01/2026 do Edital 001/2026-CMC.
FORBIDDEN_TOPIC = "nocoes de fotografia"


def _normalize_text(text: str) -> str:
    """Remove acentos e converte para minusculas para comparacao robusta.

    Dica para juniores:
        Comparar strings com acentos ("Noções" vs "Nocoes") falha facilmente.
        Usar `unicodedata.normalize("NFKD", ...)` separa o acento da letra,
        permitindo descartar marcas diacriticas (`combining`) de forma segura.
    """
    nfkd = unicodedata.normalize("NFKD", text)
    sem_acentos = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return sem_acentos.lower()


def _is_valid_url(value: Any) -> bool:
    """Verifica se o valor e uma string com URL http:// ou https://."""
    return isinstance(value, str) and bool(URL_PATTERN.match(value.strip()))


def validate_questoes(questoes: Any, sessao_nome: str, expected_count: int | None = None) -> list[str]:
    """Valida a lista de questoes de uma sessao no padrao literal da banca Selecon."""
    errors: list[str] = []
    if not isinstance(questoes, list) or len(questoes) == 0:
        return [f"{sessao_nome}.questoes deve ser uma lista nao vazia."]

    if expected_count is not None and len(questoes) != expected_count:
        errors.append(
            f"{sessao_nome}.questoes deve conter exatamente {expected_count} questoes "
            f"(encontradas: {len(questoes)})."
        )

    for idx, q in enumerate(questoes, start=1):
        prefix = f"{sessao_nome}.questoes[{idx}]"
        if not isinstance(q, dict):
            errors.append(f"{prefix} deve ser um objeto JSON.")
            continue

        # 1. Campos obrigatorios por questao (incluindo fonte_url exigida pelo FR-010).
        required_q = (
            "numero",
            "topico",
            "enunciado",
            "alternativas",
            "gabarito",
            "comentario_tecnico",
            "fundamentacao_legal",
            "fonte_url",
        )
        for field in required_q:
            if field not in q or q[field] in (None, ""):
                errors.append(f"{prefix}: campo obrigatorio '{field}' ausente ou vazio.")

        # 2. Bloqueio da Retificacao n. 01/2026 (exclusao de Nocoes de Fotografia).
        combined_text = " ".join(
            str(q.get(k, "")) for k in ("topico", "enunciado", "comentario_tecnico", "fundamentacao_legal")
        )
        if FORBIDDEN_TOPIC in _normalize_text(combined_text):
            errors.append(f"{prefix}: contem referencia proibida a 'Nocoes de Fotografia' (Retificacao 01/2026).")

        # 3. Exatamente 4 alternativas (A, B, C, D) — regra da banca Selecon.
        alts = q.get("alternativas")
        if not isinstance(alts, dict) or set(alts.keys()) != {"A", "B", "C", "D"}:
            errors.append(f"{prefix}.alternativas deve conter exatamente as chaves A, B, C e D.")
        else:
            for letra, texto in alts.items():
                if not isinstance(texto, str) or not texto.strip():
                    errors.append(f"{prefix}.alternativas.{letra} nao pode estar vazio.")

        # 4. Gabarito deve ser uma das 4 letras validas.
        if q.get("gabarito") not in {"A", "B", "C", "D"}:
            errors.append(f"{prefix}.gabarito deve ser 'A', 'B', 'C' ou 'D'.")

        # 5. Link direto da fonte original (FR-010).
        if not _is_valid_url(q.get("fonte_url")):
            errors.append(f"{prefix}.fonte_url deve ser uma URL valida iniciando com http:// ou https://.")

    return errors


def validate_session_base(sessao: Any, sessao_nome: str, expected_questions: int | None) -> list[str]:
    """Valida os campos comuns entre Sessao 1 e Sessao 2."""
    errors: list[str] = []
    if not isinstance(sessao, dict):
        return [f"{sessao_nome} deve ser um objeto JSON."]

    for field in (
        "titulo_narrativo",
        "topicos_edital",
        "texto_aquecimento_markdown",
        "fontes_originais",
        "tempo_limite_segundos",
        "peso_unitario_edital",
        "questoes",
    ):
        if field not in sessao:
            errors.append(f"{sessao_nome}: campo obrigatorio '{field}' ausente.")

    # Garante que o Texto de Aquecimento nao mencione o topico excluido.
    aquecimento = str(sessao.get("texto_aquecimento_markdown", ""))
    if FORBIDDEN_TOPIC in _normalize_text(aquecimento):
        errors.append(f"{sessao_nome}.texto_aquecimento_markdown menciona 'Nocoes de Fotografia' (proibido).")

    # Valida a lista de fontes_originais (FR-010).
    fontes = sessao.get("fontes_originais")
    if not isinstance(fontes, list) or len(fontes) == 0:
        errors.append(f"{sessao_nome}.fontes_originais deve conter ao menos 1 fonte com titulo e url.")
    else:
        for i, fonte in enumerate(fontes, start=1):
            if not isinstance(fonte, dict) or not str(fonte.get("titulo", "")).strip():
                errors.append(f"{sessao_nome}.fontes_originais[{i}].titulo obrigatorio.")
            if not isinstance(fonte, dict) or not _is_valid_url(fonte.get("url")):
                errors.append(f"{sessao_nome}.fontes_originais[{i}].url deve ser http:// ou https://.")

    errors.extend(validate_questoes(sessao.get("questoes"), sessao_nome, expected_questions))
    return errors


def validate_seed_payload(payload: Any, strict_counts: bool = True) -> list[str]:
    """Valida o JSON completo de um dia de estudo (`seed_dia_XX.json`)."""
    if not isinstance(payload, dict):
        return ["Raiz do JSON deve ser um objeto."]

    errors: list[str] = []
    for root_field in ("dia", "ato", "data_prevista", "sessao_1", "sessao_2"):
        if root_field not in payload or payload[root_field] in (None, ""):
            errors.append(f"Campo raiz obrigatorio '{root_field}' ausente.")

    s1_count = 10 if strict_counts else None
    s2_count = 5 if strict_counts else None

    errors.extend(validate_session_base(payload.get("sessao_1"), "sessao_1", s1_count))
    errors.extend(validate_session_base(payload.get("sessao_2"), "sessao_2", s2_count))

    # Validacoes especificas da Sessao 2 (Radar + Proposta Discursiva).
    s2 = payload.get("sessao_2")
    if isinstance(s2, dict):
        radar = s2.get("radar_atualidades")
        if not isinstance(radar, dict):
            errors.append("sessao_2.radar_atualidades obrigatorio.")
        else:
            for rf in ("gancho_noticia", "conexao_edital", "fonte_url"):
                if not str(radar.get(rf, "")).strip():
                    errors.append(f"sessao_2.radar_atualidades.{rf} obrigatorio.")
            if not _is_valid_url(radar.get("fonte_url")):
                errors.append("sessao_2.radar_atualidades.fonte_url deve ser http:// ou https://.")

        disc = s2.get("proposta_discursiva")
        if not isinstance(disc, dict):
            errors.append("sessao_2.proposta_discursiva obrigatoria.")
        else:
            if disc.get("modo") not in {"micro_escrita", "discursiva_completa"}:
                errors.append("sessao_2.proposta_discursiva.modo deve ser 'micro_escrita' ou 'discursiva_completa'.")
            if not str(disc.get("enunciado", "")).strip():
                errors.append("sessao_2.proposta_discursiva.enunciado obrigatorio.")

    return errors


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser CLI com --help didatico e exemplos de uso (P10)."""
    epilog = """
Exemplos de uso:
  1. Validar o pacote oficial do Dia 1:
     python3 scripts/validate_seed_json.py data/seed_dia_01.json

  2. Validar um rascunho sem exigir contagem fixa de 10+5 questoes:
     python3 scripts/validate_seed_json.py --relaxed-counts rascunho.json
"""
    parser = argparse.ArgumentParser(
        description="Valida pacotes diarios seed_dia_XX.json contra as regras do Edital 001/2026-CMC.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("json_file", type=Path, help="Caminho para o arquivo seed_dia_XX.json a validar.")
    parser.add_argument(
        "--relaxed-counts",
        action="store_true",
        help="Nao exige exatamente 10 questoes na Sessao 1 e 5 na Sessao 2 (util para testes parciais).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.json_file.exists():
        print(f"ERRO: Arquivo nao encontrado: {args.json_file}", file=sys.stderr)
        return 1

    try:
        payload = json.loads(args.json_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERRO: JSON invalido em {args.json_file}: {exc}", file=sys.stderr)
        return 1

    errors = validate_seed_payload(payload, strict_counts=not args.relaxed_counts)
    if errors:
        print(f"FALHA NA VALIDACAO ({len(errors)} erro(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"OK: {args.json_file} validado com sucesso (Retificacao 01/2026 + FR-010).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

