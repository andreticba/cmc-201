// App.tsx | Vitalia Kit v0.0.1 | 06-12-2026 06:34(GMT-04:00)
import { useEffect, useState, type ChangeEvent } from "react";
import { BateriaAtiva } from "./components/BateriaAtiva";
import { DebriefingRadar } from "./components/DebriefingRadar";
import { PreSessao } from "./components/PreSessao";
import type { AlternativaLetra, AppStage, SeedDia, SessaoNumero, TelemetriaDia } from "./types/sprint";
import { calculateWeightedScore, estimateHandwrittenLines } from "./utils/scoring";
import { assertValidSeed } from "./utils/seedValidator";

const STORAGE_PREFIX = "sprint_cmc201_v1";

function storageKey(dia: number, sessao: SessaoNumero): string {
  return `${STORAGE_PREFIX}_dia_${String(dia).padStart(2, "0")}_s${sessao}`;
}

/**
 * Componente raiz da Sprint CMC-201.
 * Gerencia selecao de Dia (01-12) e Sessao (1 ou 2), maquina de estados,
 * cronometro regressivo com auto-lock, importacao manual de JSON e localStorage.
 */
export default function App() {
  const [dia, setDia] = useState<number>(1);
  const [sessaoNumero, setSessaoNumero] = useState<SessaoNumero>(1);
  const [seed, setSeed] = useState<SeedDia | null>(null);
  const [erroCarga, setErroCarga] = useState<string | null>(null);

  const [stage, setStage] = useState<AppStage>("PRE_SESSAO");
  const [respostas, setRespostas] = useState<Record<number, AlternativaLetra>>({});
  const [segundosRestantes, setSegundosRestantes] = useState<number>(1200);
  const [textoDiscursiva, setTextoDiscursiva] = useState<string>("");

  const sessaoAtiva = seed ? (sessaoNumero === 1 ? seed.sessao_1 : seed.sessao_2) : null;

  // Carrega public/data/seed_dia_XX.json ao trocar de dia.
  useEffect(() => {
    let cancelled = false;
    const diaPad = String(dia).padStart(2, "0");

    async function loadSeed() {
      setErroCarga(null);
      try {
        const resp = await fetch(`/data/seed_dia_${diaPad}.json`);
        if (!resp.ok) {
          throw new Error(
            resp.status === 404
              ? `Pacote do Dia ${diaPad} ainda nao foi gerado.`
              : `HTTP ${resp.status}`
          );
        }
        const contentType = resp.headers?.get?.("content-type") ?? "";
        if (contentType && !contentType.toLowerCase().includes("application/json")) {
          throw new Error(`Pacote do Dia ${diaPad} ainda nao foi gerado.`);
        }
        const raw = await resp.json();
        const valid = assertValidSeed(raw);
        if (!cancelled) {
          setSeed(valid);
        }
      } catch (err) {
        if (!cancelled) {
          setSeed(null);
          setErroCarga(
            `Nao foi possivel carregar o pacote do Dia ${diaPad} (/data/seed_dia_${diaPad}.json). Use "Importar JSON" ou verifique o arquivo. (${err instanceof Error ? err.message : "erro"})`
          );
        }
      }
    }

    loadSeed();
    return () => {
      cancelled = true;
    };
  }, [dia]);

  // Restaura progresso salvo no localStorage ao mudar dia/sessao/seed.
  useEffect(() => {
    if (!sessaoAtiva) return;
    const saved = localStorage.getItem(storageKey(dia, sessaoNumero));
    if (saved) {
      try {
        const parsed = JSON.parse(saved) as {
          stage?: AppStage;
          respostas?: Record<number, AlternativaLetra>;
          segundosRestantes?: number;
          textoDiscursiva?: string;
        };
        setStage(parsed.stage ?? "PRE_SESSAO");
        setRespostas(parsed.respostas ?? {});
        setSegundosRestantes(parsed.segundosRestantes ?? sessaoAtiva.tempo_limite_segundos);
        setTextoDiscursiva(parsed.textoDiscursiva ?? "");
        return;
      } catch {
        // Ignora cache corrompido
      }
    }
    setStage("PRE_SESSAO");
    setRespostas({});
    setSegundosRestantes(sessaoAtiva.tempo_limite_segundos);
    setTextoDiscursiva("");
  }, [dia, sessaoNumero, sessaoAtiva]);

  // Persiste estado no localStorage.
  useEffect(() => {
    if (!sessaoAtiva) return;
    localStorage.setItem(
      storageKey(dia, sessaoNumero),
      JSON.stringify({ stage, respostas, segundosRestantes, textoDiscursiva })
    );
  }, [dia, sessaoNumero, stage, respostas, segundosRestantes, textoDiscursiva, sessaoAtiva]);

  // Cronometro regressivo durante BATERIA_ATIVA com auto-lock em 00:00.
  useEffect(() => {
    if (stage !== "BATERIA_ATIVA") return;
    const timerId = window.setInterval(() => {
      setSegundosRestantes((prev) => {
        if (prev <= 1) {
          setStage("DEBRIEFING_E_RADAR");
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timerId);
  }, [stage]);

  const handleImportJson = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const parsed = assertValidSeed(JSON.parse(text));
      setSeed(parsed);
      setDia(parsed.dia);
      setErroCarga(null);
      setStage("PRE_SESSAO");
    } catch (err) {
      setErroCarga(
        `Arquivo JSON invalido: ${err instanceof Error ? err.message : "erro desconhecido"}`
      );
    }
  };

  const handleExportTelemetria = () => {
    if (!seed || !sessaoAtiva) return;
    const tempoGasto = Math.max(0, sessaoAtiva.tempo_limite_segundos - segundosRestantes);
    const respostasLista = sessaoAtiva.questoes.map((q) => {
      const marcada = respostas[q.numero] ?? "";
      return {
        numero: q.numero,
        topico: q.topico,
        marcada,
        gabarito: q.gabarito,
        correta: marcada === q.gabarito,
      };
    });
    const acertos = respostasLista.filter((r) => r.correta).length;
    const telemetria: TelemetriaDia = {
      dia: seed.dia,
      sessao: sessaoNumero,
      finalizado_em: new Date().toISOString(),
      tempo_gasto_segundos: tempoGasto,
      acertos,
      total_questoes: sessaoAtiva.questoes.length,
      peso_unitario_edital: sessaoAtiva.peso_unitario_edital,
      pontuacao_ponderada: calculateWeightedScore(acertos, sessaoAtiva.peso_unitario_edital),
      respostas: respostasLista,
      ...(sessaoNumero === 2
        ? {
            texto_discursiva: textoDiscursiva,
            linhas_estimadas: estimateHandwrittenLines(textoDiscursiva),
          }
        : {}),
    };

    const blob = new Blob([JSON.stringify(telemetria, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `telemetria_dia_${String(seed.dia).padStart(2, "0")}_s${sessaoNumero}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  };

  return (
    <main className="container">
      <header className="app-header">
        <div>
          <h1>Sprint CMC-201 — Técnico Legislativo</h1>
          <p className="subtitle">Edital nº 001/2026-CMC • Banca Selecon • Prova: 20/12/2026</p>
        </div>
        <div className="controls">
          <label>
            Dia:
            <select value={dia} onChange={(e) => setDia(Number(e.target.value))}>
              {Array.from({ length: 12 }, (_, idx) => idx + 1).map((d) => (
                <option key={d} value={d}>
                  Dia {String(d).padStart(2, "0")}
                </option>
              ))}
            </select>
          </label>
          <div className="tabs">
            <button
              type="button"
              className={sessaoNumero === 1 ? "tab active" : "tab"}
              onClick={() => setSessaoNumero(1)}
            >
              Sessão 1 (Específicos)
            </button>
            <button
              type="button"
              className={sessaoNumero === 2 ? "tab active" : "tab"}
              onClick={() => setSessaoNumero(2)}
            >
              Sessão 2 (Legislação + Discursiva)
            </button>
          </div>
          <label className="import-btn">
            Importar JSON
            <input type="file" accept=".json,application/json" onChange={handleImportJson} hidden />
          </label>
        </div>
      </header>

      {erroCarga && (
        <div role="alert" className="error-banner">
          {erroCarga}
        </div>
      )}

      {seed && sessaoAtiva && stage === "PRE_SESSAO" && (
        <PreSessao
          dia={seed.dia}
          ato={seed.ato}
          sessaoNumero={sessaoNumero}
          sessao={sessaoAtiva}
          onIniciarBateria={() => {
            setSegundosRestantes(sessaoAtiva.tempo_limite_segundos);
            setStage("BATERIA_ATIVA");
          }}
        />
      )}

      {seed && sessaoAtiva && stage === "BATERIA_ATIVA" && (
        <BateriaAtiva
          sessaoNumero={sessaoNumero}
          sessao={sessaoAtiva}
          segundosRestantes={segundosRestantes}
          respostas={respostas}
          onSelecionar={(num, letra) => setRespostas((prev) => ({ ...prev, [num]: letra }))}
          onFinalizar={() => setStage("DEBRIEFING_E_RADAR")}
        />
      )}

      {seed && sessaoAtiva && stage === "DEBRIEFING_E_RADAR" && (
        <DebriefingRadar
          dia={seed.dia}
          sessaoNumero={sessaoNumero}
          sessao={sessaoAtiva}
          respostas={respostas}
          tempoGastoSegundos={sessaoAtiva.tempo_limite_segundos - segundosRestantes}
          textoDiscursiva={textoDiscursiva}
          onChangeDiscursiva={setTextoDiscursiva}
          onExportTelemetria={handleExportTelemetria}
          onReiniciar={() => {
            setRespostas({});
            setSegundosRestantes(sessaoAtiva.tempo_limite_segundos);
            setStage("PRE_SESSAO");
          }}
        />
      )}
    </main>
  );
}

