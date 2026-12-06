// DebriefingRadar.tsx | Vitalia Kit v0.0.1 | 06-12-2026 06:34(GMT-04:00)
import type { AlternativaLetra, Sessao2, SessaoBase, SessaoNumero } from "../types/sprint";
import { calculateWeightedScore, estimateHandwrittenLines, formatSeconds } from "../utils/scoring";

interface DebriefingRadarProps {
  dia: number;
  sessaoNumero: SessaoNumero;
  sessao: SessaoBase | Sessao2;
  respostas: Record<number, AlternativaLetra>;
  tempoGastoSegundos: number;
  textoDiscursiva: string;
  onChangeDiscursiva: (texto: string) => void;
  onExportTelemetria: () => void;
  onReiniciar: () => void;
}

function isSessao2(sessao: SessaoBase | Sessao2): sessao is Sessao2 {
  return "radar_atualidades" in sessao && "proposta_discursiva" in sessao;
}

/**
 * Estado DEBRIEFING_E_RADAR:
 * - Exibe placar ponderado do edital (1.75 ou 1.00) e comentarios tecnicos.
 * - Exibe links clicaveis para a pagina exata da fonte original (FR-010).
 * - Na Sessao 2, libera Radar de Atualidades e contador simulado de linhas.
 */
export function DebriefingRadar({
  dia,
  sessaoNumero,
  sessao,
  respostas,
  tempoGastoSegundos,
  textoDiscursiva,
  onChangeDiscursiva,
  onExportTelemetria,
  onReiniciar,
}: DebriefingRadarProps) {
  const acertos = sessao.questoes.filter((q) => respostas[q.numero] === q.gabarito).length;
  const pontosObtidos = calculateWeightedScore(acertos, sessao.peso_unitario_edital);
  const pontosMaximos = calculateWeightedScore(sessao.questoes.length, sessao.peso_unitario_edital);
  const tempoMedio = sessao.questoes.length > 0 ? Math.round(tempoGastoSegundos / sessao.questoes.length) : 0;

  const linhasEstimadas = estimateHandwrittenLines(textoDiscursiva);

  return (
    <section className="card">
      <div className="debriefing-header">
        <h2>
          Resultado Ponderado — Dia {String(dia).padStart(2, "0")} (Sessão {sessaoNumero})
        </h2>
        <div className="score-summary">
          <strong>
            {pontosObtidos.toFixed(2)} / {pontosMaximos.toFixed(2)} pts
          </strong>{" "}
          ({acertos}/{sessao.questoes.length} acertos • tempo médio: {formatSeconds(tempoMedio)}/questão)
        </div>
      </div>

      <div className="actions-bar">
        <button type="button" className="btn-primary" onClick={onExportTelemetria}>
          Exportar Telemetria (telemetria_dia_{String(dia).padStart(2, "0")}.json)
        </button>
        <button type="button" className="btn-secondary" onClick={onReiniciar}>
          Refazer Sessão
        </button>
      </div>

      {sessaoNumero === 2 && isSessao2(sessao) && (
        <div className="sessao2-extras">
          <div className="radar-box">
            <h3>Radar de Eventos Correntes</h3>
            <p>{sessao.radar_atualidades.gancho_noticia}</p>
            <p>
              <strong>Conexão com o Edital:</strong> {sessao.radar_atualidades.conexao_edital}
            </p>
            <a href={sessao.radar_atualidades.fonte_url} target="_blank" rel="noopener noreferrer">
              Conferir fonte do Radar
            </a>
          </div>

          <div className="discursiva-box">
            <h3>
              Treino de Escrita ({sessao.proposta_discursiva.modo === "micro_escrita" ? "Micro-Escrita" : "Discursiva Completa"})
            </h3>
            <p>{sessao.proposta_discursiva.enunciado}</p>
            <textarea
              rows={10}
              value={textoDiscursiva}
              onChange={(e) => onChangeDiscursiva(e.target.value)}
              placeholder="Redija seu texto aqui (~70 caracteres por linha manuscrita)..."
            />
            <p
              className={
                linhasEstimadas >= sessao.proposta_discursiva.min_linhas &&
                linhasEstimadas <= sessao.proposta_discursiva.max_linhas
                  ? "line-counter ok"
                  : "line-counter warn"
              }
            >
              {linhasEstimadas} linhas estimadas (meta: {sessao.proposta_discursiva.min_linhas} a{" "}
              {sessao.proposta_discursiva.max_linhas} linhas)
            </p>
          </div>
        </div>
      )}

      <div className="comentarios-list">
        <h3>Gabarito Comentado & Fontes Oficiais</h3>
        {sessao.questoes.map((q) => {
          const marcada = respostas[q.numero] ?? "—";
          const acertou = marcada === q.gabarito;
          return (
            <article key={q.numero} className={`comentario-item ${acertou ? "hit" : "miss"}`}>
              <p>
                <strong>Questão {q.numero}:</strong> Sua resposta: <code>{marcada}</code> | Gabarito:{" "}
                <code>{q.gabarito}</code>
              </p>
              <p>{q.comentario_tecnico}</p>
              <p className="fundamentacao">
                <strong>Fundamentação:</strong> {q.fundamentacao_legal} —{" "}
                <a href={q.fonte_url} target="_blank" rel="noopener noreferrer">
                  Conferir fonte original
                </a>
              </p>
            </article>
          );
        })}
      </div>
    </section>
  );
}

