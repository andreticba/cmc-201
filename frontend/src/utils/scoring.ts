// scoring.ts | Vitalia Kit v0.0.1 | 06-12-2026 06:32(GMT-04:00)
/**
 * Funcoes puras de pontuacao ponderada e estimativa de linhas manuscritas.
 * Manter estas funcoes puras (sem estado React) facilita testes deterministas.
 */

const CHARS_PER_HANDWRITTEN_LINE = 70;

/**
 * Calcula a nota liquida ponderada conforme os pesos do Edital 001/2026-CMC
 * (1.75 para Conhecimentos Especificos; 1.00 para Basicas/Legislacao).
 */
export function calculateWeightedScore(acertos: number, pesoUnitario: number): number {
  return Number((acertos * pesoUnitario).toFixed(2));
}

/**
 * Estima a quantidade de linhas manuscritas na folha definitiva da Selecon.
 *
 * Regra acordada (FR-004 / AMB-002):
 * - Texto vazio (ou apenas espacos) retorna 0 linhas.
 * - Caso contrario, divide por quebras de paragrafo (`\n`) e soma
 *   `Math.max(1, Math.ceil(paragrafo.length / 70))` para cada paragrafo.
 */
export function estimateHandwrittenLines(text: string): number {
  if (!text.trim()) {
    return 0;
  }
  const paragraphs = text.split("\n");
  return paragraphs.reduce((total, paragraph) => {
    const trimmed = paragraph.trimEnd();
    if (trimmed.length === 0) {
      return total + 1;
    }
    return total + Math.max(1, Math.ceil(trimmed.length / CHARS_PER_HANDWRITTEN_LINE));
  }, 0);
}

/**
 * Formata segundos restantes para MM:SS (ex.: 1200 -> "20:00").
 */
export function formatSeconds(totalSeconds: number): string {
  const safe = Math.max(0, Math.floor(totalSeconds));
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

