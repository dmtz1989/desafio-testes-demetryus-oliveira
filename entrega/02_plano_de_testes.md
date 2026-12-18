# Plano e Estratégia de Testes — RotaCerta API (v1.3)

## 1. Objetivo
Avaliar a qualidade da API antes de ir para produção, verificando se segue as especificações relatadas em (`docs/ESPECIFICACAO.md`), identificando defeitos, riscos de negócio e lacunas de requisito.

---

## 2. Escopo

### Dentro do escopo
* **Endpoints de negócio:**
  * `POST /api/v1/cotacoes` (RF01)
  * `POST /api/v1/viagens` (RF02)
  * `GET /api/v1/viagens/{id}` (RF03)
  * `GET /api/v1/viagens` com filtros e paginação (RF04)
  * `PATCH /api/v1/viagens/{id}/status` (RF05)
* **Rotas de apoio:** `GET /health` e `POST /api/v1/_teste/reset` (RF06).
* **Regras de negócio:** RN01 a RN11 e convenções gerais (formato monetário, ISO 8601, fuso horário `America/Recife` e envelope padrão de erro `{"erros": [...]}`).
* **Revisão de qualidade:** análise crítica da suíte gerada por IA (`revisao_ia/test_gerado_por_ia.py`).
* **Automação e CI:** suíte principal em `pytest` e pipeline no GitHub Actions com relatório de cobertura.

### Fora do escopo
* Testes de carga, estresse e desempenho (k6/Locust).
* Testes de segurança aprofundados (pentest, DAST, fuzzing avançado).
* Persistência em banco de dados real (o sistema armazena dados em memória).
* Correção de bugs no código-fonte (`app/` é imutável no desafio).
* Testes de interface gráfica (o sistema é uma API REST).

---

## 3. Análise de Riscos e Priorização

| Risco | Impacto | Probabilidade | Prioridade | Estratégia de Mitigação |
|---|---|---|---|---|
| Erro de cálculo financeiro (frete mínimo, acréscimo de carga perigosa, desconto de longa distância, pedágio, arredondamento) | Alto | Alta | **P1 — Crítica** | Testes parametrizados e valores-limite (ex.: 1.000 km, `ROUND_HALF_UP`, BITREM 7 eixos). |
| Violações de segurança operacional (Motorista com duas viagens ativas na mesma data, cancelamento de viagem em trânsito, etc.) | Alto | Alta | **P1 — Crítica** | Tabela de decisão (RN11) e testes de transição de estados / conflito `409` (RN09, RN10). |
| Rejeição indevida ou aceitação de dados inválidos em placa, CPF, peso limite e data de partida (fuso UTC vs `America/Recife`) | Médio | Alta | **P2 — Alta** | Partição de equivalência, valor-limite (capacidade máxima, 90 dias) e mock de relógio (`app.relogio.agora_utc`). |
| Contrato e paginação incorretos (`total_paginas`, filtro de placa não normalizado, erro 500 em status inválido, envelope `404` fora do padrão) | Médio | Média | **P2 — Alta** | Testes de contrato HTTP, listagem paginada e validação de esquema de erro. |
| Ambiguidades na especificação gerando interpretações divergentes | Médio | Média | **P3 — Média** | Registro de premissas em `entrega/01_analise_especificacao.md`. |

---

## 4. Níveis e Tipos de Teste
* **Nível:** Testes de **API / Integração de componentes** (usando `TestClient` do FastAPI contra a aplicação em memória, sem necessidade de servidor externo).
* **Tipos:**
  * **Funcionais (caixa-preta):** validação de regras RN01–RN11 e fluxos RF01–RF06.
  * **Negativos e de validação:** entradas ausentes, tipos incompatíveis, limites excedidos e transições inválidas.
  * **Contrato:** status HTTP (`200`, `201`, `204`, `404`, `409`, `422`), campos obrigatórios e envelope padrão de erro.
  * **Regressão (via CI):** execução automática da suíte a cada push no GitHub Actions.

---

## 5. Técnicas de Projeto de Testes
* **Partição de Equivalência:** placas (antiga válida, Mercosul válida, inválida), CPFs (válido com/sem máscara, dígitos repetidos, dígito verificador inválido), tipos de veículo.
* **Análise de Valor-Limite:** `peso_carga_kg` (0, 1, `carga_max_kg`, `carga_max_kg + 1`), `distancia_km` (0.9, 1, 999.9, 1000, 3000, 3000.1), `pracas_pedagio` (-1, 0, 50, 51), `data_partida` (ontem, hoje, +90 dias, +91 dias), `motorista_nome` (0, 1, 100, 101 caracteres).
* **Tabela de Decisão:** combinações de `carga_perigosa` × `motorista_mopp` (RN11) e regras de cálculo de frete (`carga_perigosa` × `distancia >= 1000`).
* **Transição de Estados:** matriz completa do ciclo de vida da viagem (`AGENDADA`, `EM_TRANSITO`, `ENTREGUE`, `CANCELADA` — RN09).

---

## 6. Ambiente e Dados de Teste
* **Ambiente local:** Windows 11, Python 3.12, ambiente virtual `.venv`, `pytest` 8.x, `pytest-cov`, `httpx` e `TestClient` (FastAPI).
* **Ambiente de CI:** GitHub Actions (`ubuntu-latest`, Python 3.12).
* **Controle de tempo:** substituição determinística de `app.relogio.agora_utc` via `monkeypatch`.
* **Dados de teste:** exclusivamente **fictícios** (sem dados pessoais reais), com CPFs válidos gerados para teste e isolamento entre testes garantido via `POST /api/v1/_teste/reset`.

---

## 7. Critérios de Entrada e Saída
* **Entrada:**
  * Pacote original recebido e versionado no repositório privado.
  * Ambiente `.venv` configurado com dependências instaladas e `pytest` executando os 3 testes de exemplo sem erros.
  * Especificação (`docs/ESPECIFICACAO.md`) analisada.
* **Saída:**
  * Regras `RF01`–`RF06` e `RN01`–`RN11` cobertas por casos de teste e matriz de rastreabilidade.
  * Suíte `pytest` executando na raiz sem `FAILED` ou `ERROR` (apenas `PASSED` e `XFAIL` com `reason` referenciando defeitos reais).
  * Todos os defeitos reportados devidamente reproduzidos em `entrega/04_defeitos.md`.
  * Pipeline `.github/workflows/testes.yml` funcional e documentos `T1`–`T8` entregues.

---

## 8. Acompanhamento e Métricas de Progresso
* **Cobertura de requisitos:** percentual de regras (RF01–RF06, RN01–RN11) mapeadas na matriz de rastreabilidade.
* **Cobertura de código:** percentual de linhas cobertas do pacote `app` via `pytest --cov=app`.
* **Status da suíte:** total de testes `PASSED`, `XFAIL` (defeitos abertos) e `FAILED` (meta: 0).
* **Defeitos por severidade:** quantidade de defeitos Críticos, Altos, Médios e Baixos encontrados e confirmados.
* **Cadência de entrega:** commits pequenos e frequentes ao longo do desafio, com push regular para o repositório remoto.
