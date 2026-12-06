<!-- README.md | Vitalia Kit v0.0.1 | 06-12-2026 10:43(GMT-04:00) -->
**README.md | Vitalia Kit v0.0.1 | 06-12-2026 10:43(GMT-04:00)**

# Sprint CMC-201 — Técnico Legislativo (Câmara Municipal de Cuiabá)

Sistema de estudo reverso (*testing effect*) e preparação intensiva em **12 dias (07/12/2026 a 18/12/2026)** para o concurso da **Câmara Municipal de Cuiabá-MT** (**Edital nº 001/2026-CMC**, já atualizado pela **Retificação nº 01/2026**, Banca **Instituto Selecon**, prova em **20/12/2026**), com foco exclusivo no **Cargo 201 — Técnico Legislativo**.

Construído com arquitetura **SDD (Spec-Driven Development)** sobre o **Vitalia Kit**, combinando um **Frontend React + TypeScript offline-first** para execução imediata dos estudos com um **pipeline RAG local** em **PostgreSQL (`pgvector(768)`) + Ollama (`embeddinggemma`)** para eliminar alucinações normativas.

---

## 1. Função do Projeto

Transformar o estudo de legislação seca, Direito Administrativo/Constitucional, Processo Legislativo e Redação Oficial em uma rotina tática diária dividida em **4 Atos** e **2 Sessões Diárias**:

- **Sessão 1 (Conhecimentos Específicos — peso `1.75` pt/questão):** `10` questões inéditas no estilo literal da banca Selecon (`4` alternativas: `A`, `B`, `C`, `D`), limite de `20:00` (`1200s`).
- **Sessão 2 (Legislação Municipal, Básicas, Radar & Escrita — peso `1.00` pt/questão):** `5` questões inéditas, limite de `10:00` (`600s`), Radar de Eventos Correntes e treino de escrita (micro-escrita de `6–8` linhas ou discursiva completa de `20–30` linhas).

---

## 2. Funcionalidades Principais

### 🖥️ Aplicação Frontend (`frontend/`)
- **Máquina de Estados (`PRE_SESSAO` → `BATERIA_ATIVA` → `DEBRIEFING_E_RADAR`):**
  - **`PRE_SESSAO`:** Exibe o Texto de Aquecimento narrativo e os links diretos das fontes oficiais originais (`fontes_originais[]`).
  - **`BATERIA_ATIVA`:** Oculta o Texto de Aquecimento da interface (simulando prova fechada — item 9.2.5 do Edital) e dispara o cronômetro regressivo com travamento automático ao atingir `00:00`.
  - **`DEBRIEFING_E_RADAR`:** Exibe placar líquido ponderado (`1.75` / `1.00`), tempo médio por questão, gabarito comentado com link clicável para a fonte original de cada questão (`fonte_url`), Radar de Eventos Correntes e caixa de texto discursiva.
- **Contador Simulado de Linhas:** Estima linhas manuscritas usando `70` caracteres por linha por parágrafo (`\n`), com feedback visual para `micro_escrita` (`6–8` linhas) e `discursiva_completa` (`20–30` linhas).
- **Seletor Dia/Sessão & Importação Manual:** Carrega automaticamente `public/data/seed_dia_XX.json` (`01`–`12`), permite alternar entre Sessão 1 e 2, importar novos arquivos `.json` manualmente e trata pacotes ausentes ou inválidos sem travar a interface.
- **Persistência & Telemetria:** Salva o progresso no `localStorage` e exporta `telemetria_dia_XX_sY.json` para análise pós-prova.

### 🤖 Agentes Nativos no Vitalia Kit (`.agents/skills/`)
- `curador-narrativo`: Gera o Texto de Aquecimento e o Radar de Atualidades ancorados em `conhecimento_cmc201` e com links exatos (`fontes_originais[]`, `fonte_url`).
- `banca-selecon`: Gera baterias inéditas no estilo Selecon (`4` alternativas, inversão literal, proibição de *Noções de Fotografia*).
- `avaliador-discursiva`: Corrige textos nos critérios do Item 9.2 do Edital (`80` pts conteúdo + `20` pts formal, corte `40`, `20–30` linhas).
- `orquestrador-preditivo`: Analisa `telemetria_dia_XX.json` e aponta `2–3` subtópicos críticos para reforço no dia seguinte.

