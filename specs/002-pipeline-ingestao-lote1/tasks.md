<!-- tasks.md | Vitalia Kit v0.0.1 | 06-12-2026 20:43(GMT-04:00) -->
**tasks.md | Vitalia Kit v0.0.1 | 06-12-2026 20:43(GMT-04:00)**

# 🧩 Tarefas Atômicas & Matriz P05 — `002-pipeline-ingestao-lote1`

**Plano Base:** [plan.md](./plan.md) | **Especificação:** [spec.md](./spec.md)

---

## Fase 1 — Infraestrutura, Ambiente `.venv`, `.env` e Migração de Schema (`US-01`)

- [x] **T001 [US1] [TEST:MIGRATION]** Criar `requirements.txt`, provisionar `.venv` Python dedicado e configurar `.env` local
  - **Arquivos:** `requirements.txt`, `.venv/`, `.env` (ignorado pelo Git)
  - **Rastreabilidade:** `FR-001`, `SC-001`
  - **Cenário de Falsificação:** Executar `.venv/bin/python3 -c "import psycopg, fitz, bs4, fastapi, uvicorn, pytest, httpx"` e verificar falha caso qualquer dependência não esteja instalada no runtime isolado ou caso `DATABASE_URL` não aponte para `concurso_cmc201`.
  - **Critério de Conclusão:** `.venv/bin/pytest --version` retorna exit code `0` e `.env` contém `DATABASE_URL` para `concurso_cmc201` + `OLLAMA_EMBED_MODEL=embeddinggemma` (sem expor segredos no Git).

- [x] **T002 [US1] [TEST:MIGRATION]** Atualizar `scripts/init_db.sql` com `pagina_inicio`/`pagina_fim`, criar banco `concurso_cmc201`, habilitar `pgvector` e baixar `embeddinggemma`
  - **Arquivos:** `scripts/init_db.sql`, `tests/test_init_db_sql.py`
  - **Rastreabilidade:** `FR-002`, `SC-002`, Matriz de Migração #1 (`init_db.sql`)
  - **Cenário de Falsificação:** `tests/test_init_db_sql.py` falha se o DDL não declarar `pagina_inicio INTEGER`, `pagina_fim INTEGER` e `ADD COLUMN IF NOT EXISTS pagina_inicio` / `pagina_fim`, ou se remover `VECTOR(768)` e `ON CONFLICT`.
  - **Critério de Conclusão:** `pytest tests/test_init_db_sql.py` passa; `psql -d concurso_cmc201 -c "\d conhecimento_cmc201"` exibe `pagina_inicio` e `pagina_fim`; `ollama list` inclui `embeddinggemma`.

---

## Fase 2 — Observabilidade, Manifesto P03 e Extratores Unificados (`US-02`, `US-05`)

- [x] **T003 [P] [US5] [TEST:NEW]** Implementar `scripts/audit_logger.py` com logs estruturados JSONL (`GMT-04:00`) e sanitização P06
  - **Arquivos:** `scripts/audit_logger.py`, `tests/test_audit_logger.py`
  - **Rastreabilidade:** `FR-008`, `P06`, `P15`
  - **Cenário de Falsificação:** `tests/test_audit_logger.py` grava um evento contendo uma URL com senha (`postgresql://user:segredo@localhost:5432/db`) e falha se o JSONL emitido não tiver timestamp `GMT-04:00` ou se a substring `segredo` vazar no arquivo de log.
  - **Critério de Conclusão:** `pytest tests/test_audit_logger.py` passa na Green Phase após falhar na Red Phase.

- [x] **T004 [P] [US2] [TEST:NEW]** Criar `data/fontes_legislacao/manifesto_lote1.json` e implementar adaptadores `HtmlExtractor` e `PdfExtractor` em `scripts/extractors.py`
  - **Arquivos:** `data/fontes_legislacao/manifesto_lote1.json`, `scripts/extractors.py`, `tests/test_extractors.py`
  - **Rastreabilidade:** `FR-003`, `FR-004`, `P03`, `P10`
  - **Cenário de Falsificação:** `tests/test_extractors.py` falha se: (a) `HtmlExtractor` deixar tags `<script>`/`<style>`/`<nav>` no texto extraído ou retornar `total_pages` não-nulo; (b) `PdfExtractor` (com PDF sintético de 2 páginas gerado em memória via PyMuPDF) não injetar exatamente `[[PAGE:1]]` e `[[PAGE:2]]`.
  - **Critério de Conclusão:** `pytest tests/test_extractors.py` passa e todos os métodos possuem docstrings/comentários didáticos completos (P10).

- [x] **T005 [US2] [TEST:NEW]** Implementar `scripts/fetch_legislacao.py` (download + extração unificada + `--help` P10 + log P15)
  - **Arquivos:** `scripts/fetch_legislacao.py`, `tests/test_fetch_legislacao.py`
  - **Rastreabilidade:** `FR-004`, `FR-008`, `P10`, `P15`
  - **Cenário de Falsificação:** `tests/test_fetch_legislacao.py` (mockando transporte HTTP) falha se o script não gerar `.txt` normalizado + `.meta.json` com `source_url`, `bloco`, `topico_edital`, `diploma_legal` e `formato`, ou se não registrar evento `"stage": "fetch"` no log JSONL.
  - **Critério de Conclusão:** `pytest tests/test_fetch_legislacao.py` e `python3 scripts/fetch_legislacao.py --help` passam.

