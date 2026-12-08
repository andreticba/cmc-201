<!-- research-brainstorming.md | Vitalia Kit v0.0.1 | 06-12-2026 20:07(GMT-04:00) -->
**research-brainstorming.md | Vitalia Kit v0.0.1 | 06-12-2026 20:07(GMT-04:00)**

# 🌀 Concepção & Brainstorming — Pipeline Unificado de Ingestão e Busca do Lote 1 (`002-pipeline-ingestao-lote1`)

## 1. Resumo Executivo

Esta concepção estrutura a evolução e configuração do pipeline RAG local do projeto `test_concurso` para ingestão e consulta auditável da **Legislação Municipal de Cuiabá (Lote 1 — Concurso CMC Cargo 201)**, aproveitando os containers existentes de **PostgreSQL** (`localhost:5432`, com criação de banco isolado `concurso_cmc201` + extensão `pgvector`) e **Ollama** (`http://localhost:11434`, com modelo `embeddinggemma` de 768 dimensões).

O pipeline adota uma **arquitetura unificada com adaptadores de entrada** (`HtmlExtractor` via BeautifulSoup e `PdfExtractor` via PyMuPDF) que convertem normas oficiais para um formato intermediário normalizado, seguido por **chunking jurídico por artigo** (`Art. Xº`, `§`, incisos), **ingestão idempotente** (`SHA-256` + `VECTOR(768)` + `TSVECTOR` em português) e **camada dupla de busca e extração** (CLI + servidor FastAPI local em `127.0.0.1` sem autenticação, retornando trecho exato, referência do artigo, página quando disponível e `source_url`).

---

## 2. Delimitação Estruturada de Escopo

### ✅ In-Scope (Entrega desta Iteração)
1. **Infraestrutura Local & Ambiente Python:**
   - Criação de `.venv` Python dedicado na raiz do projeto com dependências fixadas (`psycopg`, `pymupdf`, `beautifulsoup4`, `fastapi`, `uvicorn`, `pytest`).
   - Configuração do `.env` local (P06/P11) apontando para o banco isolado `concurso_cmc201` no PostgreSQL existente e para o Ollama (`embeddinggemma`, 768d).
   - Verificação/habilitação da extensão `pgvector` e aplicação do schema (com suporte a `pagina_inicio` e `pagina_fim` nulos para HTML e preenchidos para PDF).
2. **Coleta Oficial Auditada (P03) & Pipeline Modular (1A):**
   - Manifesto do Lote 1 ancorado nas 3 URLs oficiais validadas com `HTTP 200` no portal da Câmara Municipal de Cuiabá.
   - `scripts/fetch_legislacao.py`: download dos arquivos originais para `data/fontes_legislacao/raw/` e extração unificada via adaptadores:
     - **HTML (`HtmlExtractor` / BeautifulSoup):** texto limpo estruturado (`pagina_inicio = null`, `pagina_fim = null`).
     - **PDF (`PdfExtractor` / PyMuPDF):** texto limpo com marcadores de página `[[PAGE:N]]` para rastreamento de `pagina_inicio` e `pagina_fim`.
   - Evolução de `scripts/ingest_legislacao.py` com modo `--chunk-mode artigo`: quebra semântica por `Art. Xº`, parágrafos (`§`) e incisos, preservando cabeçalho do artigo em sub-chunks longos e preenchendo `referencia_artigo` automaticamente.
3. **Busca & Extração Híbrida (2B — CLI + API Local):**
   - Evolução de `scripts/rag_query_768.py` com filtros por diploma/artigo e retorno estruturado contendo: `conteudo` (trecho verbatim), `diploma_legal`, `referencia_artigo`, `pagina_inicio`, `pagina_fim` e `source_url`.
   - Servidor local **FastAPI** (`127.0.0.1`, sem autenticação para uso estritamente local, com validação de entrada por schema Pydantic) expondo endpoints de busca híbrida RRF e extração direta por artigo/diploma.
4. **Didática & Observabilidade (P10 / P15):**
   - Comentários didáticos completos em todas as etapas que manipulam dados.
   - Logs estruturados detalhados para auditoria (timestamp `GMT-04:00`, `source_url`, formato, páginas/artigos extraídos, `content_hash`, chunks inseridos/ignorados e latência).
