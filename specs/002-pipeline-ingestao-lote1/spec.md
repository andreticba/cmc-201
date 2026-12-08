<!-- spec.md | Vitalia Kit v0.0.1 | 06-12-2026 20:18(GMT-04:00) -->
**spec.md | Vitalia Kit v0.0.1 | 06-12-2026 20:18(GMT-04:00)**

# 📋 Especificação Formal — `002-pipeline-ingestao-lote1`

**Feature:** Pipeline Unificado de Coleta P03, Extração HTML/PDF, Chunking por Artigo, Ingestão `pgvector(768)` e Busca/Extração (CLI + FastAPI Local) para o Lote 1  
**Origem:** [research-brainstorming.md](./research-brainstorming.md) | **Grounding P03:** [GROUNDING_AUDIT.md](../../.vitalia/memory/data_storage/research/lote1_legislacao_cuiaba/GROUNDING_AUDIT.md)

---

## 1. Declaração de Impacto P02 (5 Vetores)

| Vetor | Impacto Declarado | Mitigação / Contrato |
| :--- | :--- | :--- |
| **Multi-Tenancy** | Nenhum (ferramenta de estudo local single-user). | Banco isolado `concurso_cmc201` separado de `ai-control_db` no container PostgreSQL local. |
| **RBAC / Autenticação** | Sem autenticação na API local por decisão explícita do usuário para uso exclusivo em máquina local. | Bind estrito em `127.0.0.1` (sem exposição externa em `0.0.0.0`). |
| **Privacidade / LGPD / Segredos (P06)** | Credenciais de banco no `.env` local; textos legais são documentos públicos oficiais. | `.env` listado no `.gitignore`; logs de auditoria sanitizados (nunca registram `DATABASE_URL` ou senhas). |
| **Performance** | Geração de embeddings `768d` via Ollama e consultas híbridas RRF em milissegundos. | Índices `HNSW` (cosseno), `GIN` (`tsv` português) e `B-tree` (`ativo, bloco, topico_edital`) preservados. |
| **Input Validation (P12)** | Parâmetros CLI, arquivos HTML/PDF e payloads JSON da API FastAPI. | Validação estrita via Pydantic (`top_k` limitado, strings não vazias), queries SQL 100% parametrizadas (`%s`) e bloqueio de stack traces em respostas HTTP. |

---

## 2. Comportamentos Estáveis a Preservar

1. **Idempotência na Ingestão:** A deduplicação via `content_hash` (`SHA-256`) com `ON CONFLICT (content_hash) DO NOTHING` em `scripts/ingest_legislacao.py` DEVE permanecer íntegra.
2. **Validação Estrita de 768 Dimensões:** `validate_embedding_dimension` DEVE continuar rejeitando vetores diferentes de `768` dimensões (`embeddinggemma`).
3. **Compatibilidade da CLI Existente:** `scripts/ingest_legislacao.py` (modo janela como fallback) e `scripts/rag_query_768.py` DEVEM continuar funcionando para os testes e fluxos existentes.
4. **Testes Verdes Anteriores:** Toda a suíte pré-existente em `tests/` DEVE permanecer passando sem regressão.

---

## 3. User Stories Priorizadas & Cenários BDD (`Given / When / Then`)

### US-01 (P0) — Ambiente Isolado, Banco `concurso_cmc201` e `.venv` Dedicado
**Como** estudante/operador local, **quero** ter `.venv`, `.env` e o banco isolado `concurso_cmc201` com `pgvector` e `embeddinggemma` configurados, **para** executar o pipeline sem interferir em outros projetos no mesmo host.

- **Cenário BDD 1.1 — Schema com Rastreabilidade de Página:**
  - **Given** um banco PostgreSQL isolado `concurso_cmc201` com extensão `vector` habilitada
  - **When** o script `scripts/init_db.sql` é aplicado (em banco novo ou já existente)
  - **Then** a tabela `conhecimento_cmc201` existe com as colunas `pagina_inicio INTEGER` e `pagina_fim INTEGER` (além de todas as colunas e índices originais) de forma idempotente.

### US-02 (P0) — Coleta e Extração Unificada (HTML e PDF) com Marcadores de Página
**Como** pipeline de ingestão, **quero** baixar normas oficiais a partir de um manifesto validado (P03) e extrair texto limpo por um fluxo único com adaptadores `.html` e `.pdf`, **para** padronizar a entrada do chunking mantendo a paginação quando houver PDF.