---

## Fase 3 — Chunking por Artigo & Ingestão Idempotente (`US-03`, `US-05`)

- [x] **T006 [US3] [TEST:REFACTOR]** Evoluir `scripts/ingest_legislacao.py` com `chunk_by_artigo`, `--chunk-mode artigo|janela`, `--manifest` e colunas `pagina_inicio`/`pagina_fim`
  - **Arquivos:** `scripts/ingest_legislacao.py`, `tests/test_ingest_legislacao.py`
  - **Rastreabilidade:** `FR-005`, `FR-008`, `SC-004`, Matriz de Migração #2 (`ingest_legislacao.py`)
  - **Cenário de Falsificação:** `tests/test_ingest_legislacao.py` falha se: (a) `chunk_by_artigo` não extrair `referencia_artigo` (`"Art. 1º"`, `"Art. 2º"`), separar incorretamente `§`/incisos do *caput* em artigos curtos, ou não propagar `pagina_inicio`/`pagina_fim` de marcadores `[[PAGE:N]]` (removendo os marcadores do `conteudo` final); (b) qualquer teste pré-existente de `chunk_text`, `compute_content_hash` ou `validate_embedding_dimension` quebrar.
  - **Critério de Conclusão:** `pytest tests/test_ingest_legislacao.py` passa integralmente com docstrings/comentários didáticos e log JSONL `"stage": "ingest"`.

---

## Fase 4 — Busca Híbrida RRF, Extração por Artigo & API FastAPI Local (`US-04`)

- [x] **T007 [US4] [TEST:MIGRATION]** Evoluir `scripts/rag_query_768.py` com `search_hybrid()`, `get_article_chunks()`, filtros `--diploma`/`--artigo` e retorno de `pagina_inicio`/`pagina_fim`
  - **Arquivos:** `scripts/rag_query_768.py`, `tests/test_rag_query_768.py`
  - **Rastreabilidade:** `FR-006`, `SC-003`, Matriz de Migração #3 (`rag_query_768.py`)
  - **Cenário de Falsificação:** `tests/test_rag_query_768.py` falha se `HYBRID_RRF_SQL` não selecionar `c.pagina_inicio` e `c.pagina_fim`, se `build_hybrid_search_params` quebrar compatibilidade ou se `search_hybrid` não filtrar por `diploma_legal` quando informado.
  - **Critério de Conclusão:** `pytest tests/test_rag_query_768.py` passa com 0 regressões.

- [x] **T008 [US4] [TEST:NEW]** Implementar `scripts/rag_api.py` (FastAPI local `127.0.0.1` conforme `contracts/rag_api.openapi.yaml`)
  - **Arquivos:** `scripts/rag_api.py`, `tests/test_rag_api.py`
  - **Rastreabilidade:** `FR-007`, `SC-003`, `P11`, `P12`
  - **Cenário de Falsificação:** `tests/test_rag_api.py` (via `TestClient` mockando DB/Ollama) falha se: (a) `POST /search` aceitar `top_k <= 0` ou `query` de 1 caractere sem retornar `HTTP 422`; (b) `POST /search` retornar `200` sem `source_url`, `referencia_artigo`, `pagina_inicio`, `pagina_fim` e `conteudo`; (c) `GET /artigo` sem correspondência não retornar `404`; (d) erro interno vazar stack trace no body HTTP.
  - **Critério de Conclusão:** `pytest tests/test_rag_api.py` passa e `rag_api.py` contém comentários didáticos + log estruturado de consultas.

---

## Fase 5 — Execução Real End-to-End do Lote 1 & Verificação de Idempotência (`US-01`..`US-05`)

- [x] **T009 [US2] [US3] [TEST:NEW]** Executar `fetch_legislacao.py` + `ingest_legislacao.py --manifest ... --chunk-mode artigo` sobre as 3 normas oficiais de Cuiabá e validar idempotência
  - **Arquivos:** `data/fontes_legislacao/raw/*`, `data/fontes_legislacao/normalized/*`, `logs/pipeline_audit.jsonl`
  - **Rastreabilidade:** `SC-002`, `SC-004`
  - **Cenário de Falsificação:** Falha se alguma das 3 URLs retornar HTTP != 200, se `SELECT count(*) FROM conhecimento_cmc201` for `0`, ou se a 2ª execução inserir > `0` registros.
  - **Critério de Conclusão:** 3 diplomas ingeridos em `concurso_cmc201` com `source_url NOT NULL`, `VECTOR(768)` válido e 2ª execução com `inserted = 0`.

- [x] **T010 [US4] [TEST:NEW]** Validar suíte completa `pytest` e consulta real via `rag_query_768.py` e FastAPI `/search` + `/artigo`
  - **Arquivos:** `tests/`
  - **Rastreabilidade:** `SC-001`, `SC-003`
  - **Cenário de Falsificação:** Falha se qualquer teste da suíte `pytest` falhar ou se busca real por dispositivo da LC 93/2003 / Lei Orgânica / Regimento Interno retornar vazio ou sem `source_url`.
  - **Critério de Conclusão:** `100%` dos testes passando (`pytest`) e consulta real retornando trecho exato, `referencia_artigo` e `source_url`.

