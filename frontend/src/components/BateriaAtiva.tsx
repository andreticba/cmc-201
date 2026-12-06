// BateriaAtiva.tsx | Vitalia Kit v0.0.1 | 06-12-2026 06:34(GMT-04:00)
import { useState } from "react";
import type { AlternativaLetra, SessaoBase, SessaoNumero } from "../types/sprint";
import { formatSeconds } from "../utils/scoring";

interface BateriaAtivaProps {
  sessaoNumero: SessaoNumero;
  sessao: SessaoBase;
  segundosRestantes: number;
  respostas: Record<number, AlternativaLetra>;
  onSelecionar: (questaoNumero: number, letra: AlternativaLetra) => void;
  onFinalizar: () => void;
}

const LETRAS: AlternativaLetra[] = ["A", "B", "C", "D"];

/**
 * Estado BATERIA_ATIVA:
 * O Texto de Aquecimento NAO e renderizado aqui (modo prova fechada — item 9.2.5 do Edital).
 * O cronometro regressivo trava automaticamente ao chegar em 00:00.
 */
export function BateriaAtiva({
  sessaoNumero,
  sessao,
  segundosRestantes,
  respostas,
  onSelecionar,
  onFinalizar,
}: BateriaAtivaProps) {
  const [indiceAtual, setIndiceAtual] = useState(0);
  const questao = sessao.questoes[indiceAtual];
  const pontuacaoEmJogo = (sessao.questoes.length * sessao.peso_unitario_edital).toFixed(2);
  const travado = segundosRestantes <= 0;

  if (!questao) {
    return null;
  }

  return (
    <section className="card">
      <header className="bateria-topbar">
        <span>
          Sessão {sessaoNumero} — Questão {indiceAtual + 1}/{sessao.questoes.length}
        </span>
        <span className={segundosRestantes <= 60 ? "timer urgent" : "timer"}>
          Cronômetro: {formatSeconds(segundosRestantes)}
        </span>
        <span>Pontuação em jogo: {pontuacaoEmJogo} pts</span>
      </header>

      <div className="questao-navegacao">
        {sessao.questoes.map((q, idx) => (
          <button
            key={q.numero}
            type="button"
            className={`nav-pill ${idx === indiceAtual ? "active" : ""} ${
              respostas[q.numero] ? "answered" : ""
            }`}
            onClick={() => setIndiceAtual(idx)}
          >
            {q.numero}
          </button>
        ))}
      </div>

      <article className="questao-body">
        <p className="topico-tag">{questao.topico}</p>
        <h3>
          Questão {questao.numero}: {questao.enunciado}
        </h3>

        <div className="alternativas-list">
          {LETRAS.map((letra) => {
            const selecionada = respostas[questao.numero] === letra;
            return (
              <button
                key={letra}
                type="button"
                disabled={travado}
                className={`alternativa-btn ${selecionada ? "selected" : ""}`}
                onClick={() => onSelecionar(questao.numero, letra)}
              >
                <strong>{letra})</strong> {questao.alternativas[letra]}
              </button>
            );
          })}
        </div>
      </article>

      <footer className="actions-bar">
        <button
          type="button"
          className="btn-secondary"
          disabled={indiceAtual === 0}
          onClick={() => setIndiceAtual((i) => Math.max(0, i - 1))}
        >
          Anterior
        </button>
        <button
          type="button"
          className="btn-secondary"
          disabled={indiceAtual >= sessao.questoes.length - 1}
          onClick={() => setIndiceAtual((i) => Math.min(sessao.questoes.length - 1, i + 1))}
        >
          Próxima
        </button>
        <button type="button" className="btn-primary" onClick={onFinalizar}>
          Finalizar Bateria
        </button>
      </footer>
    </section>
  );
}

