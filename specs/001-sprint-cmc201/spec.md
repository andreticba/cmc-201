<!-- spec.md | Vitalia Kit v0.0.1 | 05-12-2026 21:27(GMT-04:00) -->
**spec.md | Vitalia Kit v0.0.1 | 05-12-2026 21:27(GMT-04:00)**

# Especificação Comportamental — Sprint CMC-201 (Cargo 201: Técnico Legislativo)

**Feature:** `specs/001-sprint-cmc201`  
**Base de Concepção:** [research-brainstorming.md](./research-brainstorming.md)  
**Rastro P03:** [GROUNDING_AUDIT.md](../../.vitalia/memory/data_storage/research/ollama-embeddings-768d-pt-rag/GROUNDING_AUDIT.md)

---

## 1. Visão Geral & Propósito (P00)

Sistema multi-agente de estudo reverso (*testing effect*) voltado à preparação intensiva de 12 dias (07/12/2026 a 18/12/2026) para o concurso da **Câmara Municipal de Cuiabá-MT (Edital nº 001/2026-CMC, Retificação nº 01/2026, Cargo 201 — Técnico Legislativo, Banca Instituto Selecon, prova em 20/12/2026)**.

A solução combina:
1. **Trilha 1 (MVP Imediato para 07/12/2026):** Aplicação web frontend (React + TypeScript) *offline-first* operando sobre pacotes JSON (`data/seed_dia_XX.json`), com máquina de estados, cronômetro regressivo rígido, trava de consulta, placar ponderado do edital, contador simulado de linhas para discursiva e exportação de telemetria (`telemetria_dia_XX.json`).
2. **Trilha 2 (Agentes no Vitalia Kit & RAG Local):** Quatro skills nativas em `.agents/skills/` (`curador-narrativo`, `banca-selecon`, `avaliador-discursiva`, `orquestrador-preditivo`) e pipeline Python didático (P10) conectado ao **PostgreSQL (`pgvector(768)`)** e **Ollama local (`embeddinggemma`, 768d nativas)**, priorizando a ingestão da Legislação Municipal de Cuiabá.

---

## 2. Declaração de Impacto ao Usuário Final (P02 — 5 Vetores)

| Vetor P02 | Impacto e Mitigação na Sprint CMC-201 |
| :--- | :--- |
| **1. Multi-Tenancy** | **Não aplicável nesta iteração.** O sistema opera em modo local monousuário (estação do candidato). |
| **2. RBAC** | **Não aplicável nesta iteração.** Sem perfis remotos ou controle de acesso multiusuário. |
| **3. Privacidade / LGPD (P07)** | **Baixo risco, isolamento local.** Respostas, telemetria e rascunhos discursivos permanecem exclusivamente no `localStorage` do navegador e em arquivos locais (`data/`), sem transmissão automática a serviços externos. |
| **4. Performance** | **Alta responsividade.** Frontend carrega pacotes `seed_dia_XX.json` localmente (`< 50 ms`). Consultas ao PostgreSQL utilizam pré-filtro B-tree (`ativo, bloco, topico_edital`) combinado com índice `HNSW` (`vector_cosine_ops`) e `GIN` (`tsv`). |
| **5. Input Validation (P12)** | **Validação estrita de contratos.** Arquivos `seed_dia_XX.json` e `telemetria_dia_XX.json` são validados por schema antes do consumo; scripts Python validam dimensões (`768`), sanitizam entradas e evitam interpolação SQL insegura (uso exclusivo de queries parametrizadas). |

---

## 3. User Stories Priorizadas & Cenários BDD (Given / When / Then)

### US-01 [P1 — MVP 07/12]: Fluxo de Estudo Cronometrado com Trava de Consulta
**Como** candidato ao Cargo 201, **quero** ler o Texto de Aquecimento antecipadamente e iniciar a bateria cronometrada com o texto oculto, **para** simular com fidelidade a condição de prova fechada (item 9.2.5 do Edital) e treinar gestão de tempo.

