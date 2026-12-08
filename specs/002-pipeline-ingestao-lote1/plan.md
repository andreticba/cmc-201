<!-- plan.md | Vitalia Kit v0.0.1 | 06-12-2026 20:39(GMT-04:00) -->
**plan.md | Vitalia Kit v0.0.1 | 06-12-2026 20:39(GMT-04:00)**

# 📐 Plano Técnico — `002-pipeline-ingestao-lote1`

**Especificação Base:** [spec.md](./spec.md)  
**Grounding P03:** [GROUNDING_AUDIT.md](../../.vitalia/memory/data_storage/research/lote1_legislacao_cuiaba/GROUNDING_AUDIT.md)

---

## 1. Diagrama de Arquitetura de Componentes

```mermaid
flowchart TD
    MAN["manifesto_lote1.json (URLs HTTP 200)"] --> FETCH["scripts/fetch_legislacao.py"]
    FETCH -->|"formato html"| EXT_H["HtmlExtractor (BeautifulSoup)"]
    FETCH -->|"formato pdf"| EXT_P["PdfExtractor (PyMuPDF + marcador de pagina)"]
    EXT_H --> NORM["data/fontes_legislacao/normalized"]
    EXT_P --> NORM
    NORM --> INGEST["scripts/ingest_legislacao.py (modo artigo)"]
    INGEST --> OLLAMA["Ollama Local (embeddinggemma 768d)"]
    INGEST --> PG["PostgreSQL concurso_cmc201 (conhecimento_cmc201)"]
    FETCH --> LOG["scripts/audit_logger.py -> pipeline_audit.jsonl"]
    INGEST --> LOG
    PG --> QUERY["scripts/rag_query_768.py (Motor RRF)"]
    QUERY --> CLI["Modo CLI (JSON / stdout)"]
    QUERY --> API["scripts/rag_api.py (FastAPI Local)"]
```

---

## 2. Decisões Técnicas & Organização de Módulos

1. **Ambiente & Dependências (`requirements.txt` + `.venv`):**
   - Criar `requirements.txt` na raiz com: `psycopg[binary]`, `pymupdf`, `beautifulsoup4`, `fastapi`, `uvicorn[standard]`, `pydantic`, `pytest`, `httpx`.
   - Configurar `.env` local (ignorado pelo Git) usando `DATABASE_URL=postgresql://ai-control_admin:<senha>@localhost:5432/concurso_cmc201`, `OLLAMA_BASE_URL=http://localhost:11434`, `OLLAMA_EMBED_MODEL=embeddinggemma`.
2. **Logger Auditável Compartilhado (`scripts/audit_logger.py`):**
   - Emite eventos JSONL em `logs/pipeline_audit.jsonl` e logs legíveis no console com fuso `GMT-04:00` (`America/Cuiaba`).
   - Sanitiza strings para impedir vazamento de `DATABASE_URL` ou senhas (P06/P15).
3. **Adaptadores de Extração (`scripts/extractors.py` + `scripts/fetch_legislacao.py`):**
   - Interface comum `BaseExtractor.extract(raw_bytes: bytes) -> ExtractedDocument(text: str, total_pages: int | None, formato: str)`.
   - `HtmlExtractor`: usa `BeautifulSoup` para remover `<script>`, `<style>`, `<nav>`, `<header>`, `<footer>`, preservando quebras de bloco entre parágrafos/artigos; retorna `total_pages = None`.
   - `PdfExtractor`: usa `pymupdf` (`fitz.open(stream=raw_bytes, filetype="pdf")`), percorre `enumerate(doc, start=1)` e prefixa cada página com `\n[[PAGE:{page_num}]]\n`.
4. **Chunking Jurídico por Artigo (`scripts/ingest_legislacao.py`):**
   - Novo parâmetro `--chunk-mode` (`artigo` | `janela`, padrão `janela` para manter retrocompatibilidade com testes existentes, ou `artigo` explícito no Lote 1).
   - Função `chunk_by_artigo(text: str, max_chars: int = 1200) -> list[ArticleChunk]`:
     - Rastreia marcadores `[[PAGE:N]]` para atribuir `pagina_inicio` e `pagina_fim` a cada dispositivo (e remove os marcadores do texto final gravado no banco para manter `conteudo` verbatim limpo).
     - Identifica cabeçalhos `^\s*Art\.\s*\d+[ºo°]?` mantendo *caput*, parágrafos (`§`), incisos (`I`, `II`...) e alíneas (`a)`, `b)`...) juntos.
     - Se um único artigo ultrapassar `max_chars`, subdivide nos limites de parágrafo/linha preservando `[Art. Xº - cont.]` e propagando `pagina_inicio` / `pagina_fim`.
5. **Busca Híbrida & API Local (`scripts/rag_query_768.py` + `scripts/rag_api.py`):**
   - `rag_query_768.py` passa a expor função pura `search_hybrid(...)` reutilizada pela CLI e pela API FastAPI, retornando `pagina_inicio`, `pagina_fim`, `referencia_artigo`, `diploma_legal`, `source_url`, `conteudo` e `rrf_score`, além de `get_article_chunks(...)`.
   - `scripts/rag_api.py`: FastAPI vinculado a `127.0.0.1`, endpoints `/health`, `/search`, `/artigo`, com tratamento global de exceções sem expor stack traces (P12).