### 🧠 Pipeline RAG Local & Scripts Didáticos (`scripts/`)
- **Tabela `conhecimento_cmc201` (`scripts/init_db.sql`):**
  - Vetores de `768` dimensões (`VECTOR(768)`) com índice `HNSW` (`vector_cosine_ops`).
  - Busca textual em português (`TSVECTOR` gerado automaticamente) com índice `GIN`.
  - Deduplicação idempotente via `content_hash CHAR(64) UNIQUE` (SHA-256).
  - Rastreabilidade obrigatória via `source_url TEXT NOT NULL`, `embedding_model`, `ativo` e `metadata JSONB`.
- **Scripts Python comentados para desenvolvedores juniores (`--help` ilustrado):**
  - `scripts/validate_seed_json.py`: Valida `seed_dia_XX.json` (4 alternativas, bloqueio da Retificação nº 01/2026 e URLs `http(s)://` obrigatórias).
  - `scripts/ingest_legislacao.py`: Lê `.pdf`, `.html`, `.md` ou `.txt` de `data/fontes_legislacao/`, gera embeddings `768d` no Ollama (`/api/embed`) e faz upsert idempotente no PostgreSQL.
  - `scripts/rag_query_768.py`: Executa busca híbrida (**HNSW + FTS via Reciprocal Rank Fusion — RRF**) filtrada por `topico_edital` e `ativo = TRUE`.

---

## 3. Arquitetura & Estrutura do Repositório

```mermaid
flowchart LR
    DATA["data/seed_dia_XX.json"] --> FE["Frontend React + TS (frontend/)"]
    FE -->|"Exporta"| TEL["telemetria_dia_XX.json"]
    SKILLS["Skills Vitalia Kit (.agents/skills/)"] -->|"Gera e Valida"| DATA
    TEL --> SKILLS
    OL["Ollama Local (embeddinggemma 768d)"] -->|"Vetores"| ING["scripts/ingest_legislacao.py"]
    ING -->|"Upsert Idempotente"| PG["PostgreSQL + pgvector (conhecimento_cmc201)"]
    PG -->|"Busca Hibrida RRF"| RAG["scripts/rag_query_768.py"]
    RAG --> SKILLS
```

```text
test_concurso/
├── .env.example                          # Template de variáveis de ambiente
├── .agents/skills/                       # Skills do domínio (curador, banca, avaliador, orquestrador)
├── data/
│   ├── fontes_legislacao/                # Textos oficiais locais para ingestão (Lote 1: Cuiabá)
│   └── seed_dia_01.json                  # Pacote completo do Dia 1 (Sessão 1 + 2 + Radar)
├── docs/                                 # Documentos iniciais de planejamento e inventário de fontes
├── frontend/                             # Aplicação React + TypeScript + Vite + Vitest
│   ├── public/data/seed_dia_01.json      # Cópia servida pelo app no navegador
│   ├── src/                              # Componentes, máquina de estados, tipos e validadores
│   └── tests/                            # Testes automatizados Vitest + Testing Library
├── scripts/                              # DDL SQL e CLIs Python didáticas (--help)
├── specs/001-sprint-cmc201/              # Especificação, plano, contratos, tarefas e relatórios SDD
└── tests/                                # Testes automatizados Python (pytest)
```

---

## 4. Setup Completo (Passo a Passo)

### Pré-requisitos
- **Node.js** `>= 20` e **npm** (verificado com Node `v24.21.0` / npm `11.19.0`)
- **Python** `>= 3.11` (verificado com `3.14.4`)
- **PostgreSQL** com extensão `pgvector` habilitada (ex.: container Docker `pgvector/pgvector:pg16`)
- **Ollama** em execução (local ou container Docker)

---

### Passo 1 — Configurar Variáveis de Ambiente
Crie o arquivo `.env` na raiz a partir do template seguro `.env.example`:

```bash
cp .env.example .env
```

Edite `.env` conforme as credenciais dos seus containers:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/concurso_cmc201
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_EMBED_MODEL=embeddinggemma
```

---

### Passo 2 — Rodar o Frontend MVP (Pronto para Estudo Imediato)

```bash
cd frontend
npm install
npm test          # Executa os testes Vitest (7 testes)
npm run build     # Compila TypeScript e gera bundle de produção
npm run dev       # Inicia o servidor local em http://localhost:5173/
```

Ao abrir `http://localhost:5173/`, o **Dia 01 (Sessão 1 e Sessão 2)** será carregado automaticamente a partir de `frontend/public/data/seed_dia_01.json`.

---

### Passo 3 — Preparar o Ollama (`768d`) e o PostgreSQL (`pgvector`)

1. **Baixe o modelo de embedding recomendado no seu container Ollama:**
   ```bash
   ollama pull embeddinggemma
   ```
   *(Alternativa de contexto longo: `ollama pull qwen3-embedding:0.6b` passando `dimensions: 768` no `/api/embed`; alternativa compacta para PT-BR: `ollama pull granite-embedding:278m`.)*

2. **Crie a tabela `conhecimento_cmc201` e seus índices (`HNSW`, `GIN` e B-tree) no PostgreSQL:**
   ```bash
   psql "$DATABASE_URL" -f scripts/init_db.sql
   ```

---

### Passo 4 — Ingerir Legislação e Testar a Busca Híbrida (RAG)

1. Instale as dependências Python necessárias no seu ambiente virtual:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install "psycopg[binary]" pypdf pytest
   ```

2. Baixe os diplomas do **Lote 1 (Legislação Municipal de Cuiabá)** listados em [docs/Concurso.md](./docs/Concurso.md) para `data/fontes_legislacao/` e execute a ingestão informando a URL exata da fonte (`--source-url`):
   ```bash
   python3 scripts/ingest_legislacao.py --help

   python3 scripts/ingest_legislacao.py \
     --file data/fontes_legislacao/lc_93_2003.html \
     --bloco BASICOS \
     --topico LC_93_2003 \
     --diploma "LC n. 93/2003 (Estatuto dos Servidores de Cuiaba)" \
     --source-url "https://leismunicipais.com.br/estatuto-do-servidor-funcionario-publico-cuiaba-mt"
   ```

3. Consulte trechos recuperados por busca híbrida (semântica + textual):
   ```bash
   python3 scripts/rag_query_768.py --help

   python3 scripts/rag_query_768.py \
     --query "prazo posse exercicio exoneracao" \
     --topicos LC_93_2003 \
     --top-k 8
   ```

---

### Passo 5 — Validação de Pacotes Diários & Suíte de Testes

- **Validar um pacote `seed_dia_XX.json`:**
  ```bash
  python3 scripts/validate_seed_json.py --help
  python3 scripts/validate_seed_json.py data/seed_dia_01.json
  ```
- **Executar todos os testes Python:**
  ```bash
  pytest tests/
  ```
  *(Ou usando o ambiente do kit: `/home/andre/.vitalia-kit/.venv/bin/python3 -m pytest tests/`.)*

---

## 5. Documentação SDD do Projeto

- Especificação formal: [specs/001-sprint-cmc201/spec.md](./specs/001-sprint-cmc201/spec.md)
- Plano técnico de arquitetura: [specs/001-sprint-cmc201/plan.md](./specs/001-sprint-cmc201/plan.md)
- Modelo de dados SQL (`conhecimento_cmc201`): [specs/001-sprint-cmc201/data-model.md](./specs/001-sprint-cmc201/data-model.md)
- Tarefas e Matriz P05: [specs/001-sprint-cmc201/tasks.md](./specs/001-sprint-cmc201/tasks.md)
- Contratos JSON: [seed_dia.schema.json](./specs/001-sprint-cmc201/contracts/seed_dia.schema.json) e [telemetria_dia.schema.json](./specs/001-sprint-cmc201/contracts/telemetria_dia.schema.json)

