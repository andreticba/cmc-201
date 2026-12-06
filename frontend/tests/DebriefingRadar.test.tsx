// DebriefingRadar.test.tsx | Vitalia Kit v0.0.1 | 06-12-2026 06:33(GMT-04:00)
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DebriefingRadar } from "../src/components/DebriefingRadar";
import type { SeedDia } from "../src/types/sprint";

const S2_MOCK: SeedDia["sessao_2"] = {
  titulo_narrativo: "Estatuto LC 93/2003",
  topicos_edital: ["LC_93_2003"],
  texto_aquecimento_markdown: "Texto",
  fontes_originais: [{ titulo: "LC 93/2003", url: "https://leismunicipais.com.br/estatuto-do-servidor-funcionario-publico-cuiaba-mt" }],
  tempo_limite_segundos: 600,
  peso_unitario_edital: 1.0,
  questoes: [
    {
      numero: 11,
      topico: "LC_93_2003",
      enunciado: "Prazo de posse?",
      alternativas: { A: "5d", B: "15d", C: "30d", D: "45d" },
      gabarito: "C",
      comentario_tecnico: "Art. 24: 30 dias.",
      fundamentacao_legal: "LC 93/2003, art. 24",
      fonte_url: "https://leismunicipais.com.br/estatuto-do-servidor-funcionario-publico-cuiaba-mt",
    },
  ],
  radar_atualidades: {
    gancho_noticia: "LC 609/2026 modernizou a Camara.",
    conexao_edital: "Concurso publico (art. 37, II, CF/88).",
    fonte_url: "https://legislativo.camaracuiaba.mt.gov.br/",
  },
  proposta_discursiva: {
    modo: "micro_escrita",
    min_linhas: 6,
    max_linhas: 8,
    enunciado: "Escreva sobre impessoalidade.",
  },
};

describe("DebriefingRadar [TEST:NEW]", () => {
  it("renders weighted score, source links, Radar, line counter (6-8) and exports telemetry", () => {
    const onExport = vi.fn();
    render(
      <DebriefingRadar
        dia={1}
        sessaoNumero={2}
        sessao={S2_MOCK}
        respostas={{ 11: "C" }}
        tempoGastoSegundos={120}
        textoDiscursiva=""
        onChangeDiscursiva={() => {}}
        onExportTelemetria={onExport}
        onReiniciar={() => {}}
      />
    );

    expect(screen.getByText(/1\.00 \/ 1\.00 pts/i)).toBeInTheDocument();
    expect(screen.getByText(/LC 609\/2026 modernizou a Camara/i)).toBeInTheDocument();
    expect(screen.getByText(/0 linhas estimadas \(meta: 6 a 8 linhas\)/i)).toBeInTheDocument();

    const exportBtn = screen.getByRole("button", { name: /Exportar Telemetria/i });
    fireEvent.click(exportBtn);
    expect(onExport).toHaveBeenCalledTimes(1);
  });
});