---

## 3. Test Depth Agreement (TDA — Matriz P05)

| Componente | Modalidade P05 | Profundidade Mínima Exigida |
| :--- | :--- | :--- |
| `scripts/init_db.sql` | `[TEST:MIGRATION]` | Teste estático/estrutural validando `pagina_inicio`, `pagina_fim` e `ADD COLUMN IF NOT EXISTS`. |
| `scripts/extractors.py` & `fetch_legislacao.py` | `[TEST:NEW]` | Testes unitários com HTML real sintético (remoção de `<script>`/`<nav>`) e PDF sintético multipágina gerado em memória via PyMuPDF validando `[[PAGE:1]]`, `[[PAGE:2]]`. |
| `scripts/ingest_legislacao.py` | `[TEST:REFACTOR]` + `[TEST:NEW]` | Preservação 100% dos testes de `chunk_text`, `compute_content_hash` e `validate_embedding_dimension` + novos testes para `chunk_by_artigo` (artigo, `§`, incisos, sub-chunking e páginas). |
| `scripts/rag_query_768.py` & `scripts/rag_api.py` | `[TEST:NEW]` | Testes de contrato com `TestClient` (FastAPI) mockando DB/Ollama para `/health`, `/search` (200 e 422), `/artigo` (200 e 404) e verificação de `source_url` + `pagina_inicio`/`pagina_fim`. |
| `scripts/audit_logger.py` | `[TEST:NEW]` | Teste verificando JSONL válido em `GMT-04:00` e ausência de segredos sanitizados. |

---

## 4. Matriz de Migração e Preservação Comportamental

| Componente | Comportamento Existente a Preservar | Defeito/Acoplamento a Purgar | Estratégia de Teste `[TEST:MIGRATION]` |
| :--- | :--- | :--- | :--- |
| `scripts/init_db.sql` | Tabela `conhecimento_cmc201` com `VECTOR(768)`, `tsv` PT-BR, `HNSW`, `GIN` e `content_hash UNIQUE`. | Ausência de colunas de paginação (`pagina_inicio`, `pagina_fim`) para PDFs. | Validar presença de `ADD COLUMN IF NOT EXISTS pagina_inicio INTEGER` e `pagina_fim INTEGER` em `tests/test_init_db_sql.py`. |
| `scripts/ingest_legislacao.py` | `chunk_text()`, `compute_content_hash()`, `validate_embedding_dimension(768)` e `ON CONFLICT (content_hash) DO NOTHING`. | Corte cego por janela fixa mesmo quando há artigos claramente delimitados. | Manter assinatura padrão de `chunk_text` e adicionar `chunk_by_artigo` + `--chunk-mode`; rodar suíte existente sem regressão. |
| `scripts/rag_query_768.py` | `HYBRID_RRF_SQL` e `build_hybrid_search_params` com CLI `--query --topicos --top-k --out`. | Retorno sem `pagina_inicio`/`pagina_fim` e sem filtro opcional por diploma/artigo. | Preservar `build_hybrid_search_params` e adicionar seleção das colunas de página + filtros opcionais. |

---

## 5. Contratos de Dados & CLI

- **OpenAPI 3.0.3 Limpo (P11):** [contracts/rag_api.openapi.yaml](./contracts/rag_api.openapi.yaml)
- **Modelo de Dados:** [data-model.md](./data-model.md)
- **Assinaturas CLI (P10 — `--help` didático obrigatório):**
  - `python3 scripts/fetch_legislacao.py --manifest data/fontes_legislacao/manifesto_lote1.json [--out-dir data/fontes_legislacao]`
  - `python3 scripts/ingest_legislacao.py --file ... --bloco ESPECIFICOS --topico ... --diploma ... --source-url ... --chunk-mode artigo [--meta-json ...]`
  - `python3 scripts/rag_query_768.py --query "..." --topicos ... [--diploma "..."] [--artigo "..."] [--top-k 8] [--out ...]`
  - `uvicorn scripts.rag_api:app --host 127.0.0.1 --port 8000`

---

## 6. Verificação Constitucional Integral

- **P00 (Purpose):** Facilita estudo jurídico fidedigno com acesso rápido ao dispositivo exato e fonte oficial.
- **P01 / P05 (SDD & TDD):** Implementação ocorrerá somente após `tasks.md` auditado pelo `/vitalia-task-verifier`.
- **P03 (Grounding):** 100% das URLs do Lote 1 e docs de PyMuPDF/FastAPI verificados com `HTTP 200` em `GROUNDING_AUDIT.md`.
- **P04 / P16 (Headers & Mermaid):** Cabeçalhos 2 linhas em `GMT-04:00` e labels Mermaid entre aspas duplas.
- **P06 / P11 / P12 (Segredos, Contratos & Segurança):** `.env` fora do Git, OpenAPI 3.0 limpo, SQL parametrizado e validação Pydantic sem stack trace.
- **P10 / P15 (Didática & Observabilidade):** Comentários didáticos completos e logs estruturados JSONL em todas as etapas.

