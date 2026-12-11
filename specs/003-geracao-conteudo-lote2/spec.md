<!-- spec.md | Vitalia Kit v0.0.1 | 11-12-2026 16:39(GMT-04:00) -->
**spec.md | Vitalia Kit v0.0.1 | 11-12-2026 16:39(GMT-04:00)**

# Especificação Funcional — `003-geracao-conteudo-lote2`

## 1. Visão Geral & Propósito (P00)

Expandir o sistema **Sprint CMC-201** para cobrir **100% do conteúdo programático do Edital nº 001/2026-CMC** (Cargo 201 — Técnico Legislativo, prova em `20/12/2026`) no banco vetorial `conhecimento_cmc201` (`pgvector(768)`) e automatizar a geração, validação e publicação local dos pacotes diários `seed_dia_02.json` a `seed_dia_12.json`, além de tornar o frontend resiliente quando um dia ainda não possuir pacote gerado.

---

## 2. Declaração de Impacto ao Usuário Final (P02 — 5 Vetores)

| Vetor | Avaliação & Controles |
| :--- | :--- |
| **Multi-Tenancy** | Não aplicável (uso estritamente monousuário local); banco isolado `concurso_cmc201` mantém separação de outros projetos no mesmo PostgreSQL. |
| **RBAC** | Não aplicável para geração local via CLI; chaves de API externa ficam restritas ao `.env` do usuário operador. |
| **Privacidade / LGPD** | Nenhum dado pessoal sensível é trafegado; prompts enviados à API externa contêm apenas trechos públicos de legislação e instruções pedagógicas. Credenciais nunca são gravadas em logs (`audit_logger.py` sanitiza segredos — P06). |
| **Performance** | Ingestão em lote idempotente por `content_hash`; geração em lote suporta seleção de dia único (`--dia 02`) ou faixa (`--dias 02-12`) com timeout configurável e fallback imediato para Ollama local. |
| **Input Validation** | Toda saída gerada pelo LLM passa obrigatoriamente pelo validador estrito (`validate_seed_json.py`: schema, 4 alternativas, `fonte_url` `http(s)://`, bloqueio *Noções de Fotografia*) antes de ser gravada em `data/` e `frontend/public/data/`. Frontend valida `Content-Type` antes de executar `JSON.parse`. |

---

## 3. User Stories Priorizadas & Cenários BDD (`Given / When / Then`)

### US-01 (P1 — Crítica): Base RAG Completa do Edital (`Lote 2+`)
Como estudante, quero que todas as normas e tópicos restantes do Edital `001/2026-CMC` estejam ingeridos em `conhecimento_cmc201` para que qualquer dia do cronograma (`02` a `12`) tenha lastro normativo real.

- **Cenário 1.1 (Coleta & Ingestão Lote 2+):**
  - **Given** um manifesto P03 (`data/fontes_legislacao/manifesto_lote2.json`) com as 11 normas federais validadas (`HTTP 200`) e fontes complementares/fichas locais (`docs_sintese/*.md`) para tópicos não-legais e fallback do Manual de Redação da Presidência;
  - **When** executo o pipeline de coleta e ingestão (`fetch_legislacao.py` e `ingest_legislacao.py`);
  - **Then** todos os documentos são segmentados, vetorizados em `768` dimensões (`embeddinggemma`) e gravados de forma idempotente na tabela `conhecimento_cmc201` preservando `bloco`, `topico_edital`, `diploma_legal`, `referencia_artigo` e `source_url`.

### US-02 (P1 — Crítica): Orquestração de Geração de Pacotes (`seed_dia_02..12`)
Como estudante, quero gerar automaticamente os arquivos `seed_dia_XX.json` ancorados no RAG para estudar os Dias `02` a `12` sem depender de criação manual um a um.

