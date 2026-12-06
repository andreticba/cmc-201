<!-- tasks.md | Vitalia Kit v0.0.1 | 05-12-2026 21:45(GMT-04:00) -->
**tasks.md | Vitalia Kit v0.0.1 | 05-12-2026 21:45(GMT-04:00)**

# Decomposição Atômica de Tarefas — Sprint CMC-201 (`001-sprint-cmc201`)

**Especificação:** [spec.md](./spec.md) | **Plano:** [plan.md](./plan.md) | **Modelo de Dados:** [data-model.md](./data-model.md)

---

## Fase 1 — Fundação, Contratos & Pacote Dia 1 (MVP 07/12)

- [x] **T001 [US3] [TEST:NEW] Criar template `.env.example`, `.gitignore` e script `scripts/validate_seed_json.py` com `--help` didático**
  - **Arquivos:** `.env.example`, `.gitignore`, `scripts/validate_seed_json.py`, `tests/test_validate_seed_json.py`
  - **Rastreabilidade:** `FR-006`, `FR-009`, `FR-010`, `SC-002`, `SC-004`
  - **Cenário de Falsificação Comportamental:** Em `tests/test_validate_seed_json.py`, executar `validate_seed_json.py` contra um payload com `"Noções de Fotografia"`, um payload com apenas `3` alternativas (`A`, `B`, `C`), e um payload sem `fonte_url` / `fontes_originais` HTTP/HTTPS válidos, além de invocar `--help`; na Red Phase, os testes falham por ausência do validador e por não rejeitarem o tópico excluído ou fontes ausentes.
  - **Critério de Conclusão:** `pytest tests/test_validate_seed_json.py` passa 100% e `python3 scripts/validate_seed_json.py --help` retorna `exit code 0`.

- [x] **T002 [US3] [TEST:NEW] Gerar e validar `data/seed_dia_01.json` completo (Sessão 1: 10 questões + Sessão 2: 5 questões + Radar + Micro-Escrita + links exatos das fontes)**
  - **Arquivos:** `data/seed_dia_01.json`
  - **Rastreabilidade:** `FR-006`, `FR-010`, `SC-002`
  - **Cenário de Falsificação Comportamental:** Submeter `data/seed_dia_01.json` ao `scripts/validate_seed_json.py` e ao schema `specs/001-sprint-cmc201/contracts/seed_dia.schema.json`; na ausência do arquivo ou com contagem incorreta de questões (`!= 10` na Sessão 1 ou `!= 5` na Sessão 2) ou menção proibida a fotografia, a validação retorna `exit code != 0`.
  - **Critério de Conclusão:** `python3 scripts/validate_seed_json.py data/seed_dia_01.json` retorna `exit code 0`.

---

## Fase 2 — Frontend React + TypeScript (Trilha 1 — Entrega 07/12)

- [x] **T003 [US1] [US2] [TEST:NEW] Inicializar projeto Vite + React + TypeScript + Vitest em `frontend/` e copiar `seed_dia_01.json` para `frontend/public/data/`**
  - **Arquivos:** `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/types/sprint.ts`, `frontend/public/data/seed_dia_01.json`
  - **Rastreabilidade:** `FR-001`, `FR-006`, `SC-001`
  - **Cenário de Falsificação Comportamental:** Executar `npm test` em `frontend/` verificando a tipagem estrita e a disponibilidade do runner Vitest; na Red Phase (sem projeto inicializado), o comando falha.
  - **Critério de Conclusão:** `npm run build` e `npm test` executam com `exit code 0` em `frontend/`.

- [x] **T004 [P] [US1] [US2] [TEST:NEW] Implementar utilitários puros de pontuação ponderada, contador de linhas (`70` chars/parágrafo) e validação runtime de seed**
  - **Arquivos:** `frontend/src/utils/scoring.ts`, `frontend/src/utils/seedValidator.ts`, `frontend/tests/scoring.test.ts`
  - **Rastreabilidade:** `FR-003`, `FR-004`, `FR-006`, `SC-001`
  - **Cenário de Falsificação Comportamental:** Testar `calculateWeightedScore` (`8/10` acertos × `1.75` = `14.00`), `estimateHandwrittenLines` (`""` → `0`; parágrafo de `71` chars → `2` linhas; `2` parágrafos curtos → `2` linhas) e `validateSeedPayload` (rejeita `"Noções de Fotografia"` e alternativas `!= 4`); na Red Phase, os testes falham por ausência das funções ou cálculo incorreto.
  - **Critério de Conclusão:** `npm test` aprova todos os casos de borda em `scoring.test.ts`.

