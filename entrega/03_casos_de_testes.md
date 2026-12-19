# Casos de Teste — RotaCerta API (v1.3)

Todos os resultados esperados abaixo foram calculados a partir da especificação (`docs/ESPECIFICACAO.md`), independentemente da implementação atual. Os nomes de testes automatizados correspondem exatamente aos definidos em `tests/test_exemplo.py` e `tests/test_rotacerta.py` (`164 passed, 42 xfailed`).

---

## 1. Partição de Equivalência (RF01–RF06, RN01–RN04)

| ID | Regra | Pré-condições | Entrada (resumo) | Resultado Esperado (Especificação) | Automatizado |
|---|---|---|---|---|---|
| CT-01 | RF06 | Nenhuma | `GET /health` | `200`, `{"status": "ok", "versao": "..."}` | Sim (`test_health`) |
| CT-02 | RF01 / RN04 | Nenhuma | `tipo_veiculo="BICICLETA"` (ou `"MOTO"`), `distancia_km=100`, `peso_carga_kg=5000` | `422`, `erros` com campo `tipo_veiculo` | Sim (`test_tipo_de_veiculo_inexistente_e_rejeitado`, `test_tipo_de_veiculo_inexistente`) |
| CT-03 | RF01 / RN04 | Nenhuma | `tipo_veiculo="VUC"`, `distancia_km=10`, `peso_carga_kg=1000` (sem opcionais) | `200`, `carga_perigosa=false`, `pracas_pedagio=0`, `frete_minimo="101.00"`, `pedagio="0.00"`, `valor_total="101.00"` | Sim (`test_cotacao_padroes_opcionais`) |
| CT-04 | RF02 / RN01 | Base limpa | `POST /api/v1/viagens` com `placa="abc-1234"`, `"abc1234"`, `"abc1d23"` | `201`, placa normalizada em maiúsculas e sem hífen (`"ABC1234"`, `"ABC1D23"`) | Sim (`test_placa_em_minusculas_e_normalizada` — `xfail` DEF-01) |
| CT-05 | RF02 / RN01 | Base limpa | `POST /api/v1/viagens` com `placa="ABC1D23"` (Mercosul válida) | `201`, `placa="ABC1D23"` | Sim (`test_placa_valida_e_normalizada[ABC1D23-ABC1D23]`) |
| CT-06 | RF02 / RN02 | Base limpa | `POST /api/v1/viagens` com CPFs de 11 dígitos iguais (`000.000.000-00` a `999.999.999-99`) | `422`, `erros` com campo `motorista_cpf` | Sim (`test_cpf_com_digitos_iguais_e_rejeitado` — `xfail` DEF-02) |
| CT-07 | RF02 / RN02 | Base limpa | `POST /api/v1/viagens` com CPF válido cujo dígito verificador é `0` (resto 10): `736.625.851-20`, `123.456.789-09` | `201`, armazenado apenas com dígitos | Sim (`test_cpf_valido_com_digito_verificador_zero_e_aceito` — `xfail` DEF-16) |
| CT-08 | RF02 / RN03 | Base limpa | `POST /api/v1/viagens` com `origem="Recife"`, `destino="RECIFE"` ou `"  Recife  "` | `422`, `erros` com campo `destino` | Sim (`test_origem_igual_ao_destino_e_rejeitada`) |
| CT-09 | RF03 / Sec. 2 | Base limpa | `GET /api/v1/viagens/99999` | `404`, corpo com `{"erros": [{"campo": ..., "mensagem": ...}]}` | Sim (`test_consultar_viagem_inexistente_formato_erro` — `xfail` DEF-14) |
| CT-10 | RF04 / RN01 | Viagem com placa `ABC1234` | `GET /api/v1/viagens?placa=abc-1234` (ou `ABC-1234`, `abc1234`) | `200`, `total_itens=1` (filtro normaliza placa) | Sim (`test_listagem_filtra_placa_nao_normalizada` — `xfail` DEF-12) |
| CT-11 | RF05 | Viagem existente | `PATCH /api/v1/viagens/{id}/status` com `{"status": "STATUS_INVALIDO"}` | `422`, corpo com `{"erros": [...]}` | Sim (`test_alterar_status_valor_inexistente_retorna_422` — `xfail` DEF-15) |

---

## 2. Análise de Valor-Limite (RF01, RF02, RF04, RN04–RN08)

