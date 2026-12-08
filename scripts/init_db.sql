-- init_db.sql | Vitalia Kit v0.0.1 | 06-12-2026 21:06(GMT-04:00)
-- DDL da tabela conhecimento_cmc201 para busca hibrida (Vetorial 768d + Full-Text Search).

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS conhecimento_cmc201 (
  id BIGSERIAL PRIMARY KEY,
  bloco TEXT NOT NULL CHECK (bloco IN ('BASICOS', 'GERAIS', 'ESPECIFICOS')),
  topico_edital TEXT NOT NULL,           -- ex: 'T06_PODER_LEGISLATIVO', 'LC_93_2003'
  diploma_legal TEXT NOT NULL,           -- ex: 'Regimento Interno Res. 08/2016'
  referencia_artigo TEXT,                -- ex: 'Art. 33 a 41'
  pagina_inicio INTEGER,                 -- Pagina inicial no PDF original (NULL para HTML)
  pagina_fim INTEGER,                    -- Pagina final no PDF original (NULL para HTML)
  chunk_index INTEGER NOT NULL DEFAULT 0,
  conteudo TEXT NOT NULL,
  content_hash CHAR(64) NOT NULL UNIQUE, -- SHA-256 para garantir ingestao idempotente
  source_url TEXT NOT NULL,              -- URL exata da pagina oficial original (FR-010)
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

-- Indice HNSW para busca vetorial aproximada por distancia de cosseno (768 dimensoes)
CREATE INDEX IF NOT EXISTS idx_conhecimento_hnsw
  ON conhecimento_cmc201 USING hnsw (embedding vector_cosine_ops);

-- Indice GIN para busca textual exata em portugues (prazos, siglas e artigos)
CREATE INDEX IF NOT EXISTS idx_conhecimento_tsv
  ON conhecimento_cmc201 USING gin (tsv);

-- Indice B-tree para acelerar pre-filtros por vigencia, bloco e topico do edital
CREATE INDEX IF NOT EXISTS idx_conhecimento_filtro
  ON conhecimento_cmc201 (ativo, bloco, topico_edital);

-- Migracao aditiva idempotente para bases pre-existentes
ALTER TABLE conhecimento_cmc201 ADD COLUMN IF NOT EXISTS pagina_inicio INTEGER;
ALTER TABLE conhecimento_cmc201 ADD COLUMN IF NOT EXISTS pagina_fim INTEGER;