- [x] **T005 [US1] [TEST:NEW] Implementar máquina de estados (`PRE_SESSAO` → `BATERIA_ATIVA` → `DEBRIEFING_E_RADAR`), seletor Dia/Sessão, importação JSON e cronômetro com trava de consulta**
  - **Arquivos:** `frontend/src/App.tsx`, `frontend/src/components/PreSessao.tsx`, `frontend/src/components/BateriaAtiva.tsx`, `frontend/tests/App.test.tsx`
  - **Rastreabilidade:** `FR-001`, `FR-002`, `SC-001`
  - **Cenário de Falsificação Comportamental:** Teste de integração em `App.test.tsx`: (1) clicar em `"Iniciar Bateria Cronometrada"` remove o Texto de Aquecimento do DOM; (2) avançar `vi.useFakeTimers()` por `1200s` transiciona automaticamente para `DEBRIEFING_E_RADAR` e impede alteração de respostas; (3) JSON inválido/ausente exibe banner de erro sem travar a interface. Na Red Phase, todas as asserções falham.
  - **Critério de Conclusão:** `npm test` aprova integralmente `App.test.tsx`.

- [x] **T006 [US2] [TEST:NEW] Implementar `DebriefingRadar.tsx` com placar ponderado, links de fonte original, contador de linhas (`6–8` vs `20–30`), `localStorage` e exportação de `telemetria_dia_XX.json`**
  - **Arquivos:** `frontend/src/components/DebriefingRadar.tsx`, `frontend/tests/DebriefingRadar.test.tsx`
  - **Rastreabilidade:** `FR-003`, `FR-004`, `FR-005`, `FR-010`, `SC-001`
  - **Cenário de Falsificação Comportamental:** Testar em `DebriefingRadar.test.tsx`: (1) exibição de placar líquido e comentários técnicos após bateria; (2) na Sessão 2, exibição do `radar_atualidades` e indicador visual de faixa (`micro_escrita` `6–8` vs `discursiva_completa` `20–30`); (3) persistência em `localStorage` e geração do JSON de `telemetria_dia_XX.json` válido. Na Red Phase, os testes falham.
  - **Critério de Conclusão:** `npm test` e `npm run build` em `frontend/` passam 100%.

---

## Fase 3 — Skills Nativas no Vitalia Kit (`.agents/skills/`)

- [x] **T007 [P] [US4] [TEST:NEW] Criar as 4 skills do domínio no Vitalia Kit (`curador-narrativo`, `banca-selecon`, `avaliador-discursiva`, `orquestrador-preditivo`) com cabeçalho P04 e guardrails da Retificação nº 01/2026**
  - **Arquivos:** `.agents/skills/curador-narrativo/SKILL.md`, `.agents/skills/banca-selecon/SKILL.md`, `.agents/skills/avaliador-discursiva/SKILL.md`, `.agents/skills/orquestrador-preditivo/SKILL.md`, `tests/test_domain_skills.py`
  - **Rastreabilidade:** `FR-007`, `SC-002`
  - **Cenário de Falsificação Comportamental:** Em `tests/test_domain_skills.py`, validar o frontmatter YAML (`name`, `description`), cabeçalho P04 de 2 linhas, referência à tabela `conhecimento_cmc201` (`768d`), proibição explícita de `"Noções de Fotografia"` e presença das chaves JSON obrigatórias de saída (`nota_conteudo_80`, `nota_formal_20`, `aprovado_corte_40`, etc.); na Red Phase, os testes falham.
  - **Critério de Conclusão:** `pytest tests/test_domain_skills.py` passa 100%.

---

## Fase 4 — Pipeline RAG Local (`PostgreSQL pgvector(768)` + `Ollama`)

