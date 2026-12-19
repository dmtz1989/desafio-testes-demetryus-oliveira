# Relatório de Defeitos — RotaCerta API (v1.3)

Todos os defeitos abaixo foram reproduzidos contra a versão 1.3 da API usando a suíte `pytest` em `tests/test_rotacerta.py` (`164 passed, 42 xfailed`).

---

## Resumo por Severidade

| Severidade | Quantidade | IDs |
|---|---|---|
| **Crítica** | 4 | DEF-04, DEF-09, DEF-10, DEF-11 |
| **Alta** | 7 | DEF-02, DEF-03, DEF-05, DEF-07, DEF-08, DEF-15, DEF-16 |
| **Média** | 5 | DEF-01, DEF-06, DEF-12, DEF-13, DEF-17 |
| **Baixa** | 1 | DEF-14 |
| **Total** | **17** | DEF-01 a DEF-17 |

---

### DEF-01 — Placa em minúsculas não é normalizada antes da validação
* **Regra violada:** RN01
* **Severidade:** Média | **Prioridade:** Média
* **Causa provável:** `app/validacoes.py` (`normalizar_placa`) não aplica `.upper()`.
* **Passos para reproduzir:** `POST /api/v1/viagens` com `placa="abc-1234"`, `"abc1234"` ou `"abc1d23"`.
* **Resultado esperado:** `201` com `placa` armazenada em maiúsculas e sem hífen (`"ABC1234"`, `"ABC1D23"`).
* **Resultado obtido:** `422` rejeitando placa válida.
* **Teste automatizado:** `tests/test_rotacerta.py::test_placa_em_minusculas_e_normalizada`

### DEF-02 — CPF com 11 dígitos iguais é aceito como válido
* **Regra violada:** RN02
* **Severidade:** Alta | **Prioridade:** Alta
* **Causa provável:** `app/validacoes.py` (`cpf_valido`) não verifica se todos os dígitos são iguais (`len(set(c)) == 1`).
* **Passos para reproduzir:** `POST /api/v1/viagens` com `motorista_cpf="111.111.111-11"` (ou qualquer sequência de `000...` a `999...`).
* **Resultado esperado:** `422` com erro no campo `motorista_cpf`.
* **Resultado obtido:** `201`, viagem criada com CPF inválido.
* **Teste automatizado:** `tests/test_rotacerta.py::test_cpf_com_digitos_iguais_e_rejeitado`

### DEF-03 — Peso igual à carga máxima do veículo é rejeitado
* **Regra violada:** RN04
* **Severidade:** Alta | **Prioridade:** Alta
* **Causa provável:** `app/regras.py` (`validar_cotacao`) usa `>= tipo["carga_max_kg"]` em vez de `>`.
* **Passos para reproduzir:** `POST /api/v1/cotacoes` com `tipo_veiculo="VUC"` e `peso_carga_kg=3000` (idem para os demais tipos no limite).
* **Resultado esperado:** `200`, pois a carga máxima é inclusiva.
* **Resultado obtido:** `422` rejeitando o limite exato.
* **Teste automatizado:** `tests/test_rotacerta.py::test_peso_igual_a_carga_maxima_e_aceito`

### DEF-04 — Adicional de 20% de carga perigosa incide sobre carga e descarga
* **Regra violada:** RN06.2
* **Severidade:** Crítica | **Prioridade:** Alta (impacto financeiro direto)
* **Causa provável:** `app/calculo.py` (`calcular`) soma `carga_descarga` antes de multiplicar por `1 + ADICIONAL_CARGA_PERIGOSA`.
* **Passos para reproduzir:** `POST /api/v1/cotacoes` com `tipo_veiculo="TRUCK"`, `distancia_km=100`, `peso_carga_kg=5000`, `carga_perigosa=true`.
* **Resultado esperado:** `frete_minimo = "600.00"` (`3,50 × 100 × 1,20 + 180,00`).
* **Resultado obtido:** `frete_minimo = "636.00"` (`(350 + 180) × 1,20`).
* **Teste automatizado:** `tests/test_rotacerta.py::test_carga_perigosa_incide_apenas_sobre_distancia`

### DEF-05 — Desconto de longa distância não é aplicado em exatamente 1.000 km
* **Regra violada:** RN06.4
* **Severidade:** Alta | **Prioridade:** Alta
* **Causa provável:** `app/calculo.py` (`calcular`) usa `distancia > DISTANCIA_DESCONTO_KM` em vez de `>=`.
* **Passos para reproduzir:** `POST /api/v1/cotacoes` com `tipo_veiculo="TOCO"`, `distancia_km=1000`, `peso_carga_kg=3000`.
* **Resultado esperado:** `frete_minimo = "2628.00"` (`(2800 + 120) × 0,90`).
* **Resultado obtido:** `frete_minimo = "2920.00"` (sem desconto).
* **Teste automatizado:** `tests/test_rotacerta.py::test_desconto_longa_distancia_em_1000_km`

