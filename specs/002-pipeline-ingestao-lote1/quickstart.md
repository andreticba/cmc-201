<!-- quickstart.md | Vitalia Kit v0.0.1 | 06-12-2026 20:39(GMT-04:00) -->
**quickstart.md | Vitalia Kit v0.0.1 | 06-12-2026 20:39(GMT-04:00)**

# 🚀 Quickstart — Pipeline Lote 1 (`002-pipeline-ingestao-lote1`)

```bash
# 1. Criar e ativar .venv dedicado
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Baixar modelo de embedding 768d no Ollama existente
ollama pull embeddinggemma

# 3. Criar banco isolado concurso_cmc201 no PostgreSQL existente e aplicar DDL
createdb -h localhost -U ai-control_admin concurso_cmc201
psql -h localhost -U ai-control_admin -d concurso_cmc201 -f scripts/init_db.sql

# 4. Baixar e normalizar Lote 1 (HTML/PDF unificado)
python3 scripts/fetch_legislacao.py --manifest data/fontes_legislacao/manifesto_lote1.json

# 5. Ingerir no pgvector(768) com chunking por artigo
python3 scripts/ingest_legislacao.py --manifest data/fontes_legislacao/manifesto_lote1.json --chunk-mode artigo

# 6. Consultar via CLI ou subir API FastAPI local
python3 scripts/rag_query_768.py --query "prazo posse exercicio" --topicos LC_93_2003 --top-k 5
uvicorn scripts.rag_api:app --host 127.0.0.1 --port 8000
```