- **Cenário BDD 1.1 (Transição `PRE_SESSAO` → `BATERIA_ATIVA`):**
  - **Given** que a aplicação carregou `seed_dia_01.json` na Sessão 1 (`10` questões, `1200` segundos, peso `1.75`) no estado `PRE_SESSAO`, com o Texto de Aquecimento visível;
  - **When** o usuário aciona o botão **"Iniciar Bateria Cronometrada"**;
  - **Then** o estado muda para `BATERIA_ATIVA`, o Texto de Aquecimento é removido/ocultado da interface, e o cronômetro regressivo inicia a contagem a partir de `20:00` (`1200s`).
- **Cenário BDD 1.2 (Travamento Automático por Tempo Esgotado):**
  - **Given** que a sessão está em `BATERIA_ATIVA`;
  - **When** o cronômetro atinge `00:00` ou o usuário clica em **"Finalizar Bateria"**;
  - **Then** as seleções de alternativas são travadas imediatamente, o estado muda para `DEBRIEFING_E_RADAR` e o placar ponderado (`acertos × peso_unitario_edital`) + comentários técnicos são exibidos.

### US-02 [P1 — MVP 07/12]: Treino Discursivo com Contador de Linhas e Exportação de Telemetria
**Como** candidato na Sessão 2, **quero** visualizar o Radar de Atualidades, redigir minha resposta com contador de linhas simulado (20 a 30 linhas) e exportar a telemetria do dia, **para** submeter meu desempenho e texto à correção oficial no Vitalia Kit.

- **Cenário BDD 2.1 (Contador Simulado de Linhas na Sessão 2):**
  - **Given** que o usuário concluiu a bateria da Sessão 2 e está no estado `DEBRIEFING_E_RADAR`;
  - **When** digita na caixa de texto discursiva;
  - **Then** o sistema calcula e exibe em tempo real a estimativa de linhas manuscritas (~65–75 caracteres por linha) sinalizando visualmente quando o texto está abaixo de 20 linhas, dentro da faixa ideal (20–30 linhas) ou acima de 30 linhas.
- **Cenário BDD 2.2 (Persistência Local e Exportação de `telemetria_dia_XX.json`):**
  - **Given** que o usuário finalizou a bateria e/ou preencheu a discursiva;
  - **When** aciona **"Exportar Telemetria"**, ou recarrega a página;
  - **Then** o estado salvo em `localStorage` é restaurado e o arquivo `telemetria_dia_XX.json` baixado contém respostas, tempo por questão, placar ponderado e texto discursivo em JSON válido.

### US-03 [P1 — MVP 07/12]: Pacote Inicial (`seed_dia_01.json`) e Validação de Contrato
**Como** desenvolvedor/candidato, **quero** que o pacote `data/seed_dia_01.json` já esteja disponível e validado contra as regras do Edital Consolidado, **para** iniciar os estudos na segunda-feira `07/12/2026` sem atrito.

- **Cenário BDD 3.1 (Rejeição de Conteúdo Excluído pela Retificação nº 01/2026):**
  - **Given** um arquivo `seed_dia_XX.json` submetido ao validador;
  - **When** qualquer questão ou tópico mencionar `"Noções de Fotografia"` ou possuir quantidade de alternativas diferente de `4` (`A`, `B`, `C`, `D`);
  - **Then** o validador retorna erro explícito (`exit code != 0`) bloqueando o arquivo inválido.

### US-04 [P2 — Trilha Paralela]: Skills Especializadas Nativas no Vitalia Kit
**Como** usuário do Vitalia Kit, **quero** dispor das 4 skills do domínio (`curador-narrativo`, `banca-selecon`, `avaliador-discursiva`, `orquestrador-preditivo`) em `.agents/skills/`, **para** gerar os dias seguintes, corrigir discursivas nos critérios do Item 9.2 e ajustar o foco do dia seguinte.

- **Cenário BDD 4.1 (Correção Discursiva nos Critérios do Item 9.2):**
  - **Given** um texto submetido à skill `avaliador-discursiva`;
  - **When** a avaliação é executada;
  - **Then** a saída retorna JSON estrito contendo `nota_conteudo_80` (`0..80`), `nota_formal_20` (`0..20`), `nota_total_100`, `aprovado_corte_40` (`>= 40`), `falhas_conceituais_detectadas`, `correcoes_gramaticais` e `versao_reescrita_padrao_ouro`.

