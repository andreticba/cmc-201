// scoring.test.ts | Vitalia Kit v0.0.1 | 06-12-2026 06:31(GMT-04:00)
import { describe, expect, it } from "vitest";
import { calculateWeightedScore, estimateHandwrittenLines } from "../src/utils/scoring";
import { validateSeedPayload } from "../src/utils/seedValidator";

describe("scoring utils [TEST:NEW]", () => {
  it("calculates weighted score with edital weights (1.75 e 1.00)", () => {
    expect(calculateWeightedScore(8, 1.75)).toBe(14.0);
    expect(calculateWeightedScore(4, 1.0)).toBe(4.0);
    expect(calculateWeightedScore(0, 1.75)).toBe(0);
  });

  it("estimates handwritten lines using 70 chars per line per paragraph", () => {
    expect(estimateHandwrittenLines("")).toBe(0);
    expect(estimateHandwrittenLines("   \n  ")).toBe(0);
    expect(estimateHandwrittenLines("a".repeat(70))).toBe(1);
    expect(estimateHandwrittenLines("a".repeat(71))).toBe(2);
    expect(estimateHandwrittenLines("Primeiro paragrafo curto.\nSegundo paragrafo curto.")).toBe(2);
  });
});

describe("seedValidator [TEST:NEW]", () => {
  it("rejects payload mentioning Nocoes de Fotografia (Retificacao 01/2026)", () => {
    const bad = {
      dia: 1,
      ato: "Ato I",
      data_prevista: "2026-12-07",
      sessao_1: {
        titulo_narrativo: "Teste",
        topicos_edital: ["T01"],
        texto_aquecimento_markdown: "Sobre Nocoes de Fotografia",
        fontes_originais: [{ titulo: "CF", url: "https://planalto.gov.br" }],
        tempo_limite_segundos: 1200,
        peso_unitario_edital: 1.75,
        questoes: [],
      },
      sessao_2: {},
    };
    const errors = validateSeedPayload(bad);
    expect(errors.length).toBeGreaterThan(0);
  });

  it("rejects questao without valid http(s) fonte_url (FR-010)", () => {
    const bad = {
      dia: 1,
      ato: "Ato I",
      data_prevista: "2026-12-07",
      sessao_1: {
        titulo_narrativo: "Teste",
        topicos_edital: ["T01"],
        texto_aquecimento_markdown: "Texto limpo",
        fontes_originais: [{ titulo: "CF", url: "https://planalto.gov.br" }],
        tempo_limite_segundos: 1200,
        peso_unitario_edital: 1.75,
        questoes: [
          {
            numero: 1,
            topico: "T01",
            enunciado: "Enunciado",
            alternativas: { A: "a", B: "b", C: "c", D: "d" },
            gabarito: "A",
            comentario_tecnico: "c",
            fundamentacao_legal: "f",
            fonte_url: "invalido",
          },
        ],
      },
      sessao_2: {
        titulo_narrativo: "T2",
        topicos_edital: ["T02"],
        texto_aquecimento_markdown: "Texto 2",
        fontes_originais: [{ titulo: "LC", url: "https://leismunicipais.com.br" }],
        tempo_limite_segundos: 600,
        peso_unitario_edital: 1.0,
        questoes: [
          {
            numero: 11,
            topico: "T02",
            enunciado: "E2",
            alternativas: { A: "a", B: "b", C: "c", D: "d" },
            gabarito: "B",
            comentario_tecnico: "c",
            fundamentacao_legal: "f",
            fonte_url: "https://leismunicipais.com.br",
          },
        ],
        radar_atualidades: {
          gancho_noticia: "n",
          conexao_edital: "c",
          fonte_url: "https://legislativo.camaracuiaba.mt.gov.br/",
        },
        proposta_discursiva: {
          modo: "micro_escrita",
          min_linhas: 6,
          max_linhas: 8,
          enunciado: "e",
        },
      },
    };
    const errors = validateSeedPayload(bad);
    expect(errors.some((e) => e.includes("fonte_url"))).toBe(true);
  });
});