- **Cenário 2.1 (Geração via API Externa Primária):**
  - **Given** `conhecimento_cmc201` populado, `data/cronograma_dias.json` mapeando os tópicos dos Dias `02` a `12`, e `LLM_PROVIDER`/`LLM_API_KEY` configurados no `.env`;
  - **When** executo `scripts/generate_seed.py --dia 02` (ou `--dias 02-12`);
  - **Then** o script consulta o RAG híbrido para os tópicos do dia, gera o pacote completo (`Texto de Aquecimento`, `Radar`, `Sessão 1` com `10` questões, `Sessão 2` com `5` questões + escrita), valida com `validate_seed_json.py` e grava em `data/seed_dia_02.json` e `frontend/public/data/seed_dia_02.json`.
- **Cenário 2.2 (Fallback Automático para Ollama Local):**
  - **Given** falha, timeout, ausência de `LLM_API_KEY` ou erro HTTP na API externa configurada;
  - **When** `scripts/generate_seed.py` solicita a geração ao `scripts/llm_client.py`;
  - **Then** o cliente realiza fallback automático para o Ollama local (`OLLAMA_BASE_URL` + `OLLAMA_CHAT_MODEL`), registra o evento sanitizado no log de auditoria e conclui a geração sem vazar credenciais.
- **Cenário 2.3 (Bloqueio de Saída Inválida ou Não Conforme):**
  - **Given** uma resposta do LLM que contenha termo proibido pela Retificação nº 01/2026 ("fotografia"), menos de `4` alternativas ou `fonte_url` ausente/inválido;
  - **When** o orquestrador submete o JSON gerado ao gate de validação;
  - **Then** a gravação em `data/` e `frontend/public/data/` é abortada e o erro de validação é reportado de forma explícita.

### US-03 (P2 — Importante): Resiliência na Seleção de Dias no Frontend
Como estudante, quero receber uma mensagem clara quando selecionar um dia cujo pacote `seed_dia_XX.json` ainda não foi gerado, em vez de ver um erro técnico de parse JSON (`Unexpected token '<'`).

- **Cenário 3.1 (Dia Ausente com Fallback HTML do Vite):**
  - **Given** que `frontend/public/data/seed_dia_04.json` não existe e o servidor retorna `404` ou `200` com `Content-Type: text/html` (`<!doctype html>...`);
  - **When** seleciono o Dia `04` na interface (`frontend/src/App.tsx`);
  - **Then** a interface exibe mensagem amigável informando que o pacote do Dia `04` ainda não foi gerado/disponibilizado (sugerindo importar manualmente ou gerar via pipeline), sem tentar executar `JSON.parse` sobre HTML.

---

## 4. Comportamentos Estáveis a Preservar & Defeitos a Reproduzir

- **Comportamentos Estáveis a Preservar:**
  - Fluxo atual de `data/seed_dia_01.json` e `frontend/public/data/seed_dia_01.json`.
  - Contrato do validador `scripts/validate_seed_json.py` e esquema da tabela `conhecimento_cmc201` (`VECTOR(768)`).
  - Funcionamento offline-first do frontend (`localStorage`, importação manual de JSON, máquina de estados `PRE_SESSAO` → `BATERIA_ATIVA` → `DEBRIEFING_E_RADAR`).
- **Defeito a Reproduzir (`[TEST:BUGFIX]`):**
  - Ao buscar `/data/seed_dia_04.json` quando o arquivo não existe no Vite dev server, a resposta `200 text/html` (`<!doctype html>`) provoca `SyntaxError: Unexpected token '<'`.

---

## 5. Requisitos Funcionais & Critérios de Sucesso