### DEF-06 — Arredondamento utiliza `float`/`round()` (meio para par) em vez de `ROUND_HALF_UP`
* **Regra violada:** RN06.5 / RN07
* **Severidade:** Média | **Prioridade:** Média
* **Causa provável:** `app/calculo.py` (`calcular`) converte `Decimal` para `float` e usa `round(x, 2)`.
* **Passos para reproduzir:** `POST /api/v1/cotacoes` com `tipo_veiculo="VUC"`, `distancia_km=1007.5` (ou `1012.5`, `1013.5`).
* **Resultado esperado:** `frete_minimo = "1976.18"` (`1976.175` arredondado meio para cima).
* **Resultado obtido:** `frete_minimo = "1976.17"` (ou divergência por ponto flutuante/meio para par).
* **Teste automatizado:** `tests/test_rotacerta.py::test_arredondamento_meio_para_cima_rn06`

### DEF-07 — Pedágio do `BITREM` cobra 6 eixos em vez de 7
* **Regra violada:** RN07
* **Severidade:** Alta | **Prioridade:** Alta (prejuízo financeiro em todo pedágio de BITREM)
* **Causa provável:** `app/config.py` define `"BITREM": 6` em `EIXOS_PEDAGIO`.
* **Passos para reproduzir:** `POST /api/v1/cotacoes` com `tipo_veiculo="BITREM"`, `distancia_km=100`, `peso_carga_kg=1000`, `pracas_pedagio=1`.
* **Resultado esperado:** `pedagio = "51.80"` (`7,40 × 7 × 1`).
* **Resultado obtido:** `pedagio = "44.40"` (`7,40 × 6 × 1`).
* **Teste automatizado:** `tests/test_rotacerta.py::test_pedagio_por_tipo_de_veiculo[BITREM-51.80]`

### DEF-08 — Data de partida a exatamente 90 dias de hoje é rejeitada
* **Regra violada:** RN08
* **Severidade:** Alta | **Prioridade:** Média
* **Causa provável:** `app/regras.py` (`validar_viagem`) usa `>= config.JANELA_AGENDAMENTO_DIAS` em vez de `>`.
* **Passos para reproduzir:** `POST /api/v1/viagens` com `data_partida` igual a `hoje + 90 dias`.
* **Resultado esperado:** `201` (90 dias inclusive).
* **Resultado obtido:** `422` rejeitando a data limite.
* **Teste automatizado:** `tests/test_rotacerta.py::test_data_partida_exatamente_90_dias_aceita`

### DEF-09 — Sistema permite cancelar viagem com status `EM_TRANSITO`
* **Regra violada:** RN09
* **Severidade:** Crítica | **Prioridade:** Alta (quebra de integridade operacional)
* **Causa provável:** `app/regras.py` inclui `StatusViagem.CANCELADA` em `TRANSICOES[StatusViagem.EM_TRANSITO]`.
* **Passos para reproduzir:** Criar viagem → `PATCH /api/v1/viagens/{id}/status` para `EM_TRANSITO` → `PATCH` para `CANCELADA`.
* **Resultado esperado:** `409` (apenas `AGENDADA` pode ser cancelada).
* **Resultado obtido:** `200`, viagem em trânsito cancelada.
* **Teste automatizado:** `tests/test_rotacerta.py::test_nao_permite_cancelar_viagem_em_transito`

### DEF-10 — Motorista com viagem `EM_TRANSITO` não é bloqueado para nova viagem na mesma data
* **Regra violada:** RN10
* **Severidade:** Crítica | **Prioridade:** Alta (conflito de alocação de motorista)
* **Causa provável:** `app/regras.py` define `STATUS_ATIVOS = {StatusViagem.AGENDADA}`, omitindo `StatusViagem.EM_TRANSITO`.
* **Passos para reproduzir:** Criar viagem na data `D` → alterar status para `EM_TRANSITO` → criar nova viagem com o mesmo CPF e data `D`.
* **Resultado esperado:** `409` com erro no campo `motorista_cpf`.
* **Resultado obtido:** `201`, permitindo dupla alocação.
* **Teste automatizado:** `tests/test_rotacerta.py::test_motorista_em_transito_bloqueia_nova_viagem_mesma_data`

### DEF-11 — Carga perigosa é aceita quando `motorista_mopp` é omitido
* **Regra violada:** RN11
* **Severidade:** Crítica | **Prioridade:** Alta (risco grave de segurança e conformidade)
* **Causa provável:** `app/modelos.py` define `motorista_mopp: Optional[bool] = None` e `app/regras.py` checa `dados.motorista_mopp is False`.
* **Passos para reproduzir:** `POST /api/v1/viagens` com `carga_perigosa=true` omitindo o campo `motorista_mopp`.
* **Resultado esperado:** `422` com erro no campo `motorista_mopp`.
* **Resultado obtido:** `201`, viagem perigosa agendada sem MOPP.
* **Teste automatizado:** `tests/test_rotacerta.py::test_carga_perigosa_sem_motorista_mopp_rejeitada`

