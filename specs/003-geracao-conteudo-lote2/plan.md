<!-- plan.md | Vitalia Kit v0.0.1 | 11-12-2026 16:51(GMT-04:00) -->
**plan.md | Vitalia Kit v0.0.1 | 11-12-2026 16:51(GMT-04:00)**

# Plano Técnico — `003-geracao-conteudo-lote2`

## 1. Diagrama de Arquitetura de Componentes (P16)

```mermaid
flowchart TD
    MAN2["data/fontes_legislacao/manifesto_lote2.json"] --> FET["scripts/fetch_legislacao.py (GET + User-Agent)"]
    SIN["data/docs_sintese/*.md (Nao-legais e Fallback Local)"] --> ING["scripts/ingest_legislacao.py (artigo / markdown)"]
    FET --> ING
    ING -->|"Embeddings 768d"| PG["PostgreSQL conhecimento_cmc201"]
    CRON["data/cronograma_dias.json"] --> GEN["scripts/generate_seed.py"]
    PG -->|"search_hybrid RRF"| GEN
    GEN --> LLM["scripts/llm_client.py"]
    LLM -->|"1. Primario (.env)"| EXT["API Externa (Gemini / OpenAI)"]
    LLM -->|"2. Fallback Automatico"| OLL["Ollama Local (OLLAMA_CHAT_MODEL)"]
    GEN -->|"Extrai JSON + Valida"| VAL["scripts/validate_seed_json.py"]
    VAL -->|"Grava Atomico"| DATA["data/seed_dia_XX.json"]
    VAL -->|"Sincroniza"| PUB["frontend/public/data/seed_dia_XX.json"]
    PUB -->|"Verifica Content-Type JSON"| FE["frontend/src/App.tsx"]
```

---

## 2. Decisões Técnicas & Resolução dos Riscos FMEA (P03)

