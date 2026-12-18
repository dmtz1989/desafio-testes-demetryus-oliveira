# Análise da Especificação — RotaCerta API (v1.3)

Documento utilizado para o registro de ambiguidades, lacunas e inconsistências encontradas durante a leutiura do documento `docs/ESPECIFICACAO.md` realizada antes da execução dos testes. O arquivo contém as perguntas que serão realizadas ao time de desenvolvimento, como parte dos requerimentos para continuidade do desafio e dos testes impactados.

---

## 1. RN01 — Placa com hífen no formato Mercosul ou múltiplos hífens
* **Tipo:** Ambiguidade / Lacuna
* **Referência:** Seção 4 (RN01)
* **Descrição:** No documento, é especificado que *"o formato antigo pode ser informado com hífen (`ABC-1234`)"*, porém, o mesmo documento determina que o hifém é removido antes da validação do formato, sem nenhum esclarecimento se hifens devem ser aceitos nos formatos informados. 
* **Pergunta ao time:** A utilização do hífen deve ser aceita na posição padrão do formato antigo (`AAA-9999`), ou em qualquer posição em que o hífem esteja, ele deve ser removido antes de validar?
* **Premissa adotada:** Seguir a regra de sanitização descrita na documentação à risca: remover espaços nas pontas, converter letras para maiúsculas e remover hífens antes de validar o padrão `AAA9999` ou `AAA9A99`.
* **Testes dependentes:** Testes de normalização e validação de placa (RN01) em `RF02` e de filtro por `placa` em `RF04`.

---

## 2. RN02 — Caracteres extras no CPF
* **Tipo:** Lacuna
* **Referência:** Seção 4 (RN02)
* **Descrição:** Pela regra, estabelece-se que o CPF é *"aceito com ou sem pontuação"*, mas não define se outros caracteres fora do escopo do CPF (`123.456.789-00`), como letras, espaços e outros símbolos, devem ser removidos ou rejeitados pela aplicação.
* **Pergunta ao time:** É permitido digitar apenas números (`99999999999`) e o CPF padrão (`999.999.999-99`) são permitidos, ou qualquer caractere não numérico deve ser ignorado?
* **Premissa adotada:** Aceitar apenas dígitos e a pontuação padrão (`.` e `-`), rejeitando letras ou símbolos estranhos com status `422`.
* **Testes dependentes:** Testes de partição de equivalência de CPF inválido/formatado (RN02) em `RF02`.

---

## 3. RN03 / RF02 — Espaços nas pontas e acentuação em `origem` e `destino`
* **Tipo:** Ambiguidade
* **Referência:** Seção 3 (RF02) e Seção 4 (RN03)
* **Descrição:** Para `motorista_nome`, a especificação explicita *"desconsiderando espaços nas pontas"*. Porém, em  `origem` e `destino`, exige apenas *"não vazia e diferente da origem, sem distinguir maiúsculas de minúsculas"*, sem demonstrar claresa se os espaços nas pontas são removidos ou se acentos são ignorados na comparação (ex.: `"São Paulo"` vs `"Sao Paulo"`).
* **Pergunta ao time:** `origem` e `destino` devem ter espaços nas pontas removidos antes da validação de vazio e igualdade? A comparação deve ignorar acentuação?
* **Premissa adotada:** Ao aplicar a remoção de espaços nas pontas (`.strip()`) antes de validar se estão vazios e se são iguais (*case-insensitive*), mantendo a diferenciação de acentos.
* **Testes dependentes:** Testes de validação de `origem` e `destino` (RN03) em `RF02`.

---

## 4. RN04 — Sensibilidade a maiúsculas/minúsculas em `tipo_veiculo`
* **Tipo:** Lacuna
* **Referência:** Seção 4 (RN04)
* **Descrição:** Na tabela, os valores são listados utilizando maiúsculas (`VUC`, `TOCO`, `TRUCK`, `CARRETA`, `BITREM`), mas não informa se entradas em minúsculas (ex.: `"vuc"`) devem ser aceitas e posteriormente normalizadas ou rejeitadas com status `422`.
* **Pergunta ao time:** O campo `tipo_veiculo` é *case-sensitive* (exigindo maiúsculas) ou deve aceitar minúsculas?
* **Premissa adotada:** Considerar *case-sensitive*, exigindo os valores exatos em maiúsculas conforme a tabela de RN04.
* **Testes dependentes:** Testes de validação de `tipo_veiculo` em `RF01` e `RF02`.

---

## 5. RN05 — Casas decimais em `distancia_km`
* **Tipo:** Ambiguidade
* **Referência:** Seção 4 (RN05)
* **Descrição:** Pela regra, é exigido que *"no máximo uma casa decimal"*, mas não detalha como tratar números com zeros à direita após a primeira casa decimal (ex.: `100.00` ou `100.50`).
* **Pergunta ao time:** Valores como `100.50` devem ser rejeitados com status `422` por terem dois dígitos após o ponto, ou aceitos por representarem numericamente uma casa decimal?
* **Premissa adotada:** Validar pela precisão numérica exata: qualquer valor com fração diferente de zero após a primeira casa decimal (ex.: `100.55`) deve gerar o status `422`.
* **Testes dependentes:** Testes de valor-limite e precisão de `distancia_km` (RN05) em `RF01` e `RF02`.