### DEF-12 — Filtro de `placa` na listagem não normaliza a placa
* **Regra violada:** RF04 / RN01
* **Severidade:** Média | **Prioridade:** Média
* **Causa provável:** `app/main.py` (`listar_viagens`) compara `v["placa"] == placa` sem chamar `normalizar_placa(placa)`.
* **Passos para reproduzir:** Cadastrar viagem com `ABC1234` → `GET /api/v1/viagens?placa=abc-1234`.
* **Resultado esperado:** `200` com `total_itens = 1`.
* **Resultado obtido:** `200` com `total_itens = 0`.
* **Teste automatizado:** `tests/test_rotacerta.py::test_listagem_filtra_placa_nao_normalizada`

### DEF-13 — `total_paginas` usa divisão inteira truncada (`//`) em vez de arredondar para cima
* **Regra violada:** RF04
* **Severidade:** Média | **Prioridade:** Média
* **Causa provável:** `app/main.py` (`listar_viagens`) retorna `total // tamanho`.
* **Passos para reproduzir:** Cadastrar 3 viagens → `GET /api/v1/viagens?pagina=1&tamanho=2`.
* **Resultado esperado:** `total_paginas = 2`.
* **Resultado obtido:** `total_paginas = 1`.
* **Teste automatizado:** `tests/test_rotacerta.py::test_total_de_paginas_arredonda_para_cima`

### DEF-14 — Respostas `404` não seguem o envelope padrão `{"erros": [...]}`
* **Regra violada:** Seção 2 (Convenções gerais)
* **Severidade:** Baixa | **Prioridade:** Baixa
* **Causa provável:** `app/main.py` lança `HTTPException(status_code=404, detail=...)` sem *exception handler* customizado.
* **Passos para reproduzir:** `GET /api/v1/viagens/99999` ou `PATCH /api/v1/viagens/99999/status`.
* **Resultado esperado:** `404` com corpo `{"erros": [{"campo": ..., "mensagem": ...}]}`.
* **Resultado obtido:** `404` com corpo `{"detail": "Viagem não encontrada"}`.
* **Teste automatizado:** `tests/test_rotacerta.py::test_consultar_viagem_inexistente_formato_erro` e `test_alterar_status_de_viagem_inexistente_formato_erro`

### DEF-15 — Status inexistente no `PATCH` gera erro `500` em vez de `422`
* **Regra violada:** RF05
* **Severidade:** Alta | **Prioridade:** Alta
* **Causa provável:** `app/main.py` (`alterar_status`) faz `StatusViagem[entrada.status]` sem tratamento de exceção.
* **Passos para reproduzir:** Criar viagem → `PATCH /api/v1/viagens/{id}/status` com `{"status": "STATUS_INVALIDO"}`.
* **Resultado esperado:** `422` no formato padrão `{"erros": [...]}`.
* **Resultado obtido:** `500 Internal Server Error` (`KeyError`).
* **Teste automatizado:** `tests/test_rotacerta.py::test_alterar_status_valor_inexistente_retorna_422`

### DEF-16 — CPF válido com dígito verificador `0` (resto 10) é rejeitado
* **Regra violada:** RN02
* **Severidade:** Alta | **Prioridade:** Alta (impede cadastro de motoristas reais)
* **Causa provável:** `app/validacoes.py` (`_digito`) retorna `(soma * 10) % 11` sem converter `10` em `0`.
* **Passos para reproduzir:** `POST /api/v1/viagens` com `motorista_cpf="736.625.851-20"` ou `"123.456.789-09"`.
* **Resultado esperado:** `201`.
* **Resultado obtido:** `422` rejeitando CPF válido.
* **Teste automatizado:** `tests/test_rotacerta.py::test_cpf_valido_com_digito_verificador_zero_e_aceito`

### DEF-17 — Data atual (`hoje`) calculada em UTC em vez de `America/Recife`
* **Regra violada:** RN08 / Seção 2
* **Severidade:** Média | **Prioridade:** Média (quebra agendamentos entre 21h e 23h59 no Recife)
* **Causa provável:** `app/regras.py` (`validar_viagem`) usa `relogio.agora_utc().date()` sem converter para `ZoneInfo("America/Recife")`.
* **Passos para reproduzir:** Fixar `relogio.agora_utc` em `2026-12-19 01:00 UTC` (`2026-12-18 22:00` em Recife) e enviar `POST /api/v1/viagens` com `data_partida="2026-12-18"`.
* **Resultado esperado:** `201`, pois ainda é dia `2026-12-18` em `America/Recife`.
* **Resultado obtido:** `422` tratando a data como passada.
* **Teste automatizado:** `tests/test_rotacerta.py::test_data_partida_usa_fuso_america_recife`

### Evidências

![Evidência DEF-04](evidencias/def04_adicional_carga.png)
![Evidência DEF-07](evidencias/def07_pedagio_bitrem.png)
![Evidência DEF-09-01](evidencias/def09_alterar_viagem.png)
![Evidência DEF-09-02](evidencias/def09_cancelar_viagem.png)
![Evidência DEF-11](evidencias/def11_carga_perigosa.png)
![Evidência DEF-15](evidencias/def15_status_invalido.png)