5. **Execução Validada do Lote 1:**
   - Ingestão completa e validada das 3 normas municipais de Cuiabá no banco `concurso_cmc201`.

### 🚧 Ideias Estacionadas (Out of Scope)
- OCR para PDFs digitalizados como imagem (assumindo HTML oficial ou PDFs pesquisáveis).
- Autenticação, RBAC ou exposição em rede externa da API FastAPI.
- Ingestão automatizada dos Lotes 2+ (Constituição Federal, Direito Administrativo/Constitucional geral) e geração automática de novos `seed_dia_XX.json`.
- Interface web administrativa para upload/gestão de documentos.

---

## 3. Requisitos de Domínio, Critérios de Sucesso e Matriz P05

### Requisitos-Chave
- **Rastreabilidade Verbatim (FR-L1-01):** Toda busca (CLI e API) retorna `source_url`, `diploma_legal`, `referencia_artigo` (`Art. Xº`, `§`, incisos), `pagina_inicio`/`pagina_fim` (quando PDF) e o trecho exato do texto legal.
- **Pipeline Único com Adaptadores (FR-L1-02):** Mesma rotina de normalização, chunking por artigo, embedding `768d` e upsert idempotente para entradas `.html` e `.pdf`.
- **Observabilidade & Didática (FR-L1-03):** Logs estruturados auditáveis por execução e comentários didáticos explicando cada transformação de dados (P10/P15).

### Enquadramento Preliminar na Matriz P05
| Componente / Alvo | Modalidade P05 | Cenário de Falsificação (TDD) |
| :--- | :--- | :--- |
| Extratores HTML/PDF + marcadores `[[PAGE:N]]` | `[TEST:NEW]` | PDF multi-página sem preservação de número de página ou HTML com tags/scripts vazando para o texto limpo. |
| Chunking jurídico por artigo (`--chunk-mode artigo`) | `[TEST:NEW]` / `[TEST:REFACTOR]` | Artigo dividido sem `referencia_artigo` preenchida ou quebra no meio de inciso/parágrafo sem preservar o cabeçalho do `Art. Xº`. |
| Schema `conhecimento_cmc201` (`pagina_inicio`, `pagina_fim`) | `[TEST:MIGRATION]` | Inserção de chunk PDF falhando por ausência de colunas de página ou quebra de idempotência `ON CONFLICT (content_hash)`. |
| API Local FastAPI + Busca RRF | `[TEST:NEW]` | Endpoint `/search` retornando payload sem `source_url`, `referencia_artigo` ou aceitando `top_k` inválido. |

---

## 4. Rastro Forense de Pesquisa (Grounding P03)

Auditoria conduzida pelo subagente `vitalia-researcher` com status **PASS (6/6 fontes verificadas com HTTP 200)**:
- **Relatório de Auditoria:** [GROUNDING_AUDIT.md](../../.vitalia/memory/data_storage/research/lote1_legislacao_cuiaba/GROUNDING_AUDIT.md)
- **Ledger de Evidências:** [evidence.jsonl](../../.vitalia/memory/data_storage/research/lote1_legislacao_cuiaba/evidence.jsonl)

### Fontes Oficiais Validadas (Lote 1 — Câmara Municipal de Cuiabá)
1. **Lei Orgânica do Município de Cuiabá (05/04/1990):** `https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/O11990.html` — `HTTP 200` (HTML)
2. **Regimento Interno da Câmara Municipal de Cuiabá (Resolução nº 08/2016):** `https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/R82016.html` — `HTTP 200` (HTML)
3. **Estatuto dos Servidores Públicos de Cuiabá (LC nº 93/2003):** `https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/C932003.html` — `HTTP 200` (HTML)

### Referências Técnicas Validadas
- **PyMuPDF (Extração por página):** `https://pymupdf.readthedocs.io/en/latest/recipes-text.html` — `HTTP 200`
- **PyMuPDF (PyPI):** `https://pypi.org/project/pymupdf/` — `HTTP 200`
- **FastAPI:** `https://fastapi.tiangolo.com/` — `HTTP 200`

