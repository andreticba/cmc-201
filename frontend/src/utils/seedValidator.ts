// seedValidator.ts | Vitalia Kit v0.0.1 | 06-12-2026 06:32(GMT-04:00)
/**
 * Validador runtime de pacotes JSON `seed_dia_XX.json` importados pelo usuario.
 * Garante conformidade com a Retificacao n. 01/2026 e rastreabilidade FR-010.
 */

import type { SeedDia } from "../types/sprint";

const URL_REGEX = /^https?:\/\/\S+$/i;

function normalizeText(value: string): string {
  return value
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

function isValidHttpUrl(value: unknown): boolean {
  return typeof value === "string" && URL_REGEX.test(value.trim());
}

function validateSession(session: unknown, label: string): string[] {
  const errors: string[] = [];
  if (!session || typeof session !== "object") {
    return [`${label} deve ser um objeto JSON.`];
  }
  const s = session as Record<string, unknown>;

  if (typeof s.texto_aquecimento_markdown !== "string" || !s.texto_aquecimento_markdown.trim()) {
    errors.push(`${label}.texto_aquecimento_markdown obrigatorio.`);
  } else if (normalizeText(s.texto_aquecimento_markdown).includes("nocoes de fotografia")) {
    errors.push(`${label} contem topico excluido pela Retificacao 01/2026 (Nocoes de Fotografia).`);
  }

  if (!Array.isArray(s.fontes_originais) || s.fontes_originais.length === 0) {
    errors.push(`${label}.fontes_originais deve conter ao menos 1 fonte oficial (FR-010).`);
  } else {
    s.fontes_originais.forEach((f, idx) => {
      const item = f as Record<string, unknown>;
      if (!item || typeof item.titulo !== "string" || !isValidHttpUrl(item.url)) {
        errors.push(`${label}.fontes_originais[${idx + 1}] exige titulo e url http(s)://.`);
      }
    });
  }

  if (!Array.isArray(s.questoes) || s.questoes.length === 0) {
    errors.push(`${label}.questoes deve conter ao menos 1 questao.`);
  } else {
    s.questoes.forEach((q, idx) => {
      const item = q as Record<string, unknown>;
      const prefix = `${label}.questoes[${idx + 1}]`;
      if (!item || typeof item !== "object") {
        errors.push(`${prefix} invalido.`);
        return;
      }
      const alts = item.alternativas as Record<string, unknown> | undefined;
      if (!alts || Object.keys(alts).sort().join(",") !== "A,B,C,D") {
        errors.push(`${prefix}.alternativas deve conter exatamente A, B, C e D.`);
      }
      if (!["A", "B", "C", "D"].includes(String(item.gabarito))) {
        errors.push(`${prefix}.gabarito invalido.`);
      }
      if (!isValidHttpUrl(item.fonte_url)) {
        errors.push(`${prefix}.fonte_url obrigatorio com http:// ou https:// (FR-010).`);
      }
      const joined = `${item.topico ?? ""} ${item.enunciado ?? ""} ${item.comentario_tecnico ?? ""}`;
      if (normalizeText(joined).includes("nocoes de fotografia")) {
        errors.push(`${prefix} menciona 'Nocoes de Fotografia' (excluido pela Retificacao 01/2026).`);
      }
    });
  }

  return errors;
}

/**
 * Retorna lista de erros; lista vazia indica que o JSON e valido como `SeedDia`.
 */
export function validateSeedPayload(payload: unknown): string[] {
  if (!payload || typeof payload !== "object") {
    return ["Raiz do JSON deve ser um objeto."];
  }
  const p = payload as Record<string, unknown>;
  const errors: string[] = [];

  if (typeof p.dia !== "number") errors.push("Campo 'dia' deve ser numerico.");
  if (typeof p.ato !== "string" || !p.ato.trim()) errors.push("Campo 'ato' obrigatorio.");

  errors.push(...validateSession(p.sessao_1, "sessao_1"));
  errors.push(...validateSession(p.sessao_2, "sessao_2"));

  const s2 = p.sessao_2 as Record<string, unknown> | undefined;
  if (s2 && typeof s2 === "object") {
    const radar = s2.radar_atualidades as Record<string, unknown> | undefined;
    if (!radar || !isValidHttpUrl(radar.fonte_url)) {
      errors.push("sessao_2.radar_atualidades.fonte_url obrigatorio com http:// ou https://.");
    }
  }

  return errors;
}

export function assertValidSeed(payload: unknown): SeedDia {
  const errors = validateSeedPayload(payload);
  if (errors.length > 0) {
    throw new Error(errors.join(" | "));
  }
  return payload as SeedDia;
}