- **Cenário BDD 2.1 — Extração de PDF com Marcadores de Página:**
  - **Given** um arquivo PDF pesquisável de múltiplas páginas
  - **When** o `PdfExtractor` (PyMuPDF) processa o documento
  - **Then** o texto normalizado contém marcadores `[[PAGE:N]]` correspondentes a cada página e gera log estruturado de auditoria com total de páginas e `source_url`.
- **Cenário BDD 2.2 — Extração de HTML Oficial:**
  - **Given** uma norma oficial em HTML (ex.: `O11990.html` da CMC)
  - **When** o `HtmlExtractor` (BeautifulSoup) processa o documento
  - **Then** tags `<script>`, `<style>` e menus são removidos, o texto legal (`Art. Xº`, `§`, incisos) é preservado e `pagina_inicio`/`pagina_fim` são definidos como `None`.

### US-03 (P0) — Chunking Jurídico por Artigo & Ingestão Idempotente do Lote 1
**Como** sistema RAG jurídico, **quero** segmentar normas no modo `--chunk-mode artigo` mantendo *caput*, parágrafos (`§`) e incisos juntos e preenchendo `referencia_artigo` e páginas, **para** que as buscas retornem dispositivos legais completos e rastreáveis.

- **Cenário BDD 3.1 — Segmentação por Artigo com Metadados:**
  - **Given** um texto normalizado contendo `Art. 1º`, `§ 1º`, incisos `I` e `II`, e marcadores `[[PAGE:3]]` / `[[PAGE:4]]`
  - **When** `chunk_by_artigo` processa o texto
  - **Then** cada chunk recebe `referencia_artigo` (ex.: `"Art. 1º"`), preserva os incisos/parágrafos associados e propaga `pagina_inicio = 3` e `pagina_fim = 4` (ou `None` para HTML).
- **Cenário BDD 3.2 — Re-execução Idempotente:**
  - **Given** os mesmos chunks do Lote 1 já ingeridos em `conhecimento_cmc201`
  - **When** `ingest_legislacao.py` é executado novamente sobre o mesmo arquivo
  - **Then** nenhum registro duplicado é inserido e o log de auditoria registra `inserted = 0` e `skipped > 0`.

### US-04 (P1) — Busca Híbrida RRF e Extração Exata via CLI e API FastAPI Local
**Como** usuário e agente de estudo, **quero** consultar por CLI ou API FastAPI local (`127.0.0.1`) e receber o trecho exato com `Art. Xº`, parágrafos, incisos, página (quando disponível) e `source_url`, **para** conferir rapidamente o dispositivo no documento original.

- **Cenário BDD 4.1 — Busca Híbrida via API Local (`/search`):**
  - **Given** a API FastAPI rodando em `127.0.0.1` conectada ao `concurso_cmc201`
  - **When** um cliente envia `POST /search` com `query`, `topicos` e `top_k` válidos
  - **Then** a resposta `HTTP 200` retorna lista ordenada por `rrf_score` contendo `diploma_legal`, `referencia_artigo`, `pagina_inicio`, `pagina_fim`, `source_url` e `conteudo` verbatim.
- **Cenário BDD 4.2 — Extração Direta por Artigo (`/artigo`):**
  - **Given** dispositivos ingeridos da `LC 93/2003`
  - **When** um cliente envia `GET /artigo?diploma_legal=...&referencia_artigo=Art.%2024`
  - **Then** a API retorna os chunks correspondentes ordenados por `chunk_index` com trecho exato, página (se houver) e `source_url`.
- **Cenário BDD 4.3 — Validação de Entrada (P12):**
  - **Given** uma requisição `POST /search` com `top_k = 0` ou `query` vazia
  - **When** o FastAPI valida o payload
  - **Then** retorna `HTTP 422` sem expor stack trace interno.

### US-05 (P1) — Comentários Didáticos (P10) e Logs Estruturados de Auditoria (P15)
**Como** mantenedor do projeto, **quero** que todas as etapas que manipulam dados tenham comentários didáticos completos e emitam logs estruturados de auditoria, **para** auditar cada execução e facilitar manutenção futura.

- **Cenário BDD 5.1 — Emissão de Log Estruturado:**
  - **Given** a execução de coleta (`fetch_legislacao.py`) ou ingestão (`ingest_legislacao.py`)
  - **When** o processo conclui um documento
  - **Then** um evento JSON estruturado é gravado em `logs/pipeline_audit.jsonl` com timestamp `GMT-04:00`, etapa, `source_url`, formato, contagem de páginas/artigos/chunks e latência, sem vazar credenciais.

