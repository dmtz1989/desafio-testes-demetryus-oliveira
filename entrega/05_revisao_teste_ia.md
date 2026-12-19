# Revisão de Testes Gerados por IA — `revisao_ia/test_gerado_por_ia.py`

Revisão técnica realizada como em um *pull request*, avaliando oráculo, isolamento, determinismo e qualidade das asserções de cada teste em `revisao_ia/test_gerado_por_ia.py` (sem alterar o arquivo original).

---

## Problemas Gerais do Arquivo
* **Cliente global e ausência de reset:** `client = TestClient(app)` é criado no escopo do módulo e não há fixture `autouse` chamando `POST /api/v1/_teste/reset`, fazendo os testes compartilharem estado em memória.
* **Dependência da data do sistema:** `VIAGEM_BASE["data_partida"]` usa `date.today() + timedelta(days=10)` no momento da importação, em vez de controlar `app.relogio.agora_utc`.

---

## Análise Teste a Teste

### 1. `test_frete_carreta_carga_perigosa`
* **Decisão:** **Alterar** (e marcar com `xfail`).
* **Problemas identificados:**
  * **Oráculo errado (bug validado como correto):** o teste espera `frete_minimo == "900.00"`, que é o valor calculado com o **DEF-04** (`(4,90 × 100 + 260,00) × 1,20 = 900,00`). Pela RN06.2, o acréscimo de 20% incide apenas sobre o componente de distância: `4,90 × 100 × 1,20 + 260,00 = 588,00 + 260,00 = "848.00"`.
* **Como deveria ficar:**
```python
@pytest.mark.xfail(reason="DEF-04: adicional de 20% incide sobre carga_descarga")
def test_frete_carreta_carga_perigosa(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA", "distancia_km": 100,
        "peso_carga_kg": 10000, "carga_perigosa": True,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "848.00"
```

---

### 2. `test_criar_viagem`
* **Decisão:** **Alterar**.
* **Problemas identificados:**
  * **Asserção fraca / permissiva demais:** `assert r.status_code in (200, 201, 422)` aceita até erro de validação (`422`) ou código incorreto (`200`) como sucesso. Pela RF02, o agendamento válido deve retornar estritamente **`201`**.
  * **Sem validação do corpo:** não verifica se `id`, `status == "AGENDADA"`, `placa` e `motorista_cpf` normalizados foram retornados.
  * **Determinismo:** usa `date.today()` em `VIAGEM_BASE`.
* **Como deveria ficar:**
```python
def test_criar_viagem(client):
    r = client.post("/api/v1/viagens", json=_payload_viagem())
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["status"] == "AGENDADA"
    assert corpo["placa"] == "QWE4R56"
    assert corpo["motorista_cpf"] == "52998224725"
    assert "id" in corpo
```

---

### 3. `test_listar_viagens_retorna_a_viagem_criada`
* **Decisão:** **Alterar**.
* **Problemas identificados:**
  * **Falta de isolamento (dependência de ordem):** o teste não cria nenhuma viagem; ele só passa porque `test_criar_viagem` rodou antes e deixou 1 item no repositório em memória. Se executado sozinho (`pytest -k listar`), falha.
  * **Asserção incompleta:** não verifica se o item retornado corresponde realmente à viagem criada.
* **Como deveria ficar:**
```python
def test_listar_viagens_retorna_a_viagem_criada(client):
    criada = client.post("/api/v1/viagens", json=_payload_viagem()).json()
    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total_itens"] == 1
    assert corpo["itens"][0]["id"] == criada["id"]
```

---

### 4. `test_cancelar_viagem_em_transito`
* **Decisão:** **Alterar** (e marcar com `xfail`).
* **Problemas identificados:**
  * **Oráculo errado (bug validado como correto):** o teste espera `200` e `status == "CANCELADA"`, legitimando o **DEF-09**. Pela RN09, apenas viagens `AGENDADA` podem ser canceladas; cancelar `EM_TRANSITO` deve retornar **`409`**.
  * **Falta de asserção nos passos intermediários:** não verifica se a viagem foi criada (`201`) nem se a transição para `EM_TRANSITO` deu `200`.
* **Como deveria ficar:**
```python
@pytest.mark.xfail(reason="DEF-09: sistema permite cancelar viagem EM_TRANSITO")
def test_cancelar_viagem_em_transito(client):
    criada = client.post("/api/v1/viagens", json=_payload_viagem())
    assert criada.status_code == 201
    vid = criada.json()["id"]
    assert client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "EM_TRANSITO"}).status_code == 200

    r = client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "CANCELADA"})
    assert r.status_code == 409
```

