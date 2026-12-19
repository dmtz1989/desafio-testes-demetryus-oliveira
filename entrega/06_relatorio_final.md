# Relatório Final de Testes — RotaCerta API (v1.3)

**Destinatário:** Gerência de Produto / Engenharia  
**Versão avaliada:** `v1.3.0`  
**Status da Recomendação:** **NÃO APROVADA para produção (NO-GO)**

---

## 1. Resumo Executivo

A avaliação da **RotaCerta API (v1.3)** foi concluída com a execução de **206 testes automatizados** em `pytest`, cobrindo os requisitos funcionais (`RF01`–`RF06`), as regras de negócio (`RN01`–`RN11`) e o contrato de erros da especificação.

* **Resultado da suíte:** **`164 passed, 42 xfailed`** (0 falhas inesperadas, 0 erros de execução).
* **Defeitos encontrados e reproduzidos:** **17 defeitos distintos** (`DEF-01` a `DEF-17`).
* **Recomendação:** **Não liberar para produção** até que os defeitos **Críticos** e **Altos** sejam corrigidos e validados pela suíte de regressão.

---

## 2. Distribuição de Defeitos por Severidade

| Severidade | Qtd. | IDs | Principais Impactos |
|---|---|---|---|
| **Crítica** | 4 | `DEF-04`, `DEF-09`, `DEF-10`, `DEF-11` | Risco de segurança operacional (carga perigosa sem MOPP), cancelamento de viagem em trânsito, dupla alocação de motorista e cobrança indevida de 20% sobre carga/descarga. |
| **Alta** | 7 | `DEF-02`, `DEF-03`, `DEF-05`, `DEF-07`, `DEF-08`, `DEF-15`, `DEF-16` | Erro `500` em status inválido, rejeição de CPFs válidos (DV `0`), aceitação de CPFs inválidos (`111...`), prejuízo no pedágio do `BITREM` (6 em vez de 7 eixos), perda de desconto em 1.000 km e rejeição nos limites exatos (peso máximo e 90 dias). |
| **Média** | 5 | `DEF-01`, `DEF-06`, `DEF-12`, `DEF-13`, `DEF-17` | Normalização de placa sem `.upper()`, arredondamento com `float`/`round()`, filtro de placa sem normalização, `total_paginas` truncado e uso de UTC em vez de `America/Recife`. |
| **Baixa** | 1 | `DEF-14` | Respostas `404` fora do envelope padrão `{"erros": [...]}`. |

---

## 3. Principais Riscos para o Negócio

1. **Financeiro:** cobrança incorreta em cotações de carga perigosa (`DEF-04`), distância exata de 1.000 km (`DEF-05`), arredondamento monetário (`DEF-06`) e pedágio subfaturado para `BITREM` (`DEF-07`).
2. **Operacional e Conformidade:** permissão de agendar carga perigosa omitindo `motorista_mopp` (`DEF-11`), cancelamento de viagens já `EM_TRANSITO` (`DEF-09`) e conflito de disponibilidade de motorista (`DEF-10`).
3. **Experiência do Usuário / Estabilidade:** erro `500 Internal Server Error` ao informar status inválido (`DEF-15`), bloqueio de motoristas com CPF real de dígito verificador `0` (`DEF-16`) e falha de agendamento noturno entre 21h e 23h59 no Recife (`DEF-17`).

---

## 4. O que Ficou Fora do Escopo (Próximos Passos)

Conforme priorização definida no plano de testes (`entrega/02_plano_de_testes.md`), não foram executados nesta janela:
* Testes de **carga, estresse e desempenho**;
* Testes de **segurança aprofundados** (pentest/DAST);
* Testes com **banco de dados real** (a aplicação atual armazena dados em memória);
* Testes de **interface gráfica** (trata-se de uma API REST).

---

## 5. Plano de Ação Recomendado

1. **Correção imediata (bloqueantes):** resolver `DEF-04`, `DEF-09`, `DEF-10`, `DEF-11`, `DEF-07`, `DEF-15` e `DEF-16`.
2. **Correção de bordas e contratos:** resolver `DEF-02`, `DEF-03`, `DEF-05`, `DEF-08`, `DEF-01`, `DEF-06`, `DEF-12`, `DEF-13`, `DEF-17` e `DEF-14`.
3. **Reexecução automatizada:** após as correções, rodar `pytest -v` (e a pipeline `.github/workflows/testes.yml`). Como `xfail_strict = true`, cada defeito corrigido acusará `XPASS` e deverá ter o marcador `@pytest.mark.xfail` removido, transformando-se em teste de regressão permanente.