### US-05 [P2 — Trilha Paralela]: Ingestão Idempotente e Busca Híbrida em `conhecimento_cmc201`
**Como** engenheiro/desenvolvedor júnior mantendo o projeto, **quero** scripts Python amplamente comentados e didáticos para ingerir e consultar a legislação no PostgreSQL `pgvector(768)` via Ollama (`embeddinggemma`), **para** eliminar alucinações normativas com facilidade de manutenção.

- **Cenário BDD 5.1 (Deduplicação Idempotente & Busca Híbrida):**
  - **Given** o banco PostgreSQL com a tabela `conhecimento_cmc201` (incluindo `content_hash`, `tsv` e `embedding VECTOR(768)`) e o Ollama servindo `embeddinggemma`;
  - **When** o script de ingestão é executado duas vezes sobre o mesmo diploma municipal (ex.: `LC 93/2003`);
  - **Then** a segunda execução não duplica registros (`ON CONFLICT (content_hash) DO NOTHING`) e a consulta híbrida (FTS + HNSW via RRF) retorna trechos ativos (`ativo = TRUE`) com sua respectiva `referencia_artigo`.

---

## 4. Requisitos Funcionais (`FR-xxx`) & Critérios de Sucesso (`SC-xxx`)

### Requisitos Funcionais
- **FR-001:** O frontend DEVE implementar a máquina de estados `PRE_SESSAO` → `BATERIA_ATIVA` → `DEBRIEFING_E_RADAR` para as Sessões 1 (`10` questões, `1200s`, peso `1.75`) e 2 (`5` questões, `600s`, peso `1.00`), com seletor de Dia (`01` a `12`) e abas `Sessão 1` / `Sessão 2` carregando `public/data/seed_dia_XX.json`, além de um botão complementar para importação manual de arquivo `.json` e exibição de estado de erro explícito na UI caso o pacote esteja ausente ou inválido (sem travar a navegação).
- **FR-002:** Durante `BATERIA_ATIVA`, o frontend DEVE ocultar/remover o Texto de Aquecimento da visualização e travar as respostas automaticamente ao zerar o cronômetro ou ao acionar "Finalizar Bateria".
- **FR-003:** No estado `DEBRIEFING_E_RADAR`, o frontend DEVE calcular e exibir o placar ponderado (`acertos × peso_unitario_edital`), tempo médio por questão e comentários técnicos/fundamentação legal com link clicável (`fonte_url`) para a página exata da fonte original.
- **FR-004:** Na Sessão 2 (`DEBRIEFING_E_RADAR`), o frontend DEVE exibir o `radar_atualidades` e uma caixa de texto com contador simulado de linhas usando a fórmula determinística de `70` caracteres por linha por parágrafo (`0` se vazio; caso contrário, soma de `Math.max(1, Math.ceil(paragrafo.length / 70))` para cada linha separada por `\n`), operando no modo definido em `seed_dia_XX.json` (`"micro_escrita"` para faixa `6–8` linhas ou `"discursiva_completa"` para faixa `20–30` linhas).
- **FR-005:** O frontend DEVE persistir o estado da sessão no `localStorage` e permitir exportar `telemetria_dia_XX.json`.
- **FR-006:** O repositório DEVE incluir `data/seed_dia_01.json` completo (Sessão 1 + Sessão 2 + Radar) validado por script Python (`scripts/validate_seed_json.py`).
- **FR-007:** O sistema DEVE definir as 4 skills nativas em `.agents/skills/` (`curador-narrativo`, `banca-selecon`, `avaliador-discursiva`, `orquestrador-preditivo`) aderentes ao Edital Consolidado (Retificação nº 01/2026, sem *Noções de Fotografia*).
- **FR-008:** O banco PostgreSQL DEVE provisionar a tabela aprimorada `conhecimento_cmc201` com `embedding VECTOR(768)`, coluna `tsv` (`TSVECTOR GENERATED ALWAYS AS ... STORED`), `content_hash CHAR(64) UNIQUE`, `chunk_index`, `source_url`, `embedding_model`, `ativo`, `metadata JSONB`, `ingested_at` e índices `HNSW`, `GIN` e B-tree `(ativo, bloco, topico_edital)`.
- **FR-009:** Os scripts Python de validação, ingestão e consulta RAG (`scripts/`) DEVEM conter `--help` didático com exemplos (P10), docstrings completas e comentários passo a passo voltados a desenvolvedores juniores, lendo credenciais e modelos via `.env` (`DATABASE_URL`, `OLLAMA_BASE_URL`, `OLLAMA_EMBED_MODEL` — com `.env.example` versionado conforme P06/P11), ingerindo arquivos locais (`.pdf`, `.html`, `.md`, `.txt`) de `data/fontes_legislacao/` e chamando `Ollama` (`embeddinggemma`, 768d) via `POST /api/embed`.
- **FR-010 (Rastreabilidade Direta da Fonte Original):** Todo conteúdo produzido para estudo (Textos de Aquecimento via `fontes_originais[]`, Radar de Atualidades via `fonte_url`, e cada Questão via `fonte_url`) DEVE conter URL explícita (`http://` ou `https://`) apontando para a página exata da fonte oficial original de onde a informação foi extraída, renderizada como link clicável na UI e exigida pelo validador e pela coluna `source_url TEXT NOT NULL` da tabela `conhecimento_cmc201`.

