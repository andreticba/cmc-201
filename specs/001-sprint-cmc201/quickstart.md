<!-- quickstart.md | Vitalia Kit v0.0.1 | 05-12-2026 21:39(GMT-04:00) -->
**quickstart.md | Vitalia Kit v0.0.1 | 05-12-2026 21:39(GMT-04:00)**

# Guia Rápido (Quickstart) — Sprint CMC-201

## 1. Trilha 1 — Frontend MVP (Pronto para 07/12/2026)

```bash
cd frontend
npm install
npm test        # Executa testes Vitest (máquina de estados, timer, placar e contador de linhas)
npm run dev     # Abre o app localmente (carrega public/data/seed_dia_01.json automaticamente)
```

## 2. Trilha 2 — Containers Ollama + PostgreSQL (`pgvector(768)`)

1. Baixe o modelo de embedding recomendado no seu container Ollama:
   ```bash
   ollama pull embeddinggemma
   ```
2. Copie o template de ambiente e configure as credenciais locais (P06):
   ```bash
   cp .env.example .env
   # Edite DATABASE_URL, OLLAMA_BASE_URL e OLLAMA_EMBED_MODEL conforme seus containers
   ```
3. Inicialize a tabela `conhecimento_cmc201` com `scripts/init_db.sql`, coloque os arquivos do Lote 1 (Legislação Municipal) em `data/fontes_legislacao/` e execute os scripts com `--help` para ver exemplos completos:
   ```bash
   python3 scripts/validate_seed_json.py --help
   python3 scripts/ingest_legislacao.py --help
   python3 scripts/rag_query_768.py --help
   ```

