<!-- research-brainstorming.md | Vitalia Kit v0.0.1 | 05-12-2026 21:08(GMT-04:00) -->
**research-brainstorming.md | Vitalia Kit v0.0.1 | 05-12-2026 21:08(GMT-04:00)**

# Síntese de Concepção — Sprint CMC-201 (Técnico Legislativo)

## 1. Resumo Executivo da Intenção Acordada

Construir o sistema de estudo reverso (*testing effect*) para o concurso da **Câmara Municipal de Cuiabá-MT (Edital nº 001/2026-CMC, Retificação nº 01/2026, Cargo 201 — Técnico Legislativo, Banca Instituto Selecon, prova em 20/12/2026)**, estruturado nativamente sobre o **Vitalia Kit** (`.agents/skills/` e governança SDD/P01–P16).

Devido ao início do ciclo de estudos de 12 dias em **07/12/2026**, acordou-se uma entrega em **duas trilhas paralelas**:
1. **MVP Imediato (pronto para 07/12/2026):** Frontend React + TypeScript operando sobre pacotes diários em JSON (`data/seed_dia_XX.json`), com máquina de estados (`PRE_SESSAO` → `BATERIA_ATIVA` → `DEBRIEFING_E_RADAR`), cronômetro regressivo rígido, trava de consulta durante a bateria, placar ponderado do edital (`1.75` para Específicos; `1.00` para Legislação/Básicas), contador simulado de linhas para discursiva (20–30 linhas) e exportação/persistência local de `telemetria_dia_XX.json`.
2. **Trilha Paralela (Grounding RAG & Agentes no Kit):** Evolução das skills especializadas dentro do Vitalia Kit (`curador-narrativo`, `banca-selecon`, `avaliador-discursiva`, `orquestrador-preditivo`) conectadas à infraestrutura local já existente do usuário (**PostgreSQL + `pgvector(768)`** e **Ollama**), priorizando no Lote 1 a ingestão da **Legislação Municipal de Cuiabá** (Lei Orgânica, Regimento Interno Res. nº 08/2016, LC nº 93/2003, LC nº 235/2011 + LC nº 609/2026).

---

## 2. Delimitação Estruturada de Escopo

### ✅ In-Scope (Nesta Iteração)
- **Frontend MVP (React + TypeScript):**
  - Carregamento de `data/seed_dia_XX.json` (incluindo `seed_dia_01.json` já estruturado para 07/12).
  - Fluxo de 2 sessões diárias com 3 estados (`PRE_SESSAO`, `BATERIA_ATIVA`, `DEBRIEFING_E_RADAR`).
  - Cronômetro regressivo (`1200s` na Sessão 1 com 10 questões; `600s` na Sessão 2 com 5 questões) e trava de consulta ao Texto de Aquecimento no estado `BATERIA_ATIVA`.
  - Cálculo de placar líquido ponderado (`1.75` Específicos / `1.00` Básicas-Legislação), Radar de Atualidades e caixa de texto com contador de linhas (~65–75 caracteres/linha) para micro-escrita/discursiva.
  - Persistência em `localStorage` e exportação de `telemetria_dia_XX.json` + texto discursivo para submissão ao agente corretor no Vitalia Kit.
- **Agentes & Governança no Vitalia Kit (`.agents/skills/`):**
  - Criação/adaptação das skills `curador-narrativo`, `banca-selecon`, `avaliador-discursiva` e `orquestrador-preditivo` a partir dos modelos em [Concurso.md](../../docs/Concurso.md), respeitando as regras da Retificação nº 01/2026 (exclusão de *Noções de Fotografia*).
  - Uso dos contratos JSON estritos (`seed_dia_XX.json`, `telemetria_dia_XX.json`, `ajuste_dia_seguinte.json`).
- **Infraestrutura RAG Local (Trilha Paralela):**
  - Schema `conhecimento_cmc201` em PostgreSQL com `VECTOR(768)` e índice HNSW (`vector_cosine_ops`).
  - Embeddings de 768 dimensões via **Ollama local** (modelo principal recomendado: `embeddinggemma` com 768d nativas e contexto de 2K tokens; alternativas validadas: `qwen3-embedding:0.6b` com `dimensions: 768` via `/api/embed` ou `granite-embedding:278m` / `nomic-embed-text-v2-moe`).
  - Ingestão prioritária Lote 1: Legislação Municipal de Cuiabá, seguida por leis federais e `docs_sintese/`.

### 🚧 Ideias Estacionadas (Out of Scope)
- Backend HTTP em tempo real (FastAPI/Node) acoplado ao frontend para chamadas síncronas de LLM na primeira entrega (07/12).
- Suporte a outros cargos do Edital nº 001/2026-CMC além do **Cargo 201 (Técnico Legislativo)**.
- Autenticação multi-usuário, deploy em nuvem pública ou banco de dados remoto.
- Geração batch via script CLI autônomo antes da validação das skills no Vitalia Kit.

---

## 3. Engenharia Reversa Funcional em 3 Camadas (Adequação dos Planos Iniciais)

