<!-- plan.md | Vitalia Kit v0.0.1 | 05-12-2026 21:39(GMT-04:00) -->
**plan.md | Vitalia Kit v0.0.1 | 05-12-2026 21:39(GMT-04:00)**

# Plano Técnico de Arquitetura — Sprint CMC-201

**Feature:** `specs/001-sprint-cmc201`  
**Especificação:** [spec.md](./spec.md)  
**Rastro P03:** [GROUNDING_AUDIT.md](../../.vitalia/memory/data_storage/research/ollama-embeddings-768d-pt-rag/GROUNDING_AUDIT.md)

---

## 1. Diagrama de Arquitetura de Componentes (P16)

```mermaid
flowchart TD
    subgraph UI["Frontend React + TypeScript (frontend/)"]
        LOADER["SeedLoader (public/data/seed_dia_XX.json + Import JSON)"]
        SM["StateMachine (PRE_SESSAO -> BATERIA_ATIVA -> DEBRIEFING_E_RADAR)"]
        TIMER["CountdownTimer (1200s S1 / 600s S2 + Auto-Lock)"]
        DISC["DiscursivaCounter (70 chars/linha por paragrafo)"]
        STORE["LocalStorage + Exportador telemetria_dia_XX.json"]
    end

    subgraph KIT["Vitalia Kit (.agents/skills/)"]
        SK1["curador-narrativo/SKILL.md"]
        SK2["banca-selecon/SKILL.md"]
        SK3["avaliador-discursiva/SKILL.md"]
        SK4["orquestrador-preditivo/SKILL.md"]
    end

    subgraph SCRIPTS["Scripts Python Didaticos (scripts/)"]
        VAL["validate_seed_json.py (--help P10)"]
        ING["ingest_legislacao.py (Ollama + pgvector)"]
        RAG["rag_query_768.py (Busca Hibrida RRF)"]
    end

    subgraph INFRA["Containers Locais (.env)"]
        OL["Ollama (POST /api/embed - embeddinggemma 768d)"]
        PG["PostgreSQL + pgvector(768) (conhecimento_cmc201)"]
    end

    LOADER --> SM
    SM --> TIMER
    SM --> DISC
    SM --> STORE
    VAL -->|"Valida contrato"| LOADER
    ING -->|"Gera embeddings 768d"| OL
    ING -->|"Upsert idempotente (content_hash)"| PG
    RAG -->|"FTS + HNSW (RRF)"| PG
    RAG -->|"Contexto verificado"| SK1
    RAG -->|"Artigos recuperados"| SK2
    SK1 --> VAL
    SK2 --> VAL
```

---

## 2. Estrutura de Diretórios Planejada

```text
test_concurso/
├── .env.example                          # Template seguro de variáveis (P06/P11)
├── .agents/skills/
│   ├── curador-narrativo/SKILL.md        # Agente 1: Texto de Aquecimento + Radar
│   ├── banca-selecon/SKILL.md            # Agente 2: Questões cronometradas 4 alt.
│   ├── avaliador-discursiva/SKILL.md     # Agente 3: Correção Item 9.2 (80+20)
│   └── orquestrador-preditivo/SKILL.md   # Agente 4: Análise D+1 e ajuste_dia_seguinte
├── data/
│   ├── fontes_legislacao/                # Arquivos locais Lote 1 (.pdf/.html/.md/.txt)
│   ├── seed_dia_01.json                  # Pacote completo Dia 1 (Sessão 1 + 2 + Radar)
│   └── .gitkeep
├── frontend/                             # Aplicação React + TypeScript + Vite
│   ├── public/data/seed_dia_01.json      # Cópia servida estaticamente no MVP 07/12
│   ├── src/
│   │   ├── types/sprint.ts               # Tipos TS alinhados aos contratos OpenAPI 3.0
│   │   ├── utils/scoring.ts              # Placar ponderado (1.75 / 1.00) e contador 70ch/linha
│   │   ├── utils/seedValidator.ts        # Validação runtime de JSON importado
│   │   ├── components/                   # PreSessao, BateriaAtiva, DebriefingRadar
│   │   └── App.tsx                       # Máquina de estados, seletor Dia/Sessão, localStorage
│   └── tests/                            # Testes Vitest + Testing Library
├── scripts/                              # CLI Python didáticos (P10 + comentários juniores)
│   ├── init_db.sql                       # DDL tabela conhecimento_cmc201 + índices
│   ├── validate_seed_json.py             # Validador estrito de seed_dia_XX.json
│   ├── ingest_legislacao.py              # Ingestão Lote 1 com Ollama (768d) + Postgres
│   └── rag_query_768.py                  # Busca híbrida (FTS + HNSW via RRF)
└── tests/                                # Testes pytest para scripts Python
```

