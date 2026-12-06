# test_domain_skills.py | Vitalia Kit v0.0.1 | 06-12-2026 06:35(GMT-04:00)
"""Testes [TEST:NEW] para as 4 skills nativas do dominio CMC-201 em .agents/skills/."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / ".agents" / "skills"

EXPECTED_SKILLS = [
    "curador-narrativo",
    "banca-selecon",
    "avaliador-discursiva",
    "orquestrador-preditivo",
]


def test_all_four_skills_have_valid_headers_and_guardrails() -> None:
    for name in EXPECTED_SKILLS:
        skill_file = SKILLS_DIR / name / "SKILL.md"
        assert skill_file.exists(), f"Skill ausente: {skill_file}"
        text = skill_file.read_text(encoding="utf-8")
        assert f"name: {name}" in text
        assert "Vitalia Kit v0.0.1" in text
        assert "(GMT-04:00)" in text
        assert "Noções de Fotografia" in text or "Nocoes de Fotografia" in text  # Regra de proibicao explicita


def test_banca_selecon_and_curador_require_pgvector_and_fonte_url() -> None:
    curador = (SKILLS_DIR / "curador-narrativo" / "SKILL.md").read_text(encoding="utf-8")
    banca = (SKILLS_DIR / "banca-selecon" / "SKILL.md").read_text(encoding="utf-8")
    assert "conhecimento_cmc201" in curador
    assert "fontes_originais" in curador
    assert "conhecimento_cmc201" in banca
    assert "fonte_url" in banca


def test_avaliador_discursiva_has_item_9_2_json_keys() -> None:
    avaliador = (SKILLS_DIR / "avaliador-discursiva" / "SKILL.md").read_text(encoding="utf-8")
    for key in ("nota_conteudo_80", "nota_formal_20", "nota_total_100", "aprovado_corte_40"):
        assert key in avaliador