### Critérios de Sucesso Mensuráveis
- **SC-001:** Execução completa da Sessão 1 e Sessão 2 no frontend com `seed_dia_01.json` (incluindo ocultação do texto em `BATERIA_ATIVA`, travamento ao zerar timer e exportação de `telemetria_dia_01.json` válido), comprovada por testes automatizados de UI/estado.
- **SC-002:** Validador `scripts/validate_seed_json.py` aprova `data/seed_dia_01.json` (`exit code 0`) e rejeita payloads com `Noções de Fotografia`, alternativas != 4 ou campos ausentes (`exit code != 0`).
- **SC-003:** `conhecimento_cmc201` criada e testada com ingestão idempotente do Lote 1 (Legislação Municipal) e consulta híbrida retornando resultados em `768` dimensões.
- **SC-004:** 100% dos scripts Python em `scripts/` executam `--help` com sucesso (`exit code 0`) e contêm comentários didáticos documentados.

---

## 5. Matriz Preliminar de Verificação Comportamental (P05)

| Alvo / Componente | Modalidade P05 | Cenário de Falsificação Comportamental |
| :--- | :--- | :--- |
| Máquina de estados, cronômetro e trava de consulta (Frontend) | `[TEST:NEW]` | Testar transição `PRE_SESSAO` → `BATERIA_ATIVA`: verificar que o Texto de Aquecimento deixa de estar visível no DOM e que após `00:00` cliques em alternativas não alteram o estado; antes da implementação, o teste falha. |
| Cálculo de placar ponderado e contador de linhas (Frontend) | `[TEST:NEW]` | Testar bateria com 8/10 acertos na Sessão 1 (`14.00 pts`) e texto com `1400` caracteres (`~20` linhas); verificar erro se peso ou faixa estiverem incorretos. |
| Validador de contrato `validate_seed_json.py` | `[TEST:NEW]` | Submeter JSON válido (passa) e JSON contendo `"Noções de Fotografia"` ou 3 alternativas (falha com código de saída diferente de zero). |
| Ingestão idempotente e busca híbrida `conhecimento_cmc201` | `[TEST:NEW]` | Inserir o mesmo chunk duas vezes e verificar contagem = 1 (`content_hash` único); rejeitar vetor com dimensão `!= 768`. |

---

## 6. Comportamentos Estáveis a Preservar & Legado a Purgar

- **Preservar:** Narrativa em 4 Atos / 12 dias (07/12 a 18/12), estrutura de 2 sessões diárias, pesos do edital (`1.75` e `1.00`), grade da discursiva (`80 + 20`, corte `40`, 20–30 linhas) e proibição de alucinação normativa.
- **Purgar:** Árvore legada `.agent/` e `GEMINI.md` isolado (unificando em `.agents/` do Vitalia Kit), referência ao cronograma antigo de 10 dias (prova 13/12) e qualquer conteúdo sobre *Noções de Fotografia*.