| Camada | Diagnóstico sobre `docs/Concurso.md` e `docs/Planejamento de Estudos.pdf` |
| :--- | :--- |
| **Intenção Pura a Preservar** | Método de estudo reverso em 4 Atos / 12 dias (07/12 a 18/12) com 2 sessões diárias: Texto de Aquecimento → Bateria Selecon Cronometrada (4 alternativas) → Radar de Atualidades & Discursiva (80 pts conteúdo + 20 pts formal, corte 40, 20–30 linhas), fundamentado em `pgvector(768)` sem alucinação normativa e respeitando a Retificação nº 01/2026. |
| **Legado a Purgar** | Árvore antiga `GEMINI.md` + `.agent/{rules,skills,workflows}/` descrita nos exemplos de [Concurso.md](../../docs/Concurso.md), cronograma antigo de 10 dias (prova 13/12) e tópico removido *Noções de Fotografia*; acoplamento exclusivo a `text-embedding-004` sem suporte ao container Ollama local do usuário. |
| **Contrato do Consumidor** | Skills nativas no **Vitalia Kit** (`.agents/skills/`), governança SDD/P01–P16, schemas JSON limpos para `seed_dia_XX.json` / `telemetria_dia_XX.json` / correção discursiva, e tabela `conhecimento_cmc201` (`VECTOR(768)`) compatível com `embeddinggemma` (768d) no Ollama local. |

---

## 4. Requisitos de Domínio, Critérios de Sucesso e Matriz P05

### Requisitos & Guardrails de Domínio
- **Conformidade Edital nº 001/2026-CMC (Retificação nº 01/2026):** Prova em 20/12/2026; 40 questões específicas (`× 1.75 = 70 pts`), 30 básicas/gerais (`× 1.00 = 30 pts`), discursiva de 20–30 linhas (`100 pts`, 80 conteúdo + 20 formal, corte 40); exclusão total de *Noções de Fotografia*.
- **Grounding Legislativo Estrito (P03 + Anti-Alucinação):** Toda citação de prazos, quóruns ou artigos municipais deve ser ancorada nos textos oficiais ingeridos ou validados.
- **Hardware-Agnostic Embedding Contract (P11):** Padronização em `VECTOR(768)` tanto no modelo local do Ollama (`embeddinggemma` ou equivalente 768d) quanto na tabela `conhecimento_cmc201`.

### Critérios de Sucesso (Preliminares)
1. **SC-01:** Candidato consegue abrir o frontend React/TS em 07/12 com `seed_dia_01.json` carregado, percorrer `PRE_SESSAO` → `BATERIA_ATIVA` (com texto oculto e cronômetro ativo) → `DEBRIEFING_E_RADAR`, e exportar `telemetria_dia_01.json`.
2. **SC-02:** Todas as 4 skills do domínio (`curador-narrativo`, `banca-selecon`, `avaliador-discursiva`, `orquestrador-preditivo`) estruturadas em `.agents/skills/` seguindo os schemas JSON estritos e regras do Edital Consolidado.
3. **SC-03:** Pipeline de ingestão em PostgreSQL `pgvector(768)` utilizando Ollama local validado inicialmente sobre o Lote 1 (Legislação Municipal de Cuiabá).

### Enquadramento Preliminar na Matriz P05
- `[TEST:NEW]` — Criação do aplicativo Frontend React/TS (máquina de estados, cronômetro, trava de consulta, cálculo de placar ponderado e contador de linhas), validadores de schema JSON (`seed_dia_XX.json`, `telemetria_dia_XX.json`) e pipeline de ingestão/consulta `pgvector(768)` com Ollama.

---

## 5. Rastro Forense de Pesquisa (P03)

- **Relatório Auditável (`PASS`, 13/13 fontes HTTP 200):** [GROUNDING_AUDIT.md](../../.vitalia/memory/data_storage/research/ollama-embeddings-768d-pt-rag/GROUNDING_AUDIT.md)
- **Handoff Reverso:** [cfac79e9-dea7-4c3e-bf5d-ef116042f830.json](../../.vitalia/memory/data_storage/handoffs/cfac79e9-dea7-4c3e-bf5d-ef116042f830.json)
- **Fontes Principais Verificadas (HTTP 200):**
  - `https://ollama.com/library/embeddinggemma` e `https://gemma.ai/models/embeddinggemma/` (768d nativo, 2K contexto, 100+ idiomas)
  - `https://ollama.com/library/qwen3-embedding` e `https://raw.githubusercontent.com/ollama/ollama/main/docs/api.md` (32K contexto, parâmetro `dimensions: 768` em `/api/embed`)
  - `https://ollama.com/library/granite-embedding` e `https://ollama.com/library/nomic-embed-text-v2-moe` (768d nativo, suporte multilíngue/PT)
- **Fontes Base do Projeto (Workspace):**
  - [Concurso.md](../../docs/Concurso.md)
  - [Planejamento de Estudos.pdf](../../docs/Planejamento%20de%20Estudos.pdf)

