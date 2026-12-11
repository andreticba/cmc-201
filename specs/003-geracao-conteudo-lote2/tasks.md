<!-- tasks.md | Vitalia Kit v0.0.1 | 11-12-2026 16:55(GMT-04:00) -->
**tasks.md | Vitalia Kit v0.0.1 | 11-12-2026 16:55(GMT-04:00)**

# Plano de Tarefas Atômicas — `003-geracao-conteudo-lote2`

## Fase 1 — Base RAG Completa do Edital (`US-01`)

- [x] **T001 [US1] [TEST:MIGRATION]** Atualizar `scripts/fetch_legislacao.py` e `tests/test_fetch_legislacao.py` para suportar `User-Agent` de navegador em requisições `GET` (portais MTE) e leitura de `local_path` (fontes locais/fichas Markdown), preservando 100% do comportamento de `manifesto_lote1.json`.
  - **Arquivos:** `scripts/fetch_legislacao.py`, `tests/test_fetch_legislacao.py`
  - **Rastreabilidade:** `FR-001`, `SC-001`, Matriz de Migração (`fetch_legislacao.py`)
  - **Cenário de Falsificação Comportamental:** Simular fonte com `local_path` e fonte HTTP exigindo header `User-Agent`; na ausência do suporte, o fetcher falha por URL/403. Comprovar também que os testes existentes de `manifesto_lote1.json` continuam verdes.
  - **Critério de Conclusão:** `.venv/bin/pytest tests/test_fetch_legislacao.py` passa integralmente.

- [x] **T002 [US1] [TEST:NEW]** Atualizar `scripts/ingest_legislacao.py` e `tests/test_ingest_legislacao.py` para suportar `--chunk-mode markdown` (e `--chunk-mode auto`) para segmentar fichas técnicas `.md` preservando `source_url` e `content_hash` SHA-256, mantendo `--chunk-mode artigo` intacto.
  - **Arquivos:** `scripts/ingest_legislacao.py`, `tests/test_ingest_legislacao.py`
  - **Rastreabilidade:** `FR-002`, `SC-001`, `P05-03`, Matriz de Migração (`ingest_legislacao.py`)
  - **Cenário de Falsificação Comportamental:** Passar conteúdo Markdown estruturado com cabeçalhos `##` para o chunker `markdown` e comprovar que chunks vazios ou sem `source_url` falham na Red Phase, e que `--chunk-mode artigo` preserva todos os testes existentes.
  - **Critério de Conclusão:** `.venv/bin/pytest tests/test_ingest_legislacao.py` passa integralmente.

- [x] **T003 [P] [US1] [TEST:NEW]** Criar as fichas técnicas de síntese em `data/docs_sintese/` (Língua Portuguesa, Raciocínio Lógico, Informática, História/Geografia de MT + IBGE, Manual de Redação PR, Portaria 47 TTD, LC 235/2011 e LC 609/2026) e o manifesto `data/fontes_legislacao/manifesto_lote2.json` com as 11 URLs federais `HTTP 200`, MTE (`NR-01/05/06/17`), DIBRATE (`@@download/file`) e entradas `markdown` locais.
  - **Arquivos:** `data/fontes_legislacao/manifesto_lote2.json`, `data/docs_sintese/*.md`, `tests/test_fetch_legislacao.py`
  - **Rastreabilidade:** `FR-001`, `SC-001`
  - **Cenário de Falsificação Comportamental:** Validar via teste automatizado que toda entrada de `manifesto_lote2.json` possui `bloco`, `topico_edital`, `diploma_legal`, `formato` válido e `source_url` `https://...` (sem URLs reprovadas na auditoria P03 como `www4.planalto.gov.br` ou `ibge.gov.br` sem `local_path`).
  - **Critério de Conclusão:** `.venv/bin/pytest tests/test_fetch_legislacao.py` valida estrutura e regras P03 do `manifesto_lote2.json`.

- [x] **T004 [P] [US1] [TEST:NEW]** Criar `data/cronograma_dias.json` mapeando os Dias `01` a `12` do planejamento para `topicos_edital` da Sessão 1 e Sessão 2, `escrita_tipo` e `tema_escrita`.
  - **Arquivos:** `data/cronograma_dias.json`, `tests/test_generate_seed.py`
  - **Rastreabilidade:** `FR-003`
  - **Cenário de Falsificação Comportamental:** Teste carrega `data/cronograma_dias.json` e falha se faltar qualquer dia de `1` a `12`, se houver tópico contendo `"fotografia"` ou se `topicos_edital` estiver vazio.
  - **Critério de Conclusão:** Teste de contrato do cronograma em `tests/test_generate_seed.py` passa.

