<!-- quickstart.md | Vitalia Kit v0.0.1 | 11-12-2026 16:51(GMT-04:00) -->
**quickstart.md | Vitalia Kit v0.0.1 | 11-12-2026 16:51(GMT-04:00)**

# Quickstart — `003-geracao-conteudo-lote2`

## 1. Coletar e Ingerir o Lote 2+ (Normas Federais + Fichas de Síntese)
```bash
.venv/bin/python scripts/fetch_legislacao.py --manifesto data/fontes_legislacao/manifesto_lote2.json
.venv/bin/python scripts/ingest_legislacao.py --manifesto data/fontes_legislacao/manifesto_lote2.json --chunk-mode auto
```

## 2. Configurar LLM no `.env`
Defina `LLM_PROVIDER` (`gemini` ou `openai`), `LLM_API_KEY` e `OLLAMA_CHAT_MODEL` (fallback local).

## 3. Gerar, Validar e Publicar os Dias `02` a `12`
```bash
# Testar sem gravar em disco
.venv/bin/python scripts/generate_seed.py --dia 02 --dry-run

# Gerar e sincronizar automaticamente em data/ e frontend/public/data/
.venv/bin/python scripts/generate_seed.py --dias 02-12
```

