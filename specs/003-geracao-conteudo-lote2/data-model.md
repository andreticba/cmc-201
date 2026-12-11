<!-- data-model.md | Vitalia Kit v0.0.1 | 11-12-2026 16:51(GMT-04:00) -->
**data-model.md | Vitalia Kit v0.0.1 | 11-12-2026 16:51(GMT-04:00)**

# Modelo de Dados & Contratos — `003-geracao-conteudo-lote2`

## 1. Manifesto de Fontes (`data/fontes_legislacao/manifesto_lote2.json`)

```json
{
  "lote": "lote2_edital_completo",
  "grounding_audit": ".vitalia/memory/data_storage/research/003-geracao-conteudo-lote2_GROUNDING_AUDIT.md",
  "fontes": [
    {
      "id": "cf_1988",
      "bloco": "ESPECIFICOS",
      "topico_edital": "DIREITO_CONSTITUCIONAL",
      "diploma_legal": "Constituicao da Republica Federativa do Brasil de 1988",
      "formato": "html",
      "source_url": "https://www.planalto.gov.br/ccivil_03/constituicao/constituicaocompilado.htm"
    },
    {
      "id": "sintese_portugues",
      "bloco": "BASICOS",
      "topico_edital": "LINGUA_PORTUGUESA",
      "diploma_legal": "Ficha Tecnica - Lingua Portuguesa (Sintaxe, Crase e Regencia)",
      "formato": "markdown",
      "local_path": "data/docs_sintese/lingua_portuguesa.md",
      "source_url": "https://selecon-mt.selecao.net.br/informacoes/102/"
    }
  ]
}
```

- **`formato`:** `"html"` | `"pdf"` | `"markdown"`.
- **`local_path` (opcional):** Quando presente, `fetch_legislacao.py` lê/copia o arquivo local em vez de baixar pela rede (usado para `docs_sintese/*.md` e PDFs locais em `raw/`), preservando `source_url` oficial para rastreabilidade em `conhecimento_cmc201`.

---

## 2. Cronograma Diário (`data/cronograma_dias.json`)

```json
{
  "concurso": "CMC Cargo 201 - Tecnico Legislativo",
  "dias": [
    {
      "dia": 2,
      "titulo": "Direito Administrativo: Organizacao, Atos e Controle",
      "sessao_1": {
        "topicos_edital": ["DIREITO_ADMINISTRATIVO_DL200", "PROCESSO_ADMIN_9784", "IMPROBIDADE_8429"],
        "qtd_questoes": 10
      },
      "sessao_2": {
        "topicos_edital": ["LEI_ORGANICA_CUIABA", "LINGUA_PORTUGUESA", "LAI_12527"],
        "qtd_questoes": 5,
        "escrita_tipo": "micro_escrita",
        "tema_escrita": "Atos administrativos: requisitos de validade e diferenca entre anulacao e revogacao."
      }
    }
  ]
}
```

---

## 3. Variáveis de Ambiente (`.env` / `.env.example` — P11)

```env
# Roteamento LLM para scripts/generate_seed.py (API externa primaria + fallback Ollama local)
LLM_PROVIDER=gemini
LLM_API_KEY=
LLM_MODEL=gemini-2.5-flash
LLM_TIMEOUT_SECONDS=60
OLLAMA_CHAT_MODEL=qwen2.5:7b
```