---

### 5. `test_placas_validas`
* **Decisão:** **Remover** (e reescrever usando `@pytest.mark.parametrize` no endpoint correto).
* **Problemas identificados:**
  * **Endpoint errado (nunca testa placa):** envia `POST /api/v1/cotacoes` **sem o campo `placa`**, que sequer existe em RF01.
  * **Engole falhas (`try ... except AssertionError: pass`):** mesmo se o `assert` falhasse, o teste passaria sempre em silêncio.
  * **Oráculo errado na lista de dados:** inclui `"AB12345"` (2 letras + 5 dígitos), que é uma placa **inválida** pela RN01, e `"abc1d23"`, que falha por causa do **DEF-01**.
* **Como deveria ficar:** testar `POST /api/v1/viagens` com `@pytest.mark.parametrize`, separando placas válidas, placas em minúsculas (`xfail` DEF-01) e placas inválidas como `"AB12345"` (esperando `422`).

---

### 6. `test_cpf_valido_e_aceito`
* **Decisão:** **Remover** (e reescrever sem mock).
* **Problemas identificados:**
  * **Mock da própria regra sob teste:** faz `patch("app.regras.cpf_valido", return_value=True)`, ou seja, desativa a validação que deveria testar e usa um CPF **inválido** (`"123.456.789-00"`).
  * **Asserção fraca:** `assert r.status_code != 422 or "motorista_cpf" not in str(r.json())` passa mesmo se a API retornar `500` ou `422` em outro campo.
* **Como deveria ficar:** enviar um CPF **realmente válido** (ex.: `"529.982.247-25"`) sem mock e validar `assert r.status_code == 201` e `assert r.json()["motorista_cpf"] == "52998224725"`.

---

### 7. `test_peso_maximo_carreta`
* **Decisão:** **Alterar**.
* **Problemas identificados:**
  * **Determinismo quebrado (data fixa hardcoded):** fixa `"data_partida": "2026-12-20"`. Assim que o relógio passar dessa data, o teste vai continuar retornando `422`, mas pelo motivo errado (data no passado — RN08 — em vez de excesso de peso — RN04).
  * **Asserção incompleta:** verifica apenas `r.status_code == 422`, sem checar se o erro retornado é realmente no campo `peso_carga_kg`.
* **Como deveria ficar:**
```python
def test_peso_acima_do_maximo_carreta(client):
    r = client.post("/api/v1/viagens", json=_payload_viagem(
        tipo_veiculo="CARRETA", peso_carga_kg=33001,
    ))
    assert r.status_code == 422
    assert any(e["campo"] == "peso_carga_kg" for e in r.json()["erros"])
```

---

### 8. `test_tipo_veiculo_invalido`
* **Decisão:** **Aceitar** (com sugestão leve de melhoria).
* **Avaliação:** É o único teste aproveitável do arquivo original. Usa o endpoint correto, entrada claramente inválida (`"CAMINHONETE"`), valida o status `422` e verifica que o erro está no campo `tipo_veiculo`.
* **Melhoria opcional:** usar `any(e["campo"] == "tipo_veiculo" for e in r.json()["erros"])` em vez de `[0]`, para não depender da ordem da lista de erros caso mais campos sejam validados no futuro.

---

## Resumo das Decisões

| Teste | Decisão | Principal Problema |
|---|---|---|
| `test_frete_carreta_carga_perigosa` | Alterar (`xfail`) | Oráculo errado (valida DEF-04 como correto) |
| `test_criar_viagem` | Alterar | Asserção fraca `in (200, 201, 422)` |
| `test_listar_viagens_retorna_a_viagem_criada` | Alterar | Sem isolamento (depende da ordem de execução) |
| `test_cancelar_viagem_em_transito` | Alterar (`xfail`) | Oráculo errado (valida DEF-09 como correto) |
| `test_placas_validas` | Remover | Endpoint errado, `except AssertionError: pass` e placa inválida |
| `test_cpf_valido_e_aceito` | Remover | Mock da função testada e CPF inválido |
| `test_peso_maximo_carreta` | Alterar | Data hardcoded (`2026-12-20`) e não valida o campo do erro |
| `test_tipo_veiculo_invalido` | Aceitar | Melhoria menor: evitar índice fixo `[0]` |