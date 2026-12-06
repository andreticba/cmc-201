<!-- data-model.md | Vitalia Kit v0.0.1 | 05-12-2026 21:39(GMT-04:00) -->
**data-model.md | Vitalia Kit v0.0.1 | 05-12-2026 21:39(GMT-04:00)**

# Modelo de Dados — `conhecimento_cmc201` (PostgreSQL + pgvector 768d)

## 1. DDL Evoluída (`scripts/init_db.sql`)

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS conhecimento_cmc201 (
  id BIGSERIAL PRIMARY KEY,
  bloco TEXT NOT NULL CHECK (bloco IN ('BASICOS', 'GERAIS', 'ESPECIFICOS')),
  topico_edital TEXT NOT NULL,           -- ex: 'T06_PODER_LEGISLATIVO', 'LC_93_2003'
  diploma_legal TEXT NOT NULL,           -- ex: 'Regimento Interno Res. 08/2016'
  referencia_artigo TEXT,                -- ex: 'Art. 33 a 41'
  chunk_index INTEGER NOT NULL DEFAULT 0,
  conteudo TEXT NOT NULL,
  content_hash CHAR(64) NOT NULL UNIQUE, -- SHA-256 para ingestao idempotente
  source_url TEXT NOT NULL,
  embedding_model TEXT NOT NULL DEFAULT 'embeddinggemma',
  embedding VECTOR(768) NOT NULL,
  tsv TSVECTOR GENERATED ALWAYS AS (
    to_tsvector(
      'portuguese',
      coalesce(diploma_legal, '') || ' ' || coalesce(referencia_artigo, '') || ' ' || coalesce(conteudo, '')
    )
  ) STORED,
  ativo BOOLEAN NOT NULL DEFAULT TRUE,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indice vetorial aproximado (distancia de cosseno em 768 dimensoes)
CREATE INDEX IF NOT EXISTS idx_conhecimento_hnsw
  ON conhecimento_cmc201 USING hnsw (embedding vector_cosine_ops);

-- Indice textual GIN para busca exata em portugues (prazos, artigos, siglas)
CREATE INDEX IF NOT EXISTS idx_conhecimento_tsv
  ON conhecimento_cmc201 USING gin (tsv);

-- Indice B-tree para pre-filtro por vigencia, bloco e topico do edital
CREATE INDEX IF NOT EXISTS idx_conhecimento_filtro
  ON conhecimento_cmc201 (ativo, bloco, topico_edital);
```

## 2. Consulta Híbrida via RRF (Reciprocal Rank Fusion)

Combina ranking vetorial (`<=>` em 768d) com ranking textual (`ts_rank_cd` sobre `tsv`) usando constante `k = 60`:

```sql
WITH vec AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <=> %s::vector) AS r_vec
  FROM conhecimento_cmc201
  WHERE ativo = TRUE AND topico_edital = ANY(%s)
  ORDER BY embedding <=> %s::vector
  LIMIT 20
),
fts AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY ts_rank_cd(tsv, plainto_tsquery('portuguese', %s)) DESC) AS r_fts
  FROM conhecimento_cmc201
  WHERE ativo = TRUE AND topico_edital = ANY(%s)
    AND tsv @@ plainto_tsquery('portuguese', %s)
  LIMIT 20
)
SELECT
  c.id, c.bloco, c.topico_edital, c.diploma_legal, c.referencia_artigo, c.source_url, c.conteudo,
  (COALESCE(1.0 / (60 + vec.r_vec), 0.0) + COALESCE(1.0 / (60 + fts.r_fts), 0.0)) AS rrf_score
FROM conhecimento_cmc201 c
LEFT JOIN vec ON vec.id = c.id
LEFT JOIN fts ON fts.id = c.id
WHERE vec.id IS NOT NULL OR fts.id IS NOT NULL
ORDER BY rrf_score DESC
LIMIT %s;
```