### Requisitos Funcionais
- **FR-001:** O sistema MUST disponibilizar `data/fontes_legislacao/manifesto_lote2.json` cobrindo as normas federais validadas (`HTTP 200`), normas complementares do Edital e suporte a fontes locais verificadas (`docs_sintese/*.md` e PDFs locais em `raw/`).
- **FR-002:** O pipeline de ingestão MUST suportar chunking e indexação tanto de normas legais (`--chunk-mode artigo`) quanto de fichas Markdown (`docs_sintese/*.md`), mantendo `VECTOR(768)`, `content_hash` SHA-256 e `source_url NOT NULL`.
- **FR-003:** O sistema MUST disponibilizar `data/cronograma_dias.json` mapeando os Dias `01` a `12` para seus respectivos `topicos_edital`, `bloco` e tema de escrita/discursiva.
- **FR-004:** O módulo `scripts/llm_client.py` MUST implementar roteamento agnóstico via `.env` (`LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `OLLAMA_CHAT_MODEL`) com fallback automático para Ollama local quando a API externa falhar ou não estiver configurada.
- **FR-005:** O script `scripts/generate_seed.py` MUST consultar o RAG híbrido (`rag_query_768.search_hybrid`), gerar o JSON completo do dia solicitado (`--dia` ou `--dias`) e implementar `--help` didático (P10).
- **FR-006:** O `scripts/generate_seed.py` MUST validar o pacote gerado com `scripts/validate_seed_json.py` antes de persistir em `data/seed_dia_XX.json` e copiar automaticamente para `frontend/public/data/seed_dia_XX.json`.
- **FR-007:** O sistema MUST sanitizar `LLM_API_KEY` e quaisquer credenciais em todos os logs (`audit_logger.py`) e mensagens de erro (P06/P12).
- **FR-008:** O frontend (`frontend/src/App.tsx`) MUST verificar `resp.ok` e `Content-Type` JSON antes de parsear a resposta de `/data/seed_dia_XX.json`, exibindo mensagem amigável se o pacote estiver ausente.

### Critérios de Sucesso Mensuráveis
- **SC-001:** 100% das normas federais do `manifesto_lote2.json` e fichas em `docs_sintese/` são ingeríveis no `conhecimento_cmc201` sem erro e com `VECTOR(768)` válido.
- **SC-002:** `scripts/generate_seed.py --dia XX` gera um `seed_dia_XX.json` válido segundo `validate_seed_json.py` e idêntico (byte a byte) em `data/` e `frontend/public/data/`.
- **SC-003:** Em simulação de falha da API externa, `llm_client.py` aciona o fallback Ollama local em 100% dos casos testados sem expor `LLM_API_KEY`.
- **SC-004:** Pacotes gerados com termo proibido ("fotografia") ou `fonte_url` inválido são bloqueados em 100% dos casos antes da gravação em disco.
- **SC-005:** Selecionar um dia ausente com retorno HTML do Vite exibe mensagem amigável no frontend sem lançar `Unexpected token '<'`.

---

## 6. Matriz Preliminar de Verificação Comportamental (P05)

| ID | Modalidade | Alvo | Cenário de Falsificação |
| :--- | :--- | :--- | :--- |
| **P05-01** | `[TEST:NEW]` | `scripts/llm_client.py` | Simular erro HTTP/timeout na API externa e verificar acionamento do Ollama local; simular falha total e verificar ausência de vazamento de `LLM_API_KEY`. |
| **P05-02** | `[TEST:NEW]` | `scripts/generate_seed.py` | Simular saída LLM com `"fotografia"` ou `fonte_url` inválido e comprovar que nenhum arquivo é criado/sobrescrito em `data/` ou `frontend/public/data/`. |
| **P05-03** | `[TEST:NEW]` | `scripts/ingest_legislacao.py` | Ingerir ficha Markdown (`docs_sintese/*.md`) em modo dry-run/mock e comprovar geração de chunks com `source_url` e `content_hash` válidos. |
| **P05-04** | `[TEST:BUGFIX]` | `frontend/src/App.tsx` | Simular `fetch` retornando `200 text/html` (`<!doctype html>`) para `/data/seed_dia_04.json` e comprovar exibição da mensagem amigável sem erro de `JSON.parse`. |

