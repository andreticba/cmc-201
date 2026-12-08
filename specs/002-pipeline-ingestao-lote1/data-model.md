<!-- data-model.md | Vitalia Kit v0.0.1 | 06-12-2026 20:39(GMT-04:00) -->
**data-model.md | Vitalia Kit v0.0.1 | 06-12-2026 20:39(GMT-04:00)**

# 🗄️ Modelo de Dados — `002-pipeline-ingestao-lote1`

## 1. Tabela PostgreSQL `conhecimento_cmc201` (Migração Aditiva)

Banco isolado: `concurso_cmc201` (PostgreSQL `localhost:5432`, extensão `vector`).

| Coluna | Tipo | Restrição | Descrição |
| :--- | :--- | :--- | :--- |
| `id` | `BIGSERIAL` | `PRIMARY KEY` | Identificador sequencial. |
| `bloco` | `TEXT` | `NOT NULL CHECK (bloco IN ('BASICOS', 'GERAIS', 'ESPECIFICOS'))` | Bloco do edital (`ESPECIFICOS` para Lote 1). |
| `topico_edital` | `TEXT` | `NOT NULL` | Chave de pré-filtro (ex.: `LEI_ORGANICA_CUIABA`, `REGIMENTO_INTERNO_CMC`, `LC_93_2003`). |
| `diploma_legal` | `TEXT` | `NOT NULL` | Nome oficial do diploma legal. |
| `referencia_artigo` | `TEXT` | `NULL` | Artigo, parágrafo e inciso detectados (ex.: `Art. 24, § 1º`). |
| `pagina_inicio` | `INTEGER` | `NULL` (NOVO) | Página inicial no PDF original (`NULL` para fontes HTML). |
| `pagina_fim` | `INTEGER` | `NULL` (NOVO) | Página final no PDF original (`NULL` para fontes HTML). |
| `chunk_index` | `INTEGER` | `NOT NULL DEFAULT 0` | Índice sequencial do chunk no documento. |
| `conteudo` | `TEXT` | `NOT NULL` | Trecho verbatim do texto legal (sem marcadores `[[PAGE:N]]`). |
| `content_hash` | `CHAR(64)` | `NOT NULL UNIQUE` | SHA-256 determinístico para idempotência. |
| `source_url` | `TEXT` | `NOT NULL` | URL oficial validada com HTTP 200 (FR-010 / P03). |
| `embedding_model` | `TEXT` | `NOT NULL DEFAULT 'embeddinggemma'` | Modelo utilizado na vetorização. |
| `embedding` | `VECTOR(768)` | `NOT NULL` | Vetor de 768 dimensões (`embeddinggemma`). |
| `tsv` | `TSVECTOR` | `GENERATED ALWAYS AS (...) STORED` | Índice textual em português (`diploma_legal + referencia_artigo + conteudo`). |
| `ativo` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Flag de vigência. |
| `metadata` | `JSONB` | `NOT NULL DEFAULT '{}'::jsonb` | Metadados extras (ex.: `formato`, `chunk_mode`). |
| `ingested_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Timestamp de ingestão. |

---

## 2. Manifesto de Coleta (`data/fontes_legislacao/manifesto_lote1.json`)

```json
{
  "lote": "lote1_legislacao_cuiaba",
  "fontes": [
    {
      "id": "lei_organica_cuiaba",
      "bloco": "ESPECIFICOS",
      "topico_edital": "LEI_ORGANICA_CUIABA",
      "diploma_legal": "Lei Organica do Municipio de Cuiaba (05/04/1990)",
      "formato": "html",
      "source_url": "https://legislativo.camaracuiaba.mt.gov.br/Arquivo/Documents/legislacao/html/O11990.html"
    }
  ]
}
```

---

## 3. Log Estruturado de Auditoria (`logs/pipeline_audit.jsonl`)

Cada linha é um objeto JSON:
- `timestamp`: string ISO/GMT-04:00 (`DD-MM-YYYY HH:MM:SS(GMT-04:00)`)
- `stage`: `"fetch"` | `"extract"` | `"chunk"` | `"ingest"` | `"query"`
- `status`: `"ok"` | `"error"`
- `diploma_legal`: string
- `source_url`: string (sanitizada)
- `formato`: `"html"` | `"pdf"` | `null`
- `metrics`: `{ "pages": int|null, "articles": int, "chunks_total": int, "inserted": int, "skipped": int, "latency_ms": float }`