---

## 4. Requisitos Funcionais (`FR`) e Critérios de Sucesso (`SC`)

- **FR-001:** O projeto MUST possuir `.venv` Python dedicado e `.env` local apontando para o banco isolado `concurso_cmc201` (PostgreSQL `localhost:5432`) e Ollama (`http://localhost:11434`, `OLLAMA_EMBED_MODEL=embeddinggemma`).
- **FR-002:** `scripts/init_db.sql` MUST incluir `pagina_inicio INTEGER` e `pagina_fim INTEGER` (anuláveis) na tabela `conhecimento_cmc201`, com `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` para migração segura.
- **FR-003:** `data/fontes_legislacao/manifesto_lote1.json` MUST listar as 3 normas oficiais do Lote 1 validadas no `GROUNDING_AUDIT.md` (`HTTP 200`), com `bloco = "ESPECIFICOS"`, `topico_edital`, `diploma_legal`, `source_url` e `formato`.
- **FR-004:** `scripts/fetch_legislacao.py` + `scripts/extractors.py` MUST implementar pipeline unificado com adaptadores `HtmlExtractor` (BeautifulSoup) e `PdfExtractor` (PyMuPDF preservando `[[PAGE:N]]`).
- **FR-005:** `scripts/ingest_legislacao.py` MUST suportar `--chunk-mode artigo` (além de `janela`), preenchendo `referencia_artigo`, `pagina_inicio` e `pagina_fim` e mantendo `content_hash` SHA-256 idempotente.
- **FR-006:** `scripts/rag_query_768.py` MUST retornar `diploma_legal`, `referencia_artigo`, `pagina_inicio`, `pagina_fim`, `source_url`, `conteudo` e `rrf_score`, suportando filtros opcionais por `diploma_legal` e `referencia_artigo`.
- **FR-007:** `scripts/rag_api.py` MUST expor API FastAPI local (`127.0.0.1`) com `GET /health`, `POST /search` e `GET /artigo` sob contratos OpenAPI 3.0 limpos (P11) e validação Pydantic (P12).
- **FR-008:** Todos os scripts de manipulação de dados MUST conter docstrings/comentários didáticos completos (P10) e emitir logs estruturados JSONL em `logs/pipeline_audit.jsonl` com fuso `GMT-04:00` (P15).

- **SC-001:** 100% da suíte `pytest` (testes existentes + novos testes P05) passa após a implementação.
- **SC-002:** As 3 normas do Lote 1 (Lei Orgânica de Cuiabá, Regimento Interno da CMC e LC 93/2003) são ingeridas em `concurso_cmc201` com `0` erros e `100%` dos vetores com `768` dimensões.
- **SC-003:** Consultas via `rag_query_768.py` e `POST /search` retornam trecho exato com `Art. Xº`, parágrafos/incisos e `source_url` oficial válida.
- **SC-004:** Re-execução da ingestão sobre o Lote 1 insere `0` novos registros (idempotência comprovada em log).

---

## 5. Matriz Preliminar de Verificação Comportamental (P05)

| ID | Alvo | Modalidade P05 | Cenário de Falsificação |
| :--- | :--- | :--- | :--- |
| `T-01` | `scripts/init_db.sql` | `[TEST:MIGRATION]` | DDL sem colunas `pagina_inicio`/`pagina_fim` ou sem `ADD COLUMN IF NOT EXISTS` falha na verificação de migração. |
| `T-02` | `scripts/extractors.py` | `[TEST:NEW]` | PDF multi-página sem marcadores `[[PAGE:N]]` ou HTML mantendo tags `<script>`/`<style>` falha no teste de extração. |
| `T-03` | `scripts/ingest_legislacao.py` | `[TEST:NEW]` / `[TEST:REFACTOR]` | `chunk_by_artigo` que perde `referencia_artigo`, corta incisos sem preservar cabeçalho do artigo ou descarta `pagina_inicio`/`pagina_fim` falha no teste. |
| `T-04` | `scripts/rag_query_768.py` & `scripts/rag_api.py` | `[TEST:NEW]` | Busca ou endpoint `/search` e `/artigo` sem `source_url`, sem `referencia_artigo`, sem `pagina_inicio`/`pagina_fim` ou aceitando `top_k <= 0` falha no teste. |
| `T-05` | Logger de Auditoria P15 | `[TEST:NEW]` | Execução sem geração de registro JSONL válido com timestamp `GMT-04:00` ou vazando substring de senha falha no teste. |