---

## Fase 2 — Roteamento LLM Agnóstico & Orquestrador (`US-02`)

- [x] **T005 [US2] [TEST:NEW]** Atualizar `.env.example` (variáveis `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS`, `OLLAMA_CHAT_MODEL`) e implementar `scripts/llm_client.py` usando `httpx` (sem SDKs pesados) com API externa primária (Gemini/OpenAI), fallback automático para Ollama local, `extract_json_payload()` para remover cercas ````json```` e sanitização estrita de segredos em logs/erros.
  - **Arquivos:** `.env.example`, `scripts/llm_client.py`, `tests/test_llm_client.py`
  - **Rastreabilidade:** `FR-004`, `FR-007`, `SC-003`, `P05-01`
  - **Cenário de Falsificação Comportamental:** Mockar resposta HTTP `500`/timeout da API externa e comprovar que `llm_client` aciona Ollama local e retorna JSON limpo mesmo envolto em ````json ... ````; mockar falha em ambos e comprovar que a exceção não contém o valor de `LLM_API_KEY`.
  - **Critério de Conclusão:** `.venv/bin/pytest tests/test_llm_client.py` passa integralmente.

- [x] **T006 [US2] [TEST:NEW]** Implementar `scripts/generate_seed.py` com `--help` didático (P10), consulta ao RAG híbrido (`rag_query_768.search_hybrid` com `top_k` limitado para janela do Ollama), chamada ao `llm_client.py`, validação estrita via `validate_seed_json.py`, gravação atômica em `data/seed_dia_XX.json` e sincronização automática para `frontend/public/data/seed_dia_XX.json`.
  - **Arquivos:** `scripts/generate_seed.py`, `tests/test_generate_seed.py`
  - **Rastreabilidade:** `FR-005`, `FR-006`, `FR-007`, `SC-002`, `SC-004`, `P05-02`
  - **Cenário de Falsificação Comportamental:** Simular retorno do LLM contendo `"Noções de Fotografia"` ou sem `fonte_url` e comprovar que `generate_seed.py` falha e **não** cria/altera arquivo em `data/` nem em `frontend/public/data/`; simular retorno válido e comprovar paridade byte a byte entre `data/seed_dia_XX.json` e `frontend/public/data/seed_dia_XX.json`.
  - **Critério de Conclusão:** `.venv/bin/pytest tests/test_generate_seed.py` passa integralmente.

---

## Fase 3 — Resiliência Frontend (`US-03`) & Validação Integrada

- [x] **T007 [US3] [TEST:BUGFIX]** Atualizar `frontend/src/App.tsx` para validar `resp.ok` e `Content-Type` (`application/json`) antes de chamar `resp.json()`, exibindo mensagem amigável quando `seed_dia_XX.json` não existir (evitando `Unexpected token '<'`).
  - **Arquivos:** `frontend/src/App.tsx`, `frontend/tests/App.test.tsx`
  - **Rastreabilidade:** `FR-008`, `SC-005`, `P05-04`, Matriz de Migração (`frontend/src/App.tsx`)
  - **Cenário de Falsificação Comportamental:** Simular `fetch` retornando `200 text/html` (`<!doctype html>`) ao selecionar Dia `04`; na ausência da verificação de `Content-Type`, o componente exibe erro cru de `JSON.parse` (`Unexpected token '<'`). Após o fix, exibe mensagem amigável e mantém testes existentes verdes.
  - **Critério de Conclusão:** `cd frontend && npm test -- --run` passa integralmente.

- [x] **T008 [US1] [US2] [TEST:NEW]** Executar suíte completa Python (`pytest`) + Frontend (`vitest` + `npm run build`), além de validar `--help` de `scripts/generate_seed.py` e `--dry-run` (e ingestão/geração real se PostgreSQL/Ollama/API estiverem ativos no ambiente).
  - **Arquivos:** `tests/`, `frontend/tests/`
  - **Rastreabilidade:** `SC-001`..`SC-005`
  - **Cenário de Falsificação Comportamental:** Qualquer regressão nas suítes existentes ou falha no build TypeScript/Vite bloqueia a conclusão.
  - **Critério de Conclusão:** `pytest` (100% pass), `npm test -- --run` (100% pass) e `npm run build` (exit 0).

