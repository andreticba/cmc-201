#!/usr/bin/env python3
# generate_seed.py | Vitalia Kit v0.0.1 | 11-12-2026 17:19(GMT-04:00)
"""Orquestrador de geracao, validacao e publicacao de pacotes `seed_dia_XX.json` (P10 / P11 / P12).

Guia didatico:
--------------
1. Le o cronograma do dia em `data/cronograma_dias.json`.
2. Consulta o banco RAG (`conhecimento_cmc201`) via busca hibrida RRF (`rag_query_768.search_hybrid`),
   limitando `top_k` para caber com folga na janela de contexto do fallback Ollama local.
3. Gera o JSON estruturado no padrao Selecon via `llm_client.generate_json` (API externa + fallback Ollama).
4. Valida obrigatoriamente com `validate_seed_json.validate_seed_payload` antes de gravar.
5. Sincroniza o arquivo validado em `data/seed_dia_XX.json` e `frontend/public/data/seed_dia_XX.json`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from audit_logger import DEFAULT_AUDIT_LOG_PATH, emit_audit_event  # noqa: E402
from ingest_legislacao import load_dotenv_file  # noqa: E402
from llm_client import generate_json  # noqa: E402
from rag_query_768 import search_hybrid  # noqa: E402
from validate_seed_json import validate_seed_payload  # noqa: E402


def parse_days_arg(dia: int | None, dias: str | None) -> list[int]:
    """Resolve --dia (ex.: 2) ou --dias (ex.: 02-12) para lista ordenada de inteiros."""
    if dia is not None:
        if not 1 <= dia <= 12:
            raise ValueError("--dia deve estar entre 1 e 12.")
        return [dia]
    if dias:
        parts = [p.strip() for p in dias.split("-") if p.strip()]
        if len(parts) != 2:
            raise ValueError("--dias deve seguir o formato INICIO-FIM (ex.: 02-12).")
        start, end = int(parts[0]), int(parts[1])
        if not (1 <= start <= end <= 12):
            raise ValueError("Faixa de --dias invalida; use valores entre 1 e 12.")
        return list(range(start, end + 1))
    raise ValueError("Informe --dia ou --dias.")


def _default_rag_lookup(
    *,
    query_text: str,
    topicos: list[str],
    top_k: int,
) -> list[dict[str, Any]]:
    database_url = os.environ.get("DATABASE_URL", "")
    ollama_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    embed_model = os.environ.get("OLLAMA_EMBED_MODEL", "embeddinggemma")
    if not database_url:
        raise RuntimeError("DATABASE_URL nao configurado no .env.")
    return search_hybrid(
        query_text=query_text,
        topicos=topicos,
        top_k=top_k,
        database_url=database_url,
        ollama_url=ollama_url,
        embed_model=embed_model,
    )


def build_generation_prompt(day_cfg: dict[str, Any], rag_chunks: list[dict[str, Any]]) -> str:
    """Monta prompt estruturado ancorado nos trechos verbatim recuperados do RAG."""
    context_lines = []
    for idx, ch in enumerate(rag_chunks, start=1):
        art = ch.get("referencia_artigo") or "Trecho"
        context_lines.append(
            f"[{idx}] {ch.get('diploma_legal', '')} ({art}) | URL: {ch.get('source_url', '')}\n"
            f"{str(ch.get('conteudo', ''))[:700]}"
        )
    rag_block = "\n\n".join(context_lines)

    s1 = day_cfg["sessao_1"]
    s2 = day_cfg["sessao_2"]
    schema_example = json.dumps(
        {
            "dia": day_cfg["dia"],
            "ato": day_cfg["ato"],
            "data_prevista": day_cfg["data_prevista"],
            "sessao_1": {
                "titulo_narrativo": s1["titulo_narrativo"],
                "topicos_edital": s1["topicos_edital"],
                "texto_aquecimento_markdown": "### Titulo da Sessao 1\n\nTexto didatico completo (minimo 4 paragrafos e 1800 caracteres) explicando os artigos, prazos e conceitos-chave da base normativa para o Tecnico Legislativo...",
                "fontes_originais": [{"titulo": "Nome da norma", "url": "https://..."}],
                "tempo_limite_segundos": 1200,
                "peso_unitario_edital": 1.75,
                "questoes": [
                    {
                        "numero": 1,
                        "topico": s1["topicos_edital"][0],
                        "enunciado": "Enunciado estilo Selecon...",
                        "alternativas": {"A": "...", "B": "...", "C": "...", "D": "..."},
                        "gabarito": "A",
                        "comentario_tecnico": "Explicacao objetiva...",
                        "fundamentacao_legal": "Norma e artigo...",
                        "fonte_url": "https://...",
                    }
                ],
            },
            "sessao_2": {
                "titulo_narrativo": s2["titulo_narrativo"],
                "topicos_edital": s2["topicos_edital"],
                "texto_aquecimento_markdown": "### Titulo da Sessao 2\n\nTexto didatico completo (minimo 3 paragrafos e 1200 caracteres) explicando os artigos, prazos e regras praticas da sessao...",
                "fontes_originais": [{"titulo": "Nome da norma", "url": "https://..."}],
                "tempo_limite_segundos": 600,
                "peso_unitario_edital": 1.0,
                "questoes": [
                    {
                        "numero": 1,
                        "topico": s2["topicos_edital"][0],
                        "enunciado": "Enunciado estilo Selecon...",
                        "alternativas": {"A": "...", "B": "...", "C": "...", "D": "..."},
                        "gabarito": "B",
                        "comentario_tecnico": "Explicacao objetiva...",
                        "fundamentacao_legal": "Norma e artigo...",
                        "fonte_url": "https://...",
                    }
                ],
                "radar_atualidades": {
                    "gancho_noticia": "Fato atual conectado ao servico publico.",
                    "conexao_edital": "Relacao com o topico do edital.",
                    "fonte_url": "https://...",
                },
                "proposta_discursiva": {
                    "modo": s2["escrita_tipo"],
                    "enunciado": s2["tema_escrita"],
                },
            },
        },
        ensure_ascii=False,
        indent=2,
    )
    return (
        "Voce e um especialista da banca Instituto Selecon (Concurso CMC Cargo 201 - Tecnico Legislativo).\n"
        "Gere EXCLUSIVAMENTE um objeto JSON valido (sem markdown, sem texto extra) seguindo EXATAMENTE a estrutura de chaves abaixo.\n"
        "REGRAS OBRIGATORIAS:\n"
        "1. PROIBIDO mencionar ou gerar questoes sobre 'Nocoes de Fotografia'.\n"
        "2. sessao_1.questoes DEVE conter EXATAMENTE 10 questoes (numero 1 a 10).\n"
        "3. sessao_2.questoes DEVE conter EXATAMENTE 5 questoes (numero 1 a 5).\n"
        "4. Toda questao deve ter 4 alternativas (chaves 'A', 'B', 'C', 'D'), gabarito ('A'|'B'|'C'|'D'), comentario_tecnico, fundamentacao_legal e fonte_url comecando com https://.\n"
        "5. sessao_1.texto_aquecimento_markdown e sessao_2.texto_aquecimento_markdown DEVEM ser textos de aquecimento completos e didaticos em Markdown (minimo 4 paragrafos, ~350-500 palavras cada, com titulo ###, topicos numerados, artigos, prazos e exemplos praticos da CMC — NUNCA gere apenas uma frase curta).\n"
        "6. Use APENAS URLs reais presentes na BASE NORMATIVA abaixo.\n\n"
        f"ESQUEMA JSON OBRIGATORIO:\n{schema_example}\n\n"
        f"BASE NORMATIVA (RAG):\n{rag_block}\n"
    )


def generate_day(
    *,
    dia: int,
    cronograma_path: Path = Path("data/cronograma_dias.json"),
    data_dir: Path = Path("data"),
    public_dir: Path = Path("frontend/public/data"),
    top_k: int = 8,
    dry_run: bool = False,
    rag_fn: Callable[..., list[dict[str, Any]]] | None = None,
    llm_fn: Callable[..., dict[str, Any]] | None = None,
    log_path: Path = DEFAULT_AUDIT_LOG_PATH,
) -> dict[str, Any]:
    """Gera, valida e sincroniza o pacote `seed_dia_XX.json` de um dia especifico."""
    cronograma = json.loads(cronograma_path.read_text(encoding="utf-8"))
    day_cfg = next((d for d in cronograma.get("dias", []) if int(d["dia"]) == dia), None)
    if day_cfg is None:
        raise ValueError(f"Dia {dia} nao encontrado em {cronograma_path}.")

    all_topicos = list(dict.fromkeys(day_cfg["sessao_1"]["topicos_edital"] + day_cfg["sessao_2"]["topicos_edital"]))
    rag_lookup = rag_fn or _default_rag_lookup
    rag_chunks = rag_lookup(
        query_text=f"{day_cfg['sessao_1']['titulo_narrativo']} {day_cfg['sessao_2']['titulo_narrativo']}",
        topicos=all_topicos,
        top_k=top_k,
    )

    prompt = build_generation_prompt(day_cfg, rag_chunks)
    llm_caller = llm_fn or generate_json
    llm_resp = llm_caller(prompt, log_path=log_path)
    payload = llm_resp["data"]

    errors = validate_seed_payload(payload, strict_counts=True)
    if errors:
        emit_audit_event(
            stage="generate_seed",
            status="error",
            diploma_legal=f"seed_dia_{dia:02d}",
            source_url="https://localhost/generate_seed",
            formato="json",
            detail="; ".join(errors[:5]),
            log_path=log_path,
        )
        raise ValueError(f"Falha na validacao do seed_dia_{dia:02d}: " + "; ".join(errors))

    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if not dry_run:
        data_dir.mkdir(parents=True, exist_ok=True)
        public_dir.mkdir(parents=True, exist_ok=True)
        filename = f"seed_dia_{dia:02d}.json"
        (data_dir / filename).write_text(serialized, encoding="utf-8")
        (public_dir / filename).write_text(serialized, encoding="utf-8")

    emit_audit_event(
        stage="generate_seed",
        status="ok",
        diploma_legal=f"seed_dia_{dia:02d}",
        source_url="https://localhost/generate_seed",
        formato="json",
        metrics={
            "provider": llm_resp.get("provider_used"),
            "model": llm_resp.get("model_used"),
            "rag_chunks": len(rag_chunks),
            "dry_run": dry_run,
        },
        log_path=log_path,
    )
    return {
        "dia": dia,
        "provider_used": llm_resp.get("provider_used"),
        "model_used": llm_resp.get("model_used"),
        "dry_run": dry_run,
    }


def build_parser() -> argparse.ArgumentParser:
    """Constroi parser CLI com --help didatico e exemplos de uso (P10)."""
    epilog = """
