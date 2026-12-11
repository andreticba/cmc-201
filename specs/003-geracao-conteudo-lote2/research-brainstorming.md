<!-- research-brainstorming.md | Vitalia Kit v0.0.1 | 11-12-2026 16:25(GMT-04:00) -->
**research-brainstorming.md | Vitalia Kit v0.0.1 | 11-12-2026 16:25(GMT-04:00)**

# 🌀 Concepção de Feature — `003-geracao-conteudo-lote2`

## 1. Resumo Executivo

Desbloquear a produção completa e automatizada dos pacotes diários de estudo (`seed_dia_02.json` a `seed_dia_12.json`) para o concurso **CMC Cargo 201 — Técnico Legislativo** (Edital nº 001/2026-CMC, prova em 20/12/2026).

Atualmente, apenas o Lote 1 (3 normas municipais de Cuiabá) está preparado para o RAG (`conhecimento_cmc201`) e apenas `seed_dia_01.json` existe no frontend (`frontend/public/data/`), causando erro de parse JSON (`Unexpected token '<'`) ao selecionar outros dias na interface. Esta iniciativa expande a base vetorial `pgvector(768)` para cobrir **todo o conteúdo programático do Edital**, implementa um **orquestrador de geração de pacotes (`generate_seed.py`)** via **API externa configurável com fallback para Ollama local**, valida e sincroniza os JSONs para o frontend, e melhora a UX para dias ainda não gerados.

---

## 2. Delimitação Estruturada de Escopo

### ✅ In-Scope (Entrega Essencial)
1. **Expansão Completa da Base RAG (Lote 2+):**
   - Criar manifesto(s) P03 cobrindo as demais normas e tópicos do Edital `001/2026-CMC` (Legislação Federal, Constitucional, Administrativo, Arquivologia, Contabilidade Pública/LRF, Segurança do Trabalho/NRs, LGPD, Ética, Redação Oficial e fichas técnicas de síntese para disciplinas não-legais como Português, Raciocínio Lógico, Informática e História/Geografia de MT).
   - Executar coleta e ingestão no PostgreSQL (`conhecimento_cmc201`, `VECTOR(768)`) reutilizando o pipeline existente (`fetch_legislacao.py` + `ingest_legislacao.py`).
2. **Orquestrador de Geração de Pacotes (`scripts/generate_seed.py`):**
   - Consultar o RAG híbrido (`conhecimento_cmc201`) por tópico do cronograma diário.
   - Gerar `seed_dia_XX.json` (Texto de Aquecimento, Radar, Sessão 1 com 10 questões, Sessão 2 com 5 questões + escrita) no padrão Selecon e com `fontes_originais[]` / `fonte_url` obrigatórios.
   - Suportar roteamento LLM agnóstico via `.env` (P11): **API externa primária** (ex.: Gemini/OpenAI) com **fallback automático para Ollama local** (`OLLAMA_CHAT_MODEL`).
   - Validar cada saída com `scripts/validate_seed_json.py` (incluindo bloqueio à Retificação nº 01/2026 — sem *Noções de Fotografia*) e sincronizar automaticamente `data/seed_dia_XX.json` ↔ `frontend/public/data/seed_dia_XX.json`.
3. **Melhoria de UX no Frontend (`frontend/src/App.tsx`):**
   - Tratar resposta `404` / HTML fallback (quando `seed_dia_XX.json` ainda não existir) com mensagem clara e amigável na UI em vez de exibir erro cru de `JSON.parse`.

### 🚧 Ideias Estacionadas (Out-of-Scope)
- Integração em tempo real do Frontend React com a API FastAPI (`scripts/rag_api.py`).
- Autenticação multiusuário, RBAC ou deploy em nuvem.
- Correção automática de discursivas via endpoint HTTP no frontend.

---

## 3. Requisitos de Domínio, Critérios de Sucesso e Matriz P05

- **Conformidade Editalícia (Retificação nº 01/2026):** Proibição absoluta de questões sobre *Noções de Fotografia*; 4 alternativas (`A`–`D`) por questão; `fonte_url` e `fontes_originais[]` válidos (`http(s)://`).
- **Segurança & Governança (P06/P11/P12):** Chaves de API externa exclusivamente em `.env`; nenhuma credencial em logs (`audit_logger.py`).
- **Enquadramento Preliminar P05:**
  - `[TEST:NEW]` Testes unitários/contrato para o cliente LLM (API externa + fallback Ollama), orquestrador de geração e sincronização de arquivos, com Cenários de Falsificação explícitos (ex.: falha da API externa aciona Ollama; JSON inválido ou com "fotografia" é rejeitado antes de ir para `frontend/public/data/`).
  - `[TEST:BUGFIX]` Teste de componente frontend (`App.tsx` / Vitest) garantindo mensagem amigável quando o servidor retorna HTML/404 em vez de JSON válido.

---

## 4. Rastro Forense de Pesquisa (P03)

- **Relatório de Auditoria:** [003-geracao-conteudo-lote2_GROUNDING_AUDIT.md](file:///home/andre/projetos/assistidos/test_concurso/.vitalia/memory/data_storage/research/003-geracao-conteudo-lote2_GROUNDING_AUDIT.md)
- **Achados Principais:**
  - **11 URLs federais validadas com HTTP `200` (`text/html`)** no portal `planalto.gov.br` (CF/88, DL 200/1967, Lei 9.784/1999, Lei 8.429/1992, Lei 12.527/2011, LC 95/1998, Lei 8.159/1991, Lei 4.320/1964, LC 101/2000, Lei 13.709/2018 e Decreto 1.171/1994).
  - **Ponto de atenção técnico:** O host `www4.planalto.gov.br` (Manual de Redação da Presidência PDF) resetou conexões automatizadas via `curl` (`Connection reset by peer`), devendo ser tratado na fase de planejamento (`/vitalia-spec-plan`) com fonte alternativa oficial/espelho ou ingestão a partir de PDF local verificado.