| ID | Regra | Pré-condições | Entrada (resumo) | Resultado Esperado (Especificação) | Automatizado |
|---|---|---|---|---|---|
| CT-12 | RN04 | Nenhuma | `POST /api/v1/cotacoes`: peso igual à carga máxima (`VUC: 3000`, `TOCO: 6000`, `TRUCK: 14000`, `CARRETA: 33000`, `BITREM: 45000`) | `200` (peso `<= carga_max_kg` é válido) | Sim (`test_peso_igual_a_carga_maxima_e_aceito` — `xfail` DEF-03) |
| CT-13 | RN06 | Nenhuma | `POST /api/v1/cotacoes`: `TOCO`, `distancia_km=1000`, `peso_carga_kg=3000`, `pracas_pedagio=0` | `200`, `(2,80×1000 + 120) × 0,90 = "2628.00"` | Sim (`test_desconto_longa_distancia_em_1000_km` — `xfail` DEF-05) |
| CT-14 | RN06.5 | Nenhuma | `POST /api/v1/cotacoes`: `VUC`, `distancia_km=1007.5` (`1012.5`, `1013.5`) | `200`, `1976.175 → "1976.18"` (`1985.625 → "1985.63"`, `1987.515 → "1987.52"`), `ROUND_HALF_UP` | Sim (`test_arredondamento_meio_para_cima_rn06` — `xfail` DEF-06) |
| CT-15 | RN07 | Nenhuma | `POST /api/v1/cotacoes`: `BITREM`, `distancia_km=100`, `peso_carga_kg=1000`, `pracas_pedagio=1` | `200`, pedágio `7,40 × 7 eixos × 1 = "51.80"` | Sim (`test_pedagio_por_tipo_de_veiculo[BITREM-51.80]` — `xfail` DEF-07) |
| CT-16 | RN08 | Relógio fixo em `2026-12-18 15:00 UTC` | `POST /api/v1/viagens` com `data_partida` = hoje + 90 dias (`2027-03-18`) | `201` (90 dias inclusive é permitido) | Sim (`test_data_partida_exatamente_90_dias_aceita` — `xfail` DEF-08) |
| CT-17 | RN08 / Sec. 2 | Relógio fixo em `2026-12-19 01:00 UTC` (`2026-12-18 22:00 Recife`) | `POST /api/v1/viagens` com `data_partida="2026-12-18"` | `201` (hoje no fuso `America/Recife`) | Sim (`test_data_partida_usa_fuso_america_recife` — `xfail` DEF-17) |
| CT-18 | RF04 | 3, 1 ou 11 viagens cadastradas | `GET /api/v1/viagens?pagina=1&tamanho=2` (ou `tamanho=10`) | `200`, `total_paginas` arredondado para cima (`2`, `1`, `2`) | Sim (`test_total_de_paginas_arredonda_para_cima` — `xfail` DEF-13) |

---

## 3. Tabela de Decisão (RN06, RN11)

| ID | Regra | `carga_perigosa` | `motorista_mopp` | Resultado Esperado (Especificação) | Automatizado |
|---|---|---|---|---|---|
| CT-19 | RN06 | `false` | — | `TRUCK`, `100 km`, `2 praças`: `frete_minimo="530.00"`, `pedagio="44.40"`, `valor_total="574.40"` | Sim (`test_cotacao_truck_sem_adicionais`, `test_frete_sem_perigosa_e_sem_desconto`) |
| CT-20 | RN06 | `true` | `true` | `TRUCK`, `100 km`, `0 praças`: `(3,50×100)×1,20 + 180 = "600.00"` | Sim (`test_carga_perigosa_incide_apenas_sobre_distancia` — `xfail` DEF-04) |
| CT-21 | RN11 | `true` | omitido (padrão `false`) | `422`, `erros` com campo `motorista_mopp` | Sim (`test_carga_perigosa_sem_motorista_mopp_rejeitada` — `xfail` DEF-11) |
| CT-22 | RN11 | `true` | `false` | `422`, `erros` com campo `motorista_mopp` | Sim (`test_carga_perigosa_com_motorista_sem_mopp_e_rejeitada`) |

---

## 4. Transição de Estados e Disponibilidade (RF05, RN09, RN10)

| ID | Regra | Estado Atual | Ação / Novo Estado | Resultado Esperado (Especificação) | Automatizado |
|---|---|---|---|---|---|
| CT-23 | RN09 | `AGENDADA` | `EM_TRANSITO` → `ENTREGUE` | `200` em ambas as transições | Sim (`test_ciclo_de_vida_feliz_agendada_em_transito_entregue`) |
| CT-24 | RN09 | `EM_TRANSITO` | `CANCELADA` | `409` (apenas `AGENDADA` pode ser cancelada) | Sim (`test_nao_permite_cancelar_viagem_em_transito` — `xfail` DEF-09) |
| CT-25 | RN09 | Demais estados/pares inválidos | Transições proibidas | `409` sem alterar o status | Sim (`test_transicao_nao_permitida_retorna_409`) |
| CT-26 | RN10 | Motorista com viagem `EM_TRANSITO` na data `D` | Novo `POST /api/v1/viagens` mesmo CPF e data `D` | `409`, `erros` com campo `motorista_cpf` | Sim (`test_motorista_em_transito_bloqueia_nova_viagem_mesma_data` — `xfail` DEF-10) |

---

## 5. Matriz de Rastreabilidade

| Requisito / Regra | Casos de Teste |
|---|---|
| **RF01** — Cotar frete | CT-02, CT-03, CT-12, CT-13, CT-14, CT-15, CT-19, CT-20 |
| **RF02** — Agendar viagem | CT-04, CT-05, CT-06, CT-07, CT-08, CT-16, CT-17, CT-21, CT-22, CT-26 |
| **RF03** — Consultar viagem | CT-09 |
| **RF04** — Listar viagens | CT-10, CT-18 |
| **RF05** — Alterar status | CT-11, CT-23, CT-24, CT-25 |
| **RF06** — Rotas de apoio | CT-01 (`POST /api/v1/_teste/reset` coberto por `test_reset_devolve_204_e_reinicia_os_ids`) |
| **RN01** — Placa | CT-04, CT-05, CT-10 |
| **RN02** — CPF do motorista | CT-06, CT-07 |
| **RN03** — Nome, origem e destino | CT-08 |
| **RN04** — Tipos de veículo e capacidade | CT-02, CT-03, CT-12 |
| **RN05** — Distância | CT-03, CT-13, CT-14 |
| **RN06** — Frete mínimo | CT-03, CT-13, CT-14, CT-19, CT-20 |
| **RN07** — Pedágio e total | CT-03, CT-15, CT-19 |
| **RN08** — Data de partida | CT-16, CT-17 |
| **RN09** — Ciclo de vida da viagem | CT-23, CT-24, CT-25 |
| **RN10** — Disponibilidade do motorista | CT-26 |
| **RN11** — Carga perigosa | CT-21, CT-22 |