// PreSessao.tsx | Vitalia Kit v0.0.1 | 06-12-2026 06:34(GMT-04:00)
import type { SessaoBase, SessaoNumero } from "../types/sprint";
import { formatSeconds } from "../utils/scoring";

interface PreSessaoProps {
  dia: number;
  ato: string;
  sessaoNumero: SessaoNumero;
  sessao: SessaoBase;
  onIniciarBateria: () => void;
}

/**
 * Estado PRE_SESSAO:
 * Exibe o Texto de Aquecimento e os links diretos das fontes oficiais (FR-010)
 * antes de iniciar o cronometro fechado.
 */
export function PreSessao({ dia, ato, sessaoNumero, sessao, onIniciarBateria }: PreSessaoProps) {
  const totalPontos = (sessao.questoes.length * sessao.peso_unitario_edital).toFixed(2);

  return (
    <section className="card">
      <div className="meta-row">
        <span className="badge">Dia {String(dia).padStart(2, "0")} — Sessão {sessaoNumero}</span>
        <span className="badge secondary">{ato}</span>
        <span className="badge info">Peso unitário: {sessao.peso_unitario_edital.toFixed(2)} pts</span>
      </div>

      <h2>{sessao.titulo_narrativo}</h2>

      <div className="aquecimento-box">
        {sessao.texto_aquecimento_markdown.split("\n\n").map((bloco, idx) => (
          <p key={idx}>{bloco}</p>
        ))}
      </div>

      <div className="fontes-box">
        <strong>Fontes Oficiais Originais (Conferência Direta — FR-010):</strong>
        <ul>
          {sessao.fontes_originais.map((fonte, idx) => (
            <li key={idx}>
              <a href={fonte.url} target="_blank" rel="noopener noreferrer">
                {fonte.titulo}
              </a>
            </li>
          ))}
        </ul>
      </div>

      <div className="actions-bar">
        <button type="button" className="btn-primary" onClick={onIniciarBateria}>
          Iniciar Bateria Cronometrada ({sessao.questoes.length} questões •{" "}
          {formatSeconds(sessao.tempo_limite_segundos)} • {totalPontos} pts)
        </button>
      </div>
    </section>
  );
}