Exemplos de uso:
  1. Validar geracao do Dia 02 sem gravar arquivos (--dry-run):
     python3 scripts/generate_seed.py --dia 2 --dry-run

  2. Gerar e sincronizar os Dias 02 a 12 em data/ e frontend/public/data/:
     python3 scripts/generate_seed.py --dias 02-12
"""
    parser = argparse.ArgumentParser(
        description="Gera, valida e sincroniza pacotes diarios seed_dia_XX.json via RAG + LLM.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--dia", type=int, default=None, help="Numero do dia (1 a 12).")
    parser.add_argument("--dias", default=None, help="Faixa de dias (ex.: 02-12).")
    parser.add_argument(
        "--cronograma",
        type=Path,
        default=Path("data/cronograma_dias.json"),
        help="Caminho do cronograma JSON (padrao: data/cronograma_dias.json).",
    )
    parser.add_argument("--top-k", type=int, default=8, help="Quantidade maxima de chunks RAG no prompt (padrao: 8).")
    parser.add_argument("--dry-run", action="store_true", help="Executa e valida sem gravar em disco.")
    parser.add_argument("--skip-existing", action="store_true", help="Pula dias cujo seed_dia_XX.json ja existe em data/.")
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv_file()
    args = build_parser().parse_args(argv)
    try:
        target_days = parse_days_arg(args.dia, args.dias)
    except ValueError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1

    for dia in target_days:
        if args.skip_existing and Path(f"data/seed_dia_{dia:02d}.json").exists():
            print(f"SKIP [seed_dia_{dia:02d}.json]: ja existe.")
            continue
        res = generate_day(
            dia=dia,
            cronograma_path=args.cronograma,
            top_k=args.top_k,
            dry_run=args.dry_run,
        )
        print(
            f"OK [seed_dia_{dia:02d}.json]: provider={res['provider_used']} "
            f"model={res['model_used']} dry_run={res['dry_run']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

