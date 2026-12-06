// sprint.ts | Vitalia Kit v0.0.1 | 06-12-2026 06:30(GMT-04:00)
/**
 * Tipos TypeScript centrais da Sprint CMC-201.
 * Alinhados aos contratos OpenAPI 3.0 em specs/001-sprint-cmc201/contracts/.
 */

export type AlternativaLetra = "A" | "B" | "C" | "D";

export type AppStage = "PRE_SESSAO" | "BATERIA_ATIVA" | "DEBRIEFING_E_RADAR";

export type SessaoNumero = 1 | 2;

export interface FonteOriginal {
  titulo: string;
  url: string;
}

export interface Questao {
  numero: number;
  topico: string;
  enunciado: string;
  alternativas: Record<AlternativaLetra, string>;
  gabarito: AlternativaLetra;
  comentario_tecnico: string;
  fundamentacao_legal: string;
  /** Link direto para a pagina exata da fonte oficial original (FR-010). */
  fonte_url: string;
}

export interface SessaoBase {
  titulo_narrativo: string;
  topicos_edital: string[];
  texto_aquecimento_markdown: string;
  fontes_originais: FonteOriginal[];
  tempo_limite_segundos: number;
  peso_unitario_edital: number;
  questoes: Questao[];
}

export interface RadarAtualidades {
  gancho_noticia: string;
  conexao_edital: string;
  fonte_url: string;
}

export interface PropostaDiscursiva {
  modo: "micro_escrita" | "discursiva_completa";
  min_linhas: number;
  max_linhas: number;
  enunciado: string;
}

export interface Sessao2 extends SessaoBase {
  radar_atualidades: RadarAtualidades;
  proposta_discursiva: PropostaDiscursiva;
}

export interface SeedDia {
  dia: number;
  ato: string;
  data_prevista: string;
  sessao_1: SessaoBase;
  sessao_2: Sessao2;
}

export interface RespostaTelemetria {
  numero: number;
  topico: string;
  marcada: string;
  gabarito: AlternativaLetra;
  correta: boolean;
}

export interface TelemetriaDia {
  dia: number;
  sessao: SessaoNumero;
  finalizado_em: string;
  tempo_gasto_segundos: number;
  acertos: number;
  total_questoes: number;
  peso_unitario_edital: number;
  pontuacao_ponderada: number;
  respostas: RespostaTelemetria[];
  texto_discursiva?: string;
  linhas_estimadas?: number;
}

