<!-- Relatório de Inspeção - tasks.md | Vitalia Kit v0.0.1 | 06-12-2026 06:26(GMT-04:00) -->
**Relatório de Inspeção - tasks.md | Vitalia Kit v0.0.1 | 06-12-2026 06:26(GMT-04:00)**

# Relatório de Inspeção Red Team — `tasks.md` (`001-sprint-cmc201`) — Reinspeção Pós-FR-010

**Artefatos Auditados:** `specs/001-sprint-cmc201/tasks.md`, `spec.md`, `plan.md`  
**Perfil:** Red Team Constitucional Vitalia (`P00`–`P16` + `P05` Falsificação Comportamental)

---

## 1. Auditoria Tarefa por Tarefa (Gatekeeper de Falsificação P05)

| Tarefa | Modalidade P05 | Cenário de Falsificação Auditado | Veto Testes Rasos (`is_file()`) | Veredito |
| :--- | :---: | :--- | :---: | :---: |
| **T001** (`validate_seed_json.py` + `.env.example`) | `[TEST:NEW]` | Rejeita `"Noções de Fotografia"`, `3` alternativas e payload sem `fonte_url` / `fontes_originais` HTTP/HTTPS; `--help` (`exit 0`). | Sem testes rasos | ✅ `PASS` |
| **T002** (`data/seed_dia_01.json`) | `[TEST:NEW]` | Validação real via `validate_seed_json.py` e `seed_dia.schema.json` (10+5 questões, links exatos das fontes). | Sem testes rasos | ✅ `PASS` |
| **T003** (Scaffold `frontend/` Vite+React+TS+Vitest) | `[TEST:NEW]` | Compilação TS estrita (`npm run build`) e execução real do runner `npm test`. | Sem testes rasos | ✅ `PASS` |
| **T004** (`scoring.ts` + `seedValidator.ts`) | `[TEST:NEW]` | Placar ponderado (`14.00`), fórmula `70` chars/parágrafo (`0`, `2`), rejeição de fotografia, alt `!= 4` e fontes ausentes. | Sem testes rasos | ✅ `PASS` |
| **T005** (`App.tsx`, `PreSessao`, `BateriaAtiva`) | `[TEST:NEW]` | Remoção do texto de aquecimento do DOM, `vi.useFakeTimers()` travando após `1200s`, banner de erro em JSON inválido. | Sem testes rasos | ✅ `PASS` |
| **T006** (`DebriefingRadar.tsx`, links, `localStorage`, Export) | `[TEST:NEW]` | Placar líquido, links clicáveis de fonte original, `radar_atualidades`, faixas `6–8` vs `20–30`, `localStorage` e export `telemetria_dia_XX.json`. | Sem testes rasos | ✅ `PASS` |
| **T007** (4 Skills em `.agents/skills/`) | `[TEST:NEW]` | Validação de frontmatter YAML, cabeçalho P04, `conhecimento_cmc201`, proibição de fotografia e chaves JSON. | Sem testes rasos | ✅ `PASS` |
| **T008** (`scripts/init_db.sql` `conhecimento_cmc201`) | `[TEST:NEW]` | Verificação de `VECTOR(768)`, `source_url TEXT NOT NULL`, `content_hash CHAR(64) UNIQUE`, `tsv`, `ativo`, `HNSW`, `GIN`, B-tree e `CHECK`. | Sem testes rasos | ✅ `PASS` |
| **T009** (`scripts/ingest_legislacao.py`) | `[TEST:NEW]` | Hash SHA-256 determinístico, rejeição de vetor `!= 768`, SQL parametrizado `ON CONFLICT DO NOTHING`, `--help`. | Sem testes rasos | ✅ `PASS` |
| **T010** (`scripts/rag_query_768.py`) | `[TEST:NEW]` | Rejeição de vetor `!= 768`, query híbrida RRF parametrizada (`%s`) retornando `source_url`, `--help`. | Sem testes rasos | ✅ `PASS` |

---

## 2. Veredito Final & Portão HITL Soberano

- **Veredito:** **`PASS`** (`10/10` tarefas aprovadas, `0` bloqueios).