1. **Coleta HTTP Resiliente (`scripts/fetch_legislacao.py`):**
   - A auditoria P03 ([003-geracao-conteudo-lote2_GROUNDING_AUDIT.md](file:///home/andre/projetos/assistidos/test_concurso/.vitalia/memory/data_storage/research/003-geracao-conteudo-lote2_GROUNDING_AUDIT.md)) comprovou que portais MTE (`NR-01`, `NR-05`, `NR-06`, `NR-17`) retornam `403` em `HEAD`, mas `200` em `GET` com `User-Agent` de navegador. Portanto, `fetch_legislacao.py` enviará `User-Agent` padrão de navegador em requisições `GET`.
   - Para fontes que aceitam apenas `local_path` (Portaria 47 TTD, IBGE Cidades MT/Cuiabá com Cloudflare `403`, LC 235/2011 e LC 609/2026 via WebForms `POST`, Manual de Redação PR com reset em `www4.planalto.gov.br`), o manifesto suportará `formato: "markdown"` / `local_path` apontando para `data/docs_sintese/*.md` ou PDFs locais em `data/fontes_legislacao/raw/`, mantendo `source_url` oficial obrigatório para rastreabilidade.
2. **Ingestão Unificada (`scripts/ingest_legislacao.py`):**
   - Adicionar suporte a `--chunk-mode markdown` (quebra por seções `##` / tamanho máximo respeitando parágrafos) para ingerir as fichas técnicas de `data/docs_sintese/*.md` (Língua Portuguesa, Raciocínio Lógico, Informática, História/Geografia de MT, e resumos normativos locais) na mesma tabela `conhecimento_cmc201` (`VECTOR(768)`).
3. **Cliente LLM Agnóstico com Fallback (`scripts/llm_client.py` — P06 / P11):**
   - Lê `LLM_PROVIDER` (`gemini` | `openai` | `ollama`), `LLM_API_KEY`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS`, `OLLAMA_BASE_URL` e `OLLAMA_CHAT_MODEL` do `.env`.
   - Tenta a API externa configurada; em caso de ausência de chave, erro HTTP, erro de rede ou timeout, aciona automaticamente o Ollama local (`/api/chat` ou `/api/generate`).
   - Implementa `extract_json_payload(raw_text)` para remover cercas Markdown (````json ... ````) que modelos locais costumam emitir (resolução FMEA #2).
   - Registra eventos no `audit_logger.py` garantindo sanitização estrita de `LLM_API_KEY` (P06).
4. **Orquestrador de Geração (`scripts/generate_seed.py` — P10 / P12):**
   - Recebe `--dia XX` ou `--dias 02-12` (e `--dry-run` opcional) com `--help` didático.
   - Consulta `data/cronograma_dias.json`, busca contextos reais no RAG (`rag_query_768.search_hybrid`), monta o payload estruturado via `llm_client.py`, valida via `validate_seed_json.validate_seed_payload()` (4 alternativas, `fonte_url` `http(s)://`, proibição de `nocoes de fotografia`) e, somente após aprovação, grava atomicamente em `data/seed_dia_XX.json` e copia para `frontend/public/data/seed_dia_XX.json`.
5. **Resiliência no Frontend (`frontend/src/App.tsx`):**
   - Antes de executar `await resp.json()`, verificar `if (!resp.ok)` e `const ct = resp.headers.get("content-type") ?? ""; if (!ct.includes("application/json"))`, exibindo mensagem clara ao usuário (`"O pacote do Dia XX ainda não foi gerado. Gere pelo pipeline ou use 'Importar JSON'."`).

---

## 3. Test Depth Agreement (TDA — Matriz P05)

| ID | Modalidade | Componente | Profundidade Mínima & Cenário de Falsificação |
| :--- | :--- | :--- | :--- |
| **P05-01** | `[TEST:NEW]` | `scripts/llm_client.py` | Unitário com mocks HTTP: erro/timeout na API externa aciona fallback Ollama; erro em ambos lança exceção sanitizada sem expor `LLM_API_KEY`; `extract_json_payload` limpa cercas ````json````. |
| **P05-02** | `[TEST:NEW]` | `scripts/generate_seed.py` | Unitário/Integração com mocks de RAG e LLM: saída válida grava arquivos idênticos em `data/` e `frontend/public/data/`; saída com `"fotografia"` ou sem `fonte_url` é rejeitada sem gravar nada em disco. |
| **P05-03** | `[TEST:NEW]` | `scripts/ingest_legislacao.py` | Unitário: `--chunk-mode markdown` segmenta `.md` preservando `source_url` e gerando `content_hash` SHA-256 único. |
| **P05-04** | `[TEST:BUGFIX]` | `frontend/src/App.tsx` | Componente (Vitest + Testing Library): `fetch` retornando `200 text/html` (`<!doctype html>`) para Dia `04` exibe mensagem amigável sem erro `Unexpected token '<'`. |

---

## 4. Matriz de Migração e Preservação Comportamental

| Componente | Comportamento Existente a Preservar | Defeito / Acoplamento a Purgar | Estratégia de Teste `[TEST:MIGRATION]` / `[TEST:BUGFIX]` |
| :--- | :--- | :--- | :--- |
| `scripts/fetch_legislacao.py` | Coleta do `manifesto_lote1.json`, gravação em `raw/` e `normalized/`, registro em `pipeline_audit.jsonl`. | Requisições sem `User-Agent` de navegador recebiam `403` em portais MTE; falta de suporte a fontes locais (`local_path`). | `[TEST:MIGRATION]` Manter `tests/test_fetch_legislacao.py` passando 100% + novos testes para `local_path` e header `User-Agent`. |
| `scripts/ingest_legislacao.py` | `--chunk-mode artigo` para HTML/PDF, upsert idempotente por `content_hash` em `conhecimento_cmc201`. | Ausência de chunker para fichas Markdown (`docs_sintese/*.md`). | `[TEST:MIGRATION]` Manter `tests/test_ingest_legislacao.py` passando 100% + teste de `--chunk-mode markdown`. |
| `frontend/src/App.tsx` | Carregamento de `seed_dia_01.json`, máquina de estados, `localStorage` e importação manual JSON. | `resp.json()` direto sobre resposta `text/html` do Vite em dias ausentes gerava `Unexpected token '<'`. | `[TEST:BUGFIX]` Manter `frontend/tests/App.test.tsx` passando + teste específico simulando resposta HTML no Dia `04`. |

---

## 5. Assinatura CLI Prevista (`scripts/generate_seed.py` — P10)

```text
python scripts/generate_seed.py --dia 02
python scripts/generate_seed.py --dias 02-12 --dry-run
```
- Flags: `--dia` (`int` `1..12`), `--dias` (`str` faixa `02-12`), `--cronograma` (padrão `data/cronograma_dias.json`), `--dry-run` (valida sem gravar em disco), `--help` didático com exemplos.

---

## 6. Verificação Constitucional Integral

- **P00 / P02:** Foco direto no estudante da prova `20/12/2026`, com impacto nos 5 vetores declarado em `spec.md`.
- **P01 / P05:** Pipeline SDD seguido rigorosamente (`specify` → `judge (PASS)` → `plan`) e TDA definido com cenários de falsificação.
- **P03:** Todas as URLs de `manifesto_lote2.json` baseadas exclusivamente nas evidências `HTTP 200` de `003-geracao-conteudo-lote2_GROUNDING_AUDIT.md`, com rotas bloqueadas redirecionadas para `docs_sintese/*.md` / `local_path`.
- **P04 / P16:** Cabeçalhos GMT-04:00 em todos os artefatos; labels Mermaid protegidos com aspas duplas.
- **P06 / P11 / P12:** Chaves apenas em `.env`, roteamento agnóstico via env vars, logs sanitizados e validação fail-closed via `validate_seed_json.py`.
- **P10 / P15:** `--help` didático nos scripts novos e auditoria JSONL preservada.