---

## 3. Test Depth Agreement (TDA — Matriz P05)

| Componente | Modalidade P05 | Profundidade Mínima Exigida | Ferramental |
| :--- | :--- | :--- | :--- |
| `frontend/src/utils/scoring.ts` & `seedValidator.ts` | `[TEST:NEW]` | Unitários: placar ponderado (`1.75`/`1.00`), fórmula `70` chars/linha por parágrafo (`0`, `6–8`, `20–30`), rejeição de `"Noções de Fotografia"` e alternativas `!= 4`. | `Vitest` |
| `frontend/src/App.tsx` (Máquina de Estados & Timer) | `[TEST:NEW]` | Integração de UI (caixa-preta): transição `PRE_SESSAO` → `BATERIA_ATIVA` (oculta Texto de Aquecimento do DOM), `vi.useFakeTimers()` até `00:00` (trava opções e vai para `DEBRIEFING_E_RADAR`), fallback de erro para JSON ausente/inválido. | `Vitest` + `@testing-library/react` |
| `scripts/validate_seed_json.py` | `[TEST:NEW]` | Caixa-preta CLI: `exit 0` para `data/seed_dia_01.json`, `exit != 0` para payload com `"Noções de Fotografia"` ou estrutura inválida, e `--help` funcional. | `pytest` |
| `scripts/ingest_legislacao.py` & `rag_query_768.py` | `[TEST:NEW]` | Unitários/Mocked DB+Ollama: cálculo determinístico de `content_hash`, rejeição de embedding `!= 768`, queries SQL parametrizadas, e `--help` funcional (`exit 0`). | `pytest` |

---

## 4. Contratos de Dados & CLI (P10 / P11)

- **Schemas OpenAPI 3.0.3 Limpo (sem `$schema`, sem `title` na raiz, sem `additionalProperties: false`):**
  - [seed_dia.schema.json](./contracts/seed_dia.schema.json)
  - [telemetria_dia.schema.json](./contracts/telemetria_dia.schema.json)
- **Modelo de Dados Relacional + Vetorial:** [data-model.md](./data-model.md)
- **Padrão Didático Obrigatório (P10 + Solicitação do Usuário):**
  - Todos os scripts em `scripts/` implementam `argparse` com `--help` ilustrado com exemplos reais.
  - Docstrings de módulo e função + comentários explicativos em linguagem clara para desenvolvedores juniores (explicando *por que* usar `content_hash`, *como* funciona `VECTOR(768)` e *por que* queries parametrizadas evitam SQL Injection).

---

## 5. Verificação Constitucional Integral

| Princípio | Status | Evidência / Mecanismo de Cumprimento |
| :--- | :---: | :--- |
| **P00** Purpose Arbiter | ✅ | Foco no bem-estar e preparação realista do candidato sem sobrecarga cognitiva. |
| **P01** SDD Pipeline | ✅ | Seguindo rigorosamente `brainstorming -> route -> architect -> specify -> clarify -> plan -> tasks -> implement`. |
| **P02** User-Centric Impact | ✅ | 5 vetores declarados em `spec.md` (local-first, privacidade, validação estrita). |
| **P03** Grounding | ✅ | Modelos Ollama (`embeddinggemma`, `qwen3-embedding:0.6b`, etc.) verificados via `vitalia-researcher` em `GROUNDING_AUDIT.md`. |
| **P04** Timestamp GMT-04:00 | ✅ | Cabeçalhos Vitalia Kit v0.0.1 em todos os artefatos criados. |
| **P05** TDD & Falsificação | ✅ | TDA definido acima com cenários de caixa-preta e falsificação. |
| **P06** Secrets Governance | ✅ | Credenciais apenas em `.env` (ignorado no git), `.env.example` versionado. |
| **P07** Privacy Data Vault | ✅ | Dados do candidato mantidos localmente (`localStorage` + `data/`). |
| **P08** Minimum Privilege | ✅ | Skills e scripts atuam estritamente sobre o escopo da feature. |
| **P10** Didactics-First | ✅ | `--help` com exemplos e comentários didáticos para juniores em 100% dos scripts. |
| **P11** Hardware-Agnostic | ✅ | Modelos e URLs via `.env`; contratos em OpenAPI 3.0.3 limpo. |
| **P12** Agent Security | ✅ | Validação estrita de JSON/inputs e SQL 100% parametrizado (`psycopg`). |
| **P13** API Safety Gate | ✅ | Sem exposição de API pública nesta iteração (frontend estático + CLI local). |
| **P15** Observability | ✅ | Logs estruturados nos scripts Python de ingestão e consulta RAG. |
| **P16** Artifact Integrity | ✅ | Mermaid com labels entre aspas duplas e edições atômicas. |