---

## 6. RF01 vs RF02 — Ausência de `peso_carga_kg` na resposta da cotação
* **Tipo:** Inconsistência / Lacuna
* **Referência:** Seção 3 (RF01 e RF02)
* **Descrição:** Em `RF01` (`POST /api/v1/cotacoes`), `peso_carga_kg` é obrigatório na requisição, mas não consta na lista de campos da resposta `200`. Em `RF02` (`POST /api/v1/viagens`), a resposta retorna *"todos os campos recebidos"*.
* **Pergunta ao time:** A omissão de `peso_carga_kg` na resposta de `POST /api/v1/cotacoes` é intencional?
* **Premissa adotada:** Realizar a validação em escrito dos campos listados na especificação de cada endpoint (não exigir `peso_carga_kg` na resposta de `RF01`).
* **Testes dependentes:** Testes de contrato/esquema de resposta de `RF01`.

---

## 7. RN06 / RN07 — Composição de `valor_total` com valores arredondados
* **Tipo:** Ambiguidade
* **Referência:** Seção 4 (RN06 e RN07)
* **Descrição:** `RN06` é definido que o frete mínimo é arredondado *"meio para cima"* (`ROUND_HALF_UP`) sem arredondar cálculos intermediários. `RN07` define que o pedágio segue a mesma regra e que `valor_total = frete_minimo + pedagio`.
* **Pergunta ao time:** Confirmar se `valor_total` soma os valores já arredondados de `frete_minimo` e `pedagio` (garantindo consistência visual ao cliente).
* **Premissa adotada:** `valor_total` é exatamente a soma de `frete_minimo` arredondado + `pedagio` arredondado, ambos com duas casas decimais.
* **Testes dependentes:** Testes de cálculo financeiro e arredondamento (RN06 e RN07) em `RF01` e `RF02`.

---

## 8. RF04 — Comportamento quando `pagina` excede `total_paginas`
* **Tipo:** Lacuna
* **Referência:** Seção 3 (RF04)
* **Descrição:** O requisito define `pagina >= 1`, mas não nos é informado se o comportamento esperado quando o cliente solicita uma página válida além da última página existente (ex.: `pagina=5` quando `total_paginas=2`).
* **Pergunta ao time:** A API deve retornar status `200` com `"itens": []` e os metadados de paginação, ou status `404`?
* **Premissa adotada:** Retornar status `200` com `"itens": []`, mantendo `pagina`, `tamanho`, `total_itens` e `total_paginas` corretos.
* **Testes dependentes:** Testes de paginação de borda em `RF04`.

---

## 9. RF02 / Seção 2 — Formato e fuso horário de `criada_em`
* **Tipo:** Lacuna
* **Referência:** Seção 2 e Seção 3 (RF02)
* **Descrição:** `RF02` nos informa que a viagem criada inclui `criada_em`, mas não especifica se o campo deve ser apenas data (`AAAA-MM-DD`) ou data/hora completa em ISO 8601, nem se deve estar em `America/Recife` (`-03:00`) ou UTC (`Z`/`+00:00`).
* **Pergunta ao time:** Qual deve ser o formato e o fuso horário oficiais de `criada_em`?
* **Premissa adotada:** Aceitar string em formato ISO 8601 válido gerada a partir de `app.relogio.agora_utc()`, validando presença e formato não vazio.
* **Testes dependentes:** Testes de criação e contrato de viagem em `RF02`.

---

## 10. Seção 2 / Seção 5 — Envelope padrão de erro em respostas com status `404`, `409` e `422`
* **Tipo:** Inconsistência potencial com o framework
* **Referência:** Seção 2 e Seção 5
* **Descrição:** A especificação exige que **toda** resposta `404`, `409` ou `422` tenha o corpo `{"erros": [{"campo": "<nome>", "mensagem": "<texto>"}]}`. O FastAPI, por padrão, retorna `{"detail": ...}` em `HTTPException` (`404`/`409`) e em erros de validação Pydantic (`422`).
* **Pergunta ao time:** Todos os endpoints garantem o envelope `{"erros": [...]}` inclusive para recursos inexistentes (`404`), campos ausentes e tipos incompatíveis?
* **Premissa adotada:** Exigir o formato `{"erros": [{"campo": ..., "mensagem": ...}]}` em todas as respostas de status `404`, `409` e `422`, conforme a Seção 2.
* **Testes dependentes:** Todos os testes negativos de validação, recurso não encontrado e conflito em `RF01`–`RF05`.