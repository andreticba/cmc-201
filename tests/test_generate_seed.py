# test_generate_seed.py | Vitalia Kit v0.0.1 | 11-12-2026 17:12(GMT-04:00)
"""Testes [TEST:NEW] para data/cronograma_dias.json e scripts/generate_seed.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_cronograma_dias_covers_all_12_days_without_forbidden_topic() -> None:
    """[TEST:NEW] Garante cobertura dos dias 1..12, topicos nao vazios e ausencia de fotografia."""
    cronograma_path = ROOT / "data" / "cronograma_dias.json"
    data = json.loads(cronograma_path.read_text(encoding="utf-8"))
    dias = data.get("dias", [])
    assert [d["dia"] for d in dias] == list(range(1, 13))

    for d in dias:
        assert d["ato"].strip()
        assert d["data_prevista"].strip()
        s1 = d["sessao_1"]
        s2 = d["sessao_2"]
        assert len(s1["topicos_edital"]) >= 1
        assert len(s2["topicos_edital"]) >= 1
        assert s1["qtd_questoes"] == 10
        assert s2["qtd_questoes"] == 5
        assert s2["escrita_tipo"] in {"micro_escrita", "discursiva_completa"}
        assert s2["tema_escrita"].strip()
        serialized = json.dumps(d, ensure_ascii=False).lower()
        assert "fotografia" not in serialized


def _build_valid_seed_payload(dia: int = 2, forbidden_topic: bool = False) -> dict:
    def _make_q(num: int) -> dict:
        enunciado = (
            "Sobre Nocoes de Fotografia institucional, assinale:"
            if (forbidden_topic and num == 1)
            else f"Questao {num} sobre legislacao aplicavel ao Cargo 201:"
        )
        return {
            "numero": num,
            "topico": "DIREITO_ADMINISTRATIVO_DL200",
            "enunciado": enunciado,
            "alternativas": {
                "A": "Alternativa A correta conforme norma.",
                "B": "Alternativa B incorreta.",
                "C": "Alternativa C incorreta.",
                "D": "Alternativa D incorreta.",
            },
            "gabarito": "A",
            "comentario_tecnico": "Comentario tecnico fundamentado.",
            "fundamentacao_legal": "Decreto-Lei n. 200/1967, art. 4o.",
            "fonte_url": "https://www.planalto.gov.br/ccivil_03/decreto-lei/del0200.htm",
        }

    return {
        "dia": dia,
        "ato": "ATO I: A Casa e o Servidor",
        "data_prevista": "2026-12-08",
        "sessao_1": {
            "titulo_narrativo": "Atos Administrativos",
            "topicos_edital": ["PROCESSO_ADMIN_9784"],
            "texto_aquecimento_markdown": "Texto de aquecimento baseado na Lei 9.784/1999.",
            "fontes_originais": [
                {"titulo": "Lei 9.784/1999", "url": "https://www.planalto.gov.br/ccivil_03/leis/l9784.htm"}
            ],
            "tempo_limite_segundos": 1200,
            "peso_unitario_edital": 1.75,
            "questoes": [_make_q(i) for i in range(1, 11)],
        },
        "sessao_2": {
            "titulo_narrativo": "Estatuto e Portugues",
            "topicos_edital": ["LC_93_2003"],
            "texto_aquecimento_markdown": "Texto de aquecimento baseado na LC 93/2003.",
            "fontes_originais": [
                {
                    "titulo": "LC 93/2003",
                    "url": "https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/C932003.html",
                }
            ],
            "tempo_limite_segundos": 600,
            "peso_unitario_edital": 1.0,
            "questoes": [_make_q(i) for i in range(1, 6)],
            "radar_atualidades": {
                "gancho_noticia": "Modernizacao administrativa no Legislativo municipal.",
                "conexao_edital": "Principios da eficiencia e publicidade.",
                "fonte_url": "https://legislativo.camaracuiaba.mt.gov.br/",
            },
            "proposta_discursiva": {
                "modo": "micro_escrita",
                "enunciado": "Explique anulacao vs revogacao.",
            },
        },
    }


def test_generate_seed_cli_help_succeeds() -> None:
    import subprocess

    script = ROOT / "scripts" / "generate_seed.py"
    res = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True, check=False)
    assert res.returncode == 0
    assert "Exemplos" in res.stdout or "exemplos" in res.stdout.lower()


def test_generate_day_blocks_invalid_llm_output_without_writing_files(tmp_path: Path) -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import generate_seed

    data_dir = tmp_path / "data"
    public_dir = tmp_path / "frontend" / "public" / "data"
    cronograma = ROOT / "data" / "cronograma_dias.json"

    def _fake_rag(**kwargs):
        return [
            {
                "diploma_legal": "Lei n. 9.784/1999",
                "referencia_artigo": "Art. 53",
                "source_url": "https://www.planalto.gov.br/ccivil_03/leis/l9784.htm",
                "conteudo": "A Administracao deve anular seus proprios atos.",
            }
        ]

    def _fake_llm_bad(prompt: str, **kwargs):
        return {"data": _build_valid_seed_payload(dia=2, forbidden_topic=True), "provider_used": "ollama", "model_used": "qwen2.5:7b"}

    import pytest

    with pytest.raises(ValueError, match="validacao"):
        generate_seed.generate_day(
            dia=2,
            cronograma_path=cronograma,
            data_dir=data_dir,
            public_dir=public_dir,
            rag_fn=_fake_rag,
            llm_fn=_fake_llm_bad,
        )

    assert not (data_dir / "seed_dia_02.json").exists()
    assert not (public_dir / "seed_dia_02.json").exists()


def test_generate_day_writes_identical_validated_files_to_data_and_public(tmp_path: Path) -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import generate_seed

    data_dir = tmp_path / "data"
    public_dir = tmp_path / "frontend" / "public" / "data"
    cronograma = ROOT / "data" / "cronograma_dias.json"

    def _fake_rag(**kwargs):
        return [
            {
                "diploma_legal": "Decreto-Lei n. 200/1967",
                "referencia_artigo": "Art. 4",
                "source_url": "https://www.planalto.gov.br/ccivil_03/decreto-lei/del0200.htm",
                "conteudo": "A Administracao Federal compreende a Administracao Direta e Indireta.",
            }
        ]

    def _fake_llm_ok(prompt: str, **kwargs):
        return {"data": _build_valid_seed_payload(dia=2, forbidden_topic=False), "provider_used": "gemini", "model_used": "gemini-2.5-flash"}

    result = generate_seed.generate_day(
        dia=2,
        cronograma_path=cronograma,
        data_dir=data_dir,
        public_dir=public_dir,
        rag_fn=_fake_rag,
        llm_fn=_fake_llm_ok,
    )

    data_file = data_dir / "seed_dia_02.json"
    pub_file = public_dir / "seed_dia_02.json"
    assert data_file.exists()
    assert pub_file.exists()
    assert data_file.read_bytes() == pub_file.read_bytes()
    assert result["provider_used"] == "gemini"
