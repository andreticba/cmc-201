# test_validate_seed_json.py | Vitalia Kit v0.0.1 | 06-12-2026 06:28(GMT-04:00)
"""Testes comportamentais [TEST:NEW] para o validador scripts/validate_seed_json.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "validate_seed_json.py"


def _valid_payload() -> dict:
    """Constroi um payload minimo valido conforme seed_dia.schema.json e FR-010."""
    q_base = {
        "numero": 1,
        "topico": "T01_ESTADO_ADM",
        "enunciado": "Enunciado situacional na Camara Municipal de Cuiaba.",
        "alternativas": {"A": "Alt A", "B": "Alt B", "C": "Alt C", "D": "Alt D"},
        "gabarito": "B",
        "comentario_tecnico": "Comentario tecnico fundamentado.",
        "fundamentacao_legal": "CF/88, art. 37, caput.",
        "fonte_url": "https://www.planalto.gov.br/ccivil_03/constituicao/constituicaocompilado.htm",
    }
    return {
        "dia": 1,
        "ato": "ATO I: A Casa e o Servidor",
        "data_prevista": "2026-12-07",
        "sessao_1": {
            "titulo_narrativo": "O Mapa Institucional do Tecnico Legislativo",
            "topicos_edital": ["T01_ESTADO_ADM"],
            "texto_aquecimento_markdown": "Texto de aquecimento da Sessao 1.",
            "fontes_originais": [
                {
                    "titulo": "CF/88",
                    "url": "https://www.planalto.gov.br/ccivil_03/constituicao/constituicaocompilado.htm",
                }
            ],
            "tempo_limite_segundos": 1200,
            "peso_unitario_edital": 1.75,
            "questoes": [dict(q_base, numero=i) for i in range(1, 11)],
        },
        "sessao_2": {
            "titulo_narrativo": "Do Concurso a Estabilidade em Cuiaba",
            "topicos_edital": ["LC_93_2003"],
            "texto_aquecimento_markdown": "Texto de aquecimento da Sessao 2.",
            "fontes_originais": [
                {
                    "titulo": "LC 93/2003",
                    "url": "https://leismunicipais.com.br/estatuto-do-servidor-funcionario-publico-cuiaba-mt",
                }
            ],
            "tempo_limite_segundos": 600,
            "peso_unitario_edital": 1.0,
            "questoes": [dict(q_base, numero=i) for i in range(11, 16)],
            "radar_atualidades": {
                "gancho_noticia": "LC 609/2026 reestruturou cargos na Camara.",
                "conexao_edital": "Art. 37, II, CF/88 - concurso publico.",
                "fonte_url": "https://legislativo.camaracuiaba.mt.gov.br/",
            },
            "proposta_discursiva": {
                "modo": "micro_escrita",
                "min_linhas": 6,
                "max_linhas": 8,
                "enunciado": "Explique o principio da impessoalidade.",
            },
        },
    }


def _run_validator(tmp_path: Path, payload: dict) -> subprocess.CompletedProcess[str]:
    target = tmp_path / "seed_test.json"
    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(target)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_help_succeeds() -> None:
    """Garante P10: --help didatico executa com exit code 0."""
    res = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0
    assert "Exemplos" in res.stdout or "exemplos" in res.stdout.lower()


def test_valid_payload_passes(tmp_path: Path) -> None:
    res = _run_validator(tmp_path, _valid_payload())
    assert res.returncode == 0, res.stderr


def test_rejects_fotografia_retificacao_01(tmp_path: Path) -> None:
    """Falsificacao: Retificacao 01/2026 excluiu Nocoes de Fotografia do Cargo 201."""
    payload = _valid_payload()
    payload["sessao_1"]["questoes"][0]["enunciado"] = "Sobre Nocoes de Fotografia institucional..."
    res = _run_validator(tmp_path, payload)
    assert res.returncode != 0


def test_rejects_non_4_alternatives(tmp_path: Path) -> None:
    """Falsificacao: Selecon exige exatamente 4 alternativas (A, B, C, D)."""
    payload = _valid_payload()
    del payload["sessao_1"]["questoes"][0]["alternativas"]["D"]
    res = _run_validator(tmp_path, payload)
    assert res.returncode != 0


def test_rejects_missing_or_invalid_fonte_url(tmp_path: Path) -> None:
    """Falsificacao FR-010: Toda questao e radar exigem fonte_url http(s)://."""
    payload = _valid_payload()
    payload["sessao_2"]["questoes"][0]["fonte_url"] = "sem-url-valida"
    res = _run_validator(tmp_path, payload)
    assert res.returncode != 0

    payload2 = _valid_payload()
    payload2["sessao_1"]["fontes_originais"] = []
    res2 = _run_validator(tmp_path, payload2)
    assert res2.returncode != 0

