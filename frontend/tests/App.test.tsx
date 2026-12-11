// App.test.tsx | Vitalia Kit v0.0.1 | 06-12-2026 06:33(GMT-04:00)
import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import type { SeedDia } from "../src/types/sprint";

const MOCK_SEED: SeedDia = {
  dia: 1,
  ato: "ATO I: A Casa e o Servidor",
  data_prevista: "2026-12-07",
  sessao_1: {
    titulo_narrativo: "O Mapa Institucional",
    topicos_edital: ["T01"],
    texto_aquecimento_markdown: "CONTEUDO_SECRETO_AQUECIMENTO_S1",
    fontes_originais: [{ titulo: "CF/88", url: "https://www.planalto.gov.br/ccivil_03/constituicao/constituicaocompilado.htm" }],
    tempo_limite_segundos: 1200,
    peso_unitario_edital: 1.75,
    questoes: [
      {
        numero: 1,
        topico: "T01",
        enunciado: "Qual o sentido subjetivo da Administracao?",
        alternativas: { A: "Atividade", B: "Orgaos", C: "Decreto", D: "Lei" },
        gabarito: "B",
        comentario_tecnico: "Subjetivo = quem faz.",
        fundamentacao_legal: "DL 200/1967",
        fonte_url: "https://www.planalto.gov.br/ccivil_03/decreto-lei/del0200.htm",
      },
    ],
  },
  sessao_2: {
    titulo_narrativo: "Estatuto LC 93/2003",
    topicos_edital: ["LC_93_2003"],
    texto_aquecimento_markdown: "CONTEUDO_AQUECIMENTO_S2",
    fontes_originais: [{ titulo: "LC 93/2003", url: "https://leismunicipais.com.br/estatuto-do-servidor-funcionario-publico-cuiaba-mt" }],
    tempo_limite_segundos: 600,
    peso_unitario_edital: 1.0,
    questoes: [
      {
        numero: 11,
        topico: "LC_93_2003",
        enunciado: "Qual o prazo de posse?",
        alternativas: { A: "5 dias", B: "15 dias", C: "30 dias", D: "45 dias" },
        gabarito: "C",
        comentario_tecnico: "Art. 24: 30 dias.",
        fundamentacao_legal: "LC 93/2003, art. 24",
        fonte_url: "https://leismunicipais.com.br/estatuto-do-servidor-funcionario-publico-cuiaba-mt",
      },
    ],
    radar_atualidades: {
      gancho_noticia: "LC 609/2026 na Camara de Cuiaba",
      conexao_edital: "Art. 37, II, CF/88",
      fonte_url: "https://legislativo.camaracuiaba.mt.gov.br/",
    },
    proposta_discursiva: {
      modo: "micro_escrita",
      min_linhas: 6,
      max_linhas: 8,
      enunciado: "Escreva sobre impessoalidade.",
    },
  },
};

describe("App state machine [TEST:NEW]", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.useFakeTimers();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => MOCK_SEED,
      })
    );
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("hides Texto de Aquecimento on BATERIA_ATIVA and auto-locks when timer reaches 00:00", async () => {
    await act(async () => {
      render(<App />);
    });

    expect(screen.getByText(/CONTEUDO_SECRETO_AQUECIMENTO_S1/)).toBeInTheDocument();

    const startBtn = screen.getByRole("button", { name: /Iniciar Bateria Cronometrada/i });
    fireEvent.click(startBtn);

    // Trava de consulta: Texto de Aquecimento deve sumir do DOM!
    expect(screen.queryByText(/CONTEUDO_SECRETO_AQUECIMENTO_S1/)).not.toBeInTheDocument();
    expect(screen.getByText(/20:00/)).toBeInTheDocument();

    // Avanca o cronometro ate 00:00 (1200 segundos) -> auto-lock para DEBRIEFING_E_RADAR
    await act(async () => {
      vi.advanceTimersByTime(1200 * 1000);
    });

    expect(screen.getByText(/Resultado Ponderado/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Conferir fonte original/i })).toHaveAttribute(
      "href",
      "https://www.planalto.gov.br/ccivil_03/decreto-lei/del0200.htm"
    );
  });

  it("shows explicit error banner when seed JSON fails to load without crashing UI", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
      })
    );

    await act(async () => {
      render(<App />);
    });

    expect(screen.getByRole("alert")).toHaveTextContent(/Nao foi possivel carregar/i);
  });

  it("shows friendly message when server returns HTML fallback instead of JSON [TEST:BUGFIX]", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        headers: new Headers({ "content-type": "text/html; charset=utf-8" }),
        json: async () => {
          throw new SyntaxError("Unexpected token '<', \"<!doctype \"... is not valid JSON");
        },
      })
    );

    await act(async () => {
      render(<App />);
    });

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent(/ainda nao foi gerado/i);
    expect(alert.textContent).not.toContain("Unexpected token");
  });
});