- [x] **T008 [US5] [TEST:NEW] Criar DDL `scripts/init_db.sql` da tabela `conhecimento_cmc201` aprimorada e pasta `data/fontes_legislacao/`**
  - **Arquivos:** `scripts/init_db.sql`, `data/fontes_legislacao/.gitkeep`, `tests/test_init_db_sql.py`
  - **Rastreabilidade:** `FR-008`, `SC-003`
  - **Cenário de Falsificação Comportamental:** Em `tests/test_init_db_sql.py`, validar que o SQL define `VECTOR(768)`, `content_hash CHAR(64) NOT NULL UNIQUE`, coluna gerada `tsv` em `'portuguese'`, `ativo BOOLEAN`, índices `HNSW`, `GIN` e B-tree `(ativo, bloco, topico_edital)` e `CHECK (bloco IN ('BASICOS', 'GERAIS', 'ESPECIFICOS'))`; na Red Phase, o teste falha.
  - **Critério de Conclusão:** `pytest tests/test_init_db_sql.py` passa 100% (e DDL executa sem erros no PostgreSQL caso disponível).

- [x] **T009 [US5] [TEST:NEW] Implementar `scripts/ingest_legislacao.py` didático (chunking, SHA-256 `content_hash`, Ollama `/api/embed` 768d e upsert idempotente)**
  - **Arquivos:** `scripts/ingest_legislacao.py`, `tests/test_ingest_legislacao.py`
  - **Rastreabilidade:** `FR-008`, `FR-009`, `SC-003`, `SC-004`
  - **Cenário de Falsificação Comportamental:** Em `tests/test_ingest_legislacao.py` (com mocks de HTTP Ollama e conexão `psycopg`), validar: (1) geração determinística de `content_hash` SHA-256; (2) rejeição explícita se Ollama retornar vetor com dimensão `!= 768`; (3) uso de SQL parametrizado com `ON CONFLICT (content_hash) DO NOTHING`; (4) `--help` retorna `exit code 0`. Na Red Phase, os testes falham.
  - **Critério de Conclusão:** `pytest tests/test_ingest_legislacao.py` passa 100% e `python3 scripts/ingest_legislacao.py --help` retorna `exit code 0`.

- [x] **T010 [US5] [TEST:NEW] Implementar `scripts/rag_query_768.py` didático (busca híbrida FTS + HNSW via RRF filtrada por `topico_edital` e `ativo = TRUE`)**
  - **Arquivos:** `scripts/rag_query_768.py`, `tests/test_rag_query_768.py`
  - **Rastreabilidade:** `FR-008`, `FR-009`, `SC-003`, `SC-004`
  - **Cenário de Falsificação Comportamental:** Em `tests/test_rag_query_768.py`, validar: (1) rejeição de query vetorial com dimensão `!= 768`; (2) construção segura de query híbrida RRF com parâmetros vinculados (`%s`, sem f-string em valores); (3) `--help` retorna `exit code 0`. Na Red Phase, os testes falham.
  - **Critério de Conclusão:** `pytest tests/test_rag_query_768.py` passa 100% e `python3 scripts/rag_query_768.py --help` retorna `exit code 0`.

---

## Matriz de Rastreabilidade (`FR-xxx` / `SC-xxx` ↔ Tarefas)

| Requisito / Critério | Tarefas Associadas |
| :--- | :--- |
| `FR-001` (Máquina de estados, seletor Dia/Sessão, erro) | `T003`, `T005` |
| `FR-002` (Trava de consulta e auto-lock por timer) | `T005` |
| `FR-003` (Placar ponderado e comentários técnicos) | `T004`, `T006` |
| `FR-004` (Radar + contador 70 chars/linha por parágrafo) | `T004`, `T006` |
| `FR-005` (`localStorage` + export `telemetria_dia_XX.json`) | `T006` |
| `FR-006` (`seed_dia_01.json` + validação de contrato) | `T001`, `T002`, `T003`, `T004` |
| `FR-007` (4 skills nativas no Vitalia Kit) | `T007` |
| `FR-008` (Tabela `conhecimento_cmc201` + busca híbrida) | `T008`, `T009`, `T010` |
| `FR-009` (Scripts didáticos P10, `.env`, Ollama 768d) | `T001`, `T009`, `T010` |
| `FR-010` (Link direto para página exata da fonte original) | `T001`, `T002`, `T004`, `T005`, `T006`, `T007`, `T008`, `T009`, `T010` |
| `SC-001`..`SC-004` | Cobertos integralmente por `T001`..`T010` |

