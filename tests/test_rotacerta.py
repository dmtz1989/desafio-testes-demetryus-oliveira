from datetime import date, datetime, timedelta, timezone

import pytest

from app import relogio

INSTANTE_FIXO = datetime(2026, 12, 18, 15, 0, tzinfo=timezone.utc)
HOJE = date(2026, 12, 18)

CPF_A = "52998224725"
CPF_B = "11144477735"
CPF_DV_ZERO = "736.625.851-20"

STATUS = ["AGENDADA", "EM_TRANSITO", "ENTREGUE", "CANCELADA"]


@pytest.fixture(autouse=True)
def limpar_estado(client):
    """Isolamento: cada teste começa e termina com o repositório vazio."""
    client.post("/api/v1/_teste/reset")
    yield
    client.post("/api/v1/_teste/reset")


@pytest.fixture(autouse=True)
def relogio_fixo(monkeypatch):
    """Determinismo: nenhum teste depende do dia em que é executado."""
    monkeypatch.setattr(relogio, "agora_utc", lambda: INSTANTE_FIXO)


def _fixar_relogio(monkeypatch, instante):
    monkeypatch.setattr(relogio, "agora_utc", lambda: instante)


def _dias(n):
    return (HOJE + timedelta(days=n)).isoformat()


def _cotacao(**kw):
    base = {"tipo_veiculo": "TRUCK", "distancia_km": 100, "peso_carga_kg": 5000}
    base.update(kw)
    return base


def _cotar(client, **kw):
    return client.post("/api/v1/cotacoes", json=_cotacao(**kw))


def _payload_viagem(**kw):
    base = {
        "tipo_veiculo": "TRUCK",
        "distancia_km": 100,
        "peso_carga_kg": 8000,
        "carga_perigosa": False,
        "pracas_pedagio": 2,
        "placa": "ABC1234",
        "motorista_nome": "João da Silva",
        "motorista_cpf": CPF_A,
        "motorista_mopp": False,
        "origem": "Recife",
        "destino": "Caruaru",
        "data_partida": _dias(1),
    }
    base.update(kw)
    return base


def _agendar(client, **kw):
    return client.post("/api/v1/viagens", json=_payload_viagem(**kw))


def _criar(client, **kw):
    r = _agendar(client, **kw)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _patch(client, vid, status):
    return client.patch(f"/api/v1/viagens/{vid}/status", json={"status": status})


_CAMINHO = {
    "AGENDADA": [],
    "EM_TRANSITO": ["EM_TRANSITO"],
    "ENTREGUE": ["EM_TRANSITO", "ENTREGUE"],
    "CANCELADA": ["CANCELADA"],
}


def _viagem_em(client, status):
    vid = _criar(client)
    for passo in _CAMINHO[status]:
        assert _patch(client, vid, passo).status_code == 200
    return vid


def _campos_com_erro(resp):
    return {e["campo"] for e in resp.json()["erros"]}


def _xfail(reason):
    return pytest.mark.xfail(reason=reason)

def test_cotacao_padroes_opcionais(client):
    r = _cotar(client, tipo_veiculo="VUC", distancia_km=10, peso_carga_kg=1000)
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["carga_perigosa"] is False
    assert corpo["pracas_pedagio"] == 0
    assert corpo["frete_minimo"] == "101.00"   # 2,10 x 10 + 80
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "101.00"


def test_cotacao_devolve_todos_os_campos_do_contrato(client):
    r = _cotar(client, carga_perigosa=False, pracas_pedagio=1)
    assert r.status_code == 200
    assert set(r.json()) == {
        "tipo_veiculo", "distancia_km", "carga_perigosa", "pracas_pedagio",
        "frete_minimo", "pedagio", "valor_total",
    }

@pytest.mark.parametrize("tipo,peso,esperado", [
    ("VUC", 1000, "290.00"),       # 2,10 x 100 + 80
    ("TOCO", 1000, "400.00"),      # 2,80 x 100 + 120
    ("TRUCK", 1000, "530.00"),     # 3,50 x 100 + 180
    ("CARRETA", 1000, "750.00"),   # 4,90 x 100 + 260
    ("BITREM", 1000, "960.00"),    # 6,20 x 100 + 340
])
def test_frete_por_tipo_de_veiculo(client, tipo, peso, esperado):
    r = _cotar(client, tipo_veiculo=tipo, peso_carga_kg=peso)
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == esperado


@pytest.mark.parametrize("tipo,esperado", [
    ("VUC", "14.80"),      # 7,40 x 2 x 1
    ("TOCO", "14.80"),     # 7,40 x 2 x 1
    ("TRUCK", "22.20"),    # 7,40 x 3 x 1
    ("CARRETA", "37.00"),  # 7,40 x 5 x 1
    pytest.param("BITREM", "51.80", marks=_xfail(
        "DEF-07: BITREM cobra 6 eixos no pedágio em vez de 7")),  # 7,40 x 7 x 1
])
def test_pedagio_por_tipo_de_veiculo(client, tipo, esperado):
    r = _cotar(client, tipo_veiculo=tipo, peso_carga_kg=1000, pracas_pedagio=1)
    assert r.status_code == 200
    assert r.json()["pedagio"] == esperado


def test_valor_total_e_frete_mais_pedagio(client):
    r = _cotar(client, pracas_pedagio=2)   # 530,00 + 7,40 x 3 x 2
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["frete_minimo"] == "530.00"
    assert corpo["pedagio"] == "44.40"
    assert corpo["valor_total"] == "574.40"


def test_pedagio_proporcional_ao_numero_de_pracas(client):
    r = _cotar(client, tipo_veiculo="TOCO", peso_carga_kg=1000, pracas_pedagio=50)
    assert r.status_code == 200
    assert r.json()["pedagio"] == "740.00"   # 7,40 x 2 x 50

CARGA_MAX = {"VUC": 3000, "TOCO": 6000, "TRUCK": 14000, "CARRETA": 33000, "BITREM": 45000}


@pytest.mark.parametrize("tipo", CARGA_MAX)
def test_peso_minimo_de_1_kg_e_aceito(client, tipo):
    assert _cotar(client, tipo_veiculo=tipo, peso_carga_kg=1).status_code == 200


@pytest.mark.parametrize("tipo,maximo", CARGA_MAX.items())
def test_peso_logo_abaixo_da_carga_maxima_e_aceito(client, tipo, maximo):
    assert _cotar(client, tipo_veiculo=tipo, peso_carga_kg=maximo - 1).status_code == 200


@pytest.mark.parametrize("tipo,maximo", [
    pytest.param(t, m, marks=_xfail("DEF-03: peso igual à carga máxima é rejeitado (usa >= em vez de >)"))
    for t, m in CARGA_MAX.items()
])
def test_peso_igual_a_carga_maxima_e_aceito(client, tipo, maximo):
    assert _cotar(client, tipo_veiculo=tipo, peso_carga_kg=maximo).status_code == 200


@pytest.mark.parametrize("tipo,maximo", CARGA_MAX.items())
def test_peso_acima_da_carga_maxima_e_rejeitado(client, tipo, maximo):
    r = _cotar(client, tipo_veiculo=tipo, peso_carga_kg=maximo + 1)
    assert r.status_code == 422
    assert "peso_carga_kg" in _campos_com_erro(r)


@pytest.mark.parametrize("peso", [0, -1, -1000])
def test_peso_zero_ou_negativo_e_rejeitado(client, peso):
    r = _cotar(client, peso_carga_kg=peso)
    assert r.status_code == 422
    assert "peso_carga_kg" in _campos_com_erro(r)

@pytest.mark.parametrize("dist", [1, 1.0, 1.1, 999.9, 3000, 3000.0])
def test_distancia_valida_e_aceita(client, dist):
    assert _cotar(client, distancia_km=dist).status_code == 200


@pytest.mark.parametrize("dist", [0, 0.9, -5, 3000.1, 3001, 100.55, 100.05])
def test_distancia_invalida_e_rejeitada(client, dist):
    r = _cotar(client, distancia_km=dist)
    assert r.status_code == 422
    assert "distancia_km" in _campos_com_erro(r)


def test_distancia_nao_numerica_e_rejeitada(client):
    r = _cotar(client, distancia_km="abc")
    assert r.status_code == 422
    assert "distancia_km" in _campos_com_erro(r)

@pytest.mark.parametrize("pracas", [0, 1, 49, 50])
def test_pracas_validas_sao_aceitas(client, pracas):
    assert _cotar(client, pracas_pedagio=pracas).status_code == 200


@pytest.mark.parametrize("pracas", [-1, 51, 100])
def test_pracas_fora_do_intervalo_sao_rejeitadas(client, pracas):
    r = _cotar(client, pracas_pedagio=pracas)
    assert r.status_code == 422
    assert "pracas_pedagio" in _campos_com_erro(r)

def test_tipo_de_veiculo_inexistente_e_rejeitado(client):
    r = _cotar(client, tipo_veiculo="BICICLETA")
    assert r.status_code == 422
    assert "tipo_veiculo" in _campos_com_erro(r)


@pytest.mark.parametrize("campo", ["tipo_veiculo", "distancia_km", "peso_carga_kg"])
def test_campo_obrigatorio_ausente_na_cotacao(client, campo):
    corpo = _cotacao()
    del corpo[campo]
    r = client.post("/api/v1/cotacoes", json=corpo)
    assert r.status_code == 422
    assert campo in _campos_com_erro(r)


def test_cotacao_com_tipo_de_dado_incompativel(client):
    r = _cotar(client, peso_carga_kg="muito pesado")
    assert r.status_code == 422
    assert "peso_carga_kg" in _campos_com_erro(r)


def test_cotacao_com_varios_erros_reporta_todos_os_campos(client):
    r = _cotar(client, tipo_veiculo="XYZ", distancia_km=0, pracas_pedagio=99)
    assert r.status_code == 422
    assert {"tipo_veiculo", "distancia_km", "pracas_pedagio"} <= _campos_com_erro(r)


def test_cotacao_nao_cria_viagem(client):
    assert _cotar(client).status_code == 200
    r = client.get("/api/v1/viagens")
    assert r.json()["total_itens"] == 0

def test_frete_sem_perigosa_e_sem_desconto(client):
    r = _cotar(client, tipo_veiculo="TRUCK", distancia_km=100, carga_perigosa=False)
    assert r.json()["frete_minimo"] == "530.00"    # 350 + 180


@_xfail("DEF-04: adicional de 20% de carga perigosa incide sobre carga_descarga")
def test_carga_perigosa_incide_apenas_sobre_distancia(client):
    r = _cotar(client, tipo_veiculo="TRUCK", distancia_km=100, carga_perigosa=True)
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "600.00"    # 350 x 1,2 + 180


@_xfail("DEF-04: adicional de 20% de carga perigosa incide sobre carga_descarga")
def test_carga_perigosa_vuc(client):
    r = _cotar(client, tipo_veiculo="VUC", distancia_km=100, peso_carga_kg=1000, carga_perigosa=True)
    assert r.json()["frete_minimo"] == "332.00"    # 210 x 1,2 + 80


@_xfail("DEF-04: adicional de 20% de carga perigosa incide sobre carga_descarga")
def test_carga_perigosa_com_desconto_de_longa_distancia(client):
    r = _cotar(client, tipo_veiculo="TRUCK", distancia_km=1500, carga_perigosa=True)
    assert r.json()["frete_minimo"] == "5832.00"


def test_sem_desconto_logo_abaixo_de_1000_km(client):
    r = _cotar(client, tipo_veiculo="TOCO", distancia_km=999.9, peso_carga_kg=3000)
    assert r.json()["frete_minimo"] == "2919.72"   # 2,80 x 999,9 + 120


@_xfail("DEF-05: desconto de 10% não é aplicado exatamente em 1000 km")
def test_desconto_longa_distancia_em_1000_km(client):
    r = _cotar(client, tipo_veiculo="TOCO", distancia_km=1000, peso_carga_kg=3000)
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "2628.00"   # (2800 + 120) x 0,9

def test_desconto_logo_acima_de_1000_km(client):
    r = _cotar(client, tipo_veiculo="TOCO", distancia_km=1000.1, peso_carga_kg=3000)
    assert r.json()["frete_minimo"] == "2628.25"   # (2800,28 + 120) x 0,9 = 2628,252

def test_desconto_na_distancia_maxima(client):
    r = _cotar(client, tipo_veiculo="BITREM", distancia_km=3000, peso_carga_kg=1000)
    assert r.json()["frete_minimo"] == "17046.00"  # (18600 + 340) x 0,9


def test_arredondamento_regressao_carreta_1000_5(client):
    """Passa hoje por acaso: o erro de ponto flutuante não afeta este valor."""
    r = _cotar(client, tipo_veiculo="CARRETA", distancia_km=1000.5, peso_carga_kg=10000)
    assert r.json()["frete_minimo"] == "4646.21"   # 5162,45 x 0,9 = 4646,205

@pytest.mark.parametrize("tipo,distancia,esperado", [
    ("VUC", 1007.5, "1976.18"),   # (2115,75 + 80) x 0,9 = 1976,175
    ("VUC", 1012.5, "1985.63"),   # (2126,25 + 80) x 0,9 = 1985,625
    ("VUC", 1013.5, "1987.52"),   # (2128,35 + 80) x 0,9 = 1987,515
])
@_xfail("DEF-06: arredondamento usa float/round (meio para par) em vez de Decimal ROUND_HALF_UP")
def test_arredondamento_meio_para_cima_rn06(client, tipo, distancia, esperado):
    r = _cotar(client, tipo_veiculo=tipo, distancia_km=distancia, peso_carga_kg=1000)
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == esperado

def test_agendar_viagem_devolve_201_com_a_viagem_criada(client):
    r = _agendar(client, motorista_nome="  João da Silva  ", origem=" Recife ", destino=" Caruaru ")
    assert r.status_code == 201
    v = r.json()
    assert v["id"] == 1
    assert v["status"] == "AGENDADA"
    assert v["placa"] == "ABC1234"
    assert v["motorista_cpf"] == CPF_A
    assert v["motorista_nome"] == "João da Silva"
    assert v["origem"] == "Recife"
    assert v["destino"] == "Caruaru"
    assert v["data_partida"] == _dias(1)
    assert v["criada_em"]


def test_valores_financeiros_da_viagem_seguem_as_regras_da_cotacao(client):
    v = _agendar(client).json()
    assert v["frete_minimo"] == "530.00"
    assert v["pedagio"] == "44.40"
    assert v["valor_total"] == "574.40"


def test_ids_sao_sequenciais(client):
    a = _criar(client, data_partida=_dias(1))
    b = _criar(client, data_partida=_dias(2))
    assert (a, b) == (1, 2)


def test_reset_devolve_204_e_reinicia_os_ids(client):
    _criar(client)
    assert client.post("/api/v1/_teste/reset").status_code == 204
    assert client.get("/api/v1/viagens").json()["total_itens"] == 0
    assert _criar(client) == 1

@pytest.mark.parametrize("entrada,armazenada", [
    ("ABC1234", "ABC1234"),
    ("ABC-1234", "ABC1234"),
    ("  ABC1234  ", "ABC1234"),
    ("ABC1D23", "ABC1D23"),
])
def test_placa_valida_e_normalizada(client, entrada, armazenada):
    r = _agendar(client, placa=entrada)
    assert r.status_code == 201
    assert r.json()["placa"] == armazenada


@pytest.mark.parametrize("entrada,armazenada", [
    ("abc-1234", "ABC1234"),
    ("abc1234", "ABC1234"),
    ("abc1d23", "ABC1D23"),
])
@_xfail("DEF-01: normalização de placa não converte letras para maiúsculas")
def test_placa_em_minusculas_e_normalizada(client, entrada, armazenada):
    r = _agendar(client, placa=entrada)
    assert r.status_code == 201
    assert r.json()["placa"] == armazenada


@pytest.mark.parametrize("placa", [
    "", "ABC123", "ABC12345", "AB12345", "ABCD123", "1234ABC",
    "ABC1D2E", "ABC12D3", "ABC 1234", "ABC@1234",
])
def test_placa_invalida_e_rejeitada(client, placa):
    r = _agendar(client, placa=placa)
    assert r.status_code == 422
    assert "placa" in _campos_com_erro(r)

def test_cpf_com_pontuacao_e_armazenado_so_com_digitos(client):
    r = _agendar(client, motorista_cpf="529.982.247-25")
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == "52998224725"


@pytest.mark.parametrize("cpf", [
    "52998224726",
    "52998224735",
    "5299822472",
    "529982247250",
    "",
    "abcdefghijk",
])
def test_cpf_invalido_e_rejeitado(client, cpf):
    r = _agendar(client, motorista_cpf=cpf)
    assert r.status_code == 422
    assert "motorista_cpf" in _campos_com_erro(r)


@pytest.mark.parametrize("cpf", [f"{d}{d}{d}.{d}{d}{d}.{d}{d}{d}-{d}{d}" for d in "0123456789"])
@_xfail("DEF-02: CPF com 11 dígitos iguais é aceito como válido")
def test_cpf_com_digitos_iguais_e_rejeitado(client, cpf):
    r = _agendar(client, motorista_cpf=cpf)
    assert r.status_code == 422
    assert "motorista_cpf" in _campos_com_erro(r)


@pytest.mark.parametrize("cpf", [CPF_DV_ZERO, "123.456.789-09"])
@_xfail("DEF-16: CPF válido cujo dígito verificador é 0 (resto 10) é rejeitado")
def test_cpf_valido_com_digito_verificador_zero_e_aceito(client, cpf):
    r = _agendar(client, motorista_cpf=cpf)
    assert r.status_code == 201

def test_nome_com_100_caracteres_e_aceito(client):
    assert _agendar(client, motorista_nome="A" * 100).status_code == 201

def test_nome_com_101_caracteres_e_rejeitado(client):
    r = _agendar(client, motorista_nome="A" * 101)
    assert r.status_code == 422
    assert "motorista_nome" in _campos_com_erro(r)

def test_nome_com_espacos_nas_pontas_nao_conta_para_o_limite(client):
    assert _agendar(client, motorista_nome="  " + "A" * 100 + "  ").status_code == 201

@pytest.mark.parametrize("nome", ["", "   "])
def test_nome_vazio_ou_so_espacos_e_rejeitado(client, nome):
    r = _agendar(client, motorista_nome=nome)
    assert r.status_code == 422
    assert "motorista_nome" in _campos_com_erro(r)

@pytest.mark.parametrize("campo", ["origem", "destino"])
@pytest.mark.parametrize("valor", ["", "   "])
def test_origem_ou_destino_vazios_sao_rejeitados(client, campo, valor):
    r = _agendar(client, **{campo: valor})
    assert r.status_code == 422
    assert campo in _campos_com_erro(r)

@pytest.mark.parametrize("origem,destino", [
    ("Recife", "Recife"),
    ("Recife", "RECIFE"),
    ("recife", "  Recife  "),
])
def test_origem_igual_ao_destino_e_rejeitada(client, origem, destino):
    r = _agendar(client, origem=origem, destino=destino)
    assert r.status_code == 422
    assert "destino" in _campos_com_erro(r)

@pytest.mark.parametrize("campo", [
    "placa", "motorista_nome", "motorista_cpf", "origem", "destino", "data_partida",
])
def test_campo_obrigatorio_ausente_na_viagem(client, campo):
    corpo = _payload_viagem()
    del corpo[campo]
    r = client.post("/api/v1/viagens", json=corpo)
    assert r.status_code == 422
    assert campo in _campos_com_erro(r)

def test_viagem_com_varios_erros_reporta_um_item_por_campo(client):
    r = _agendar(client, placa="XX", motorista_cpf="123", origem="A", destino="a")
    assert r.status_code == 422
    campos = [e["campo"] for e in r.json()["erros"]]
    assert {"placa", "motorista_cpf", "destino"} <= set(campos)
    assert len(campos) == len(set(campos))

def test_data_em_formato_invalido_e_rejeitada(client):
    r = _agendar(client, data_partida="18/12/2026")
    assert r.status_code == 422
    assert "data_partida" in _campos_com_erro(r)

def test_data_de_ontem_e_rejeitada(client):
    r = _agendar(client, data_partida=_dias(-1))
    assert r.status_code == 422
    assert "data_partida" in _campos_com_erro(r)

def test_data_de_hoje_e_aceita(client):
    assert _agendar(client, data_partida=_dias(0)).status_code == 201

def test_data_a_89_dias_e_aceita(client):
    assert _agendar(client, data_partida=_dias(89)).status_code == 201

@_xfail("DEF-08: RN08 rejeita data exatamente a 90 dias de hoje")
def test_data_partida_exatamente_90_dias_aceita(client):
    assert _agendar(client, data_partida=_dias(90)).status_code == 201


def test_data_a_91_dias_e_rejeitada(client):
    r = _agendar(client, data_partida=_dias(91))
    assert r.status_code == 422
    assert "data_partida" in _campos_com_erro(r)

@_xfail("DEF-17: RN08 usa a data em UTC em vez de America/Recife")
def test_data_partida_usa_fuso_america_recife(client, monkeypatch):
    # 01:00 UTC de 19/12 = 22:00 de 18/12 em Recife: "hoje" ainda é 18/12.
    _fixar_relogio(monkeypatch, datetime(2026, 12, 19, 1, 0, tzinfo=timezone.utc))
    assert _agendar(client, data_partida="2026-12-18").status_code == 201


def test_data_anterior_ao_hoje_de_recife_e_rejeitada_na_virada_de_dia_utc(client, monkeypatch):
    _fixar_relogio(monkeypatch, datetime(2026, 12, 19, 1, 0, tzinfo=timezone.utc))
    r = _agendar(client, data_partida="2026-12-17")
    assert r.status_code == 422
    assert "data_partida" in _campos_com_erro(r)

def test_carga_perigosa_com_motorista_mopp_e_aceita(client):
    r = _agendar(client, carga_perigosa=True, motorista_mopp=True)
    assert r.status_code == 201
    assert r.json()["carga_perigosa"] is True
    assert r.json()["motorista_mopp"] is True

def test_carga_perigosa_com_motorista_sem_mopp_e_rejeitada(client):
    r = _agendar(client, carga_perigosa=True, motorista_mopp=False)
    assert r.status_code == 422
    assert "motorista_mopp" in _campos_com_erro(r)

@_xfail("DEF-11: carga perigosa sem informar motorista_mopp (padrão None) é aceita")
def test_carga_perigosa_sem_motorista_mopp_rejeitada(client):
    corpo = _payload_viagem(carga_perigosa=True)
    del corpo["motorista_mopp"]
    r = client.post("/api/v1/viagens", json=corpo)
    assert r.status_code == 422
    assert "motorista_mopp" in _campos_com_erro(r)


def test_carga_comum_nao_exige_mopp(client):
    corpo = _payload_viagem(carga_perigosa=False)
    del corpo["motorista_mopp"]
    r = client.post("/api/v1/viagens", json=corpo)
    assert r.status_code == 201
    assert r.json()["motorista_mopp"] is False


def test_consultar_viagem_existente(client):
    criada = _agendar(client).json()
    r = client.get(f"/api/v1/viagens/{criada['id']}")
    assert r.status_code == 200
    assert r.json() == criada


def test_consultar_viagem_inexistente_retorna_404(client):
    assert client.get("/api/v1/viagens/99999").status_code == 404


@_xfail("DEF-14: resposta 404 não segue o formato padrão {'erros': [...]}")
def test_consultar_viagem_inexistente_formato_erro(client):
    r = client.get("/api/v1/viagens/99999")
    assert r.status_code == 404
    assert "erros" in r.json()


def test_consultar_com_id_nao_numerico_retorna_422(client):
    assert client.get("/api/v1/viagens/abc").status_code == 422


def test_listagem_vazia(client):
    corpo = client.get("/api/v1/viagens").json()
    assert corpo == {"itens": [], "pagina": 1, "tamanho": 10, "total_itens": 0, "total_paginas": 0}


def test_listagem_ordena_por_data_e_depois_por_id(client):
    a = _criar(client, data_partida=_dias(5))
    b = _criar(client, data_partida=_dias(2))
    c = _criar(client, data_partida=_dias(2), motorista_cpf=CPF_B)
    itens = client.get("/api/v1/viagens").json()["itens"]
    assert [v["id"] for v in itens] == [b, c, a]


def test_listagem_filtra_por_status(client):
    _criar(client, data_partida=_dias(1))
    em_transito = _criar(client, data_partida=_dias(2))
    _patch(client, em_transito, "EM_TRANSITO")
    corpo = client.get("/api/v1/viagens?status=EM_TRANSITO").json()
    assert corpo["total_itens"] == 1
    assert corpo["itens"][0]["id"] == em_transito


def test_listagem_com_status_inexistente_retorna_422(client):
    r = client.get("/api/v1/viagens?status=INEXISTENTE")
    assert r.status_code == 422
    assert "erros" in r.json()


def test_listagem_filtra_por_placa_exata(client):
    _criar(client, placa="ABC1234", data_partida=_dias(1))
    _criar(client, placa="XYZ9876", data_partida=_dias(2))
    corpo = client.get("/api/v1/viagens?placa=ABC1234").json()
    assert corpo["total_itens"] == 1
    assert corpo["itens"][0]["placa"] == "ABC1234"


def test_listagem_filtra_placa_sem_resultado(client):
    _criar(client)
    assert client.get("/api/v1/viagens?placa=ZZZ9999").json()["total_itens"] == 0


@pytest.mark.parametrize("consulta", ["abc-1234", "ABC-1234", "abc1234"])
@_xfail("DEF-12: filtro de placa na listagem não normaliza a placa")
def test_listagem_filtra_placa_nao_normalizada(client, consulta):
    _criar(client, placa="ABC1234")
    r = client.get(f"/api/v1/viagens?placa={consulta}")
    assert r.status_code == 200
    assert r.json()["total_itens"] == 1


@pytest.mark.parametrize("query", ["pagina=0", "pagina=-1", "tamanho=0", "tamanho=51", "tamanho=-3"])
def test_paginacao_com_parametros_invalidos_retorna_422(client, query):
    r = client.get(f"/api/v1/viagens?{query}")
    assert r.status_code == 422
    assert "erros" in r.json()


@pytest.mark.parametrize("query", ["tamanho=1", "tamanho=50", "pagina=1"])
def test_paginacao_com_parametros_limite_validos(client, query):
    assert client.get(f"/api/v1/viagens?{query}").status_code == 200


def _criar_varias(client, n):
    for i in range(n):
        _criar(client, data_partida=_dias(i + 1))


def test_pagina_dois_devolve_o_restante_dos_itens(client):
    _criar_varias(client, 3)
    corpo = client.get("/api/v1/viagens?pagina=2&tamanho=2").json()
    assert corpo["pagina"] == 2
    assert corpo["tamanho"] == 2
    assert corpo["total_itens"] == 3
    assert [v["id"] for v in corpo["itens"]] == [3]


def test_pagina_alem_do_fim_devolve_lista_vazia(client):
    _criar_varias(client, 3)
    corpo = client.get("/api/v1/viagens?pagina=9&tamanho=2").json()
    assert corpo["itens"] == []
    assert corpo["total_itens"] == 3


def test_total_de_paginas_quando_itens_e_multiplo_do_tamanho(client):
    _criar_varias(client, 4)
    assert client.get("/api/v1/viagens?tamanho=2").json()["total_paginas"] == 2


@pytest.mark.parametrize("quantidade,tamanho,paginas", [
    (3, 2, 2),
    (1, 10, 1),
    (11, 10, 2),
])
@_xfail("DEF-13: total_paginas usa divisão inteira (floor) em vez de ceil")
def test_total_de_paginas_arredonda_para_cima(client, quantidade, tamanho, paginas):
    _criar_varias(client, quantidade)
    corpo = client.get(f"/api/v1/viagens?pagina=1&tamanho={tamanho}").json()
    assert corpo["total_itens"] == quantidade
    assert corpo["total_paginas"] == paginas

def test_ciclo_de_vida_feliz_agendada_em_transito_entregue(client):
    vid = _criar(client)
    r1 = _patch(client, vid, "EM_TRANSITO")
    assert r1.status_code == 200
    assert r1.json()["status"] == "EM_TRANSITO"
    r2 = _patch(client, vid, "ENTREGUE")
    assert r2.status_code == 200
    assert r2.json()["status"] == "ENTREGUE"

def test_agendada_pode_ser_cancelada(client):
    vid = _criar(client)
    r = _patch(client, vid, "CANCELADA")
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELADA"

def test_status_alterado_persiste_na_consulta(client):
    vid = _criar(client)
    _patch(client, vid, "EM_TRANSITO")
    assert client.get(f"/api/v1/viagens/{vid}").json()["status"] == "EM_TRANSITO"

_PERMITIDAS = {("AGENDADA", "EM_TRANSITO"), ("AGENDADA", "CANCELADA"), ("EM_TRANSITO", "ENTREGUE")}
_INVALIDAS = [
    (a, n) for a in STATUS for n in STATUS
    if (a, n) not in _PERMITIDAS and (a, n) != ("EM_TRANSITO", "CANCELADA")
]

@pytest.mark.parametrize("atual,novo", _INVALIDAS)
def test_transicao_nao_permitida_retorna_409(client, atual, novo):
    vid = _viagem_em(client, atual)
    r = _patch(client, vid, novo)
    assert r.status_code == 409
    assert "status" in _campos_com_erro(r)
    # o status da viagem não pode mudar
    assert client.get(f"/api/v1/viagens/{vid}").json()["status"] == atual

@_xfail("DEF-09: sistema permite cancelar viagem EM_TRANSITO")
def test_nao_permite_cancelar_viagem_em_transito(client):
    vid = _viagem_em(client, "EM_TRANSITO")
    assert _patch(client, vid, "CANCELADA").status_code == 409

def test_alterar_status_de_viagem_inexistente_retorna_404(client):
    assert _patch(client, 99999, "EM_TRANSITO").status_code == 404

@_xfail("DEF-14: resposta 404 não segue o formato padrão {'erros': [...]}")
def test_alterar_status_de_viagem_inexistente_formato_erro(client):
    r = _patch(client, 99999, "EM_TRANSITO")
    assert r.status_code == 404
    assert "erros" in r.json()

@_xfail("DEF-15: status inexistente gera KeyError (500) em vez de 422")
def test_alterar_status_valor_inexistente_retorna_422(client):
    vid = _criar(client)
    r = _patch(client, vid, "STATUS_INVALIDO")
    assert r.status_code == 422
    assert "erros" in r.json()

def test_alterar_status_sem_corpo_retorna_422(client):
    vid = _criar(client)
    r = client.patch(f"/api/v1/viagens/{vid}/status", json={})
    assert r.status_code == 422

def test_mesmo_motorista_na_mesma_data_com_viagem_agendada_retorna_409(client):
    _criar(client, data_partida=_dias(2))
    r = _agendar(client, data_partida=_dias(2), placa="XYZ9876")
    assert r.status_code == 409
    assert "motorista_cpf" in _campos_com_erro(r)

def test_conflito_ignora_a_pontuacao_do_cpf(client):
    _criar(client, data_partida=_dias(2), motorista_cpf="52998224725")
    r = _agendar(client, data_partida=_dias(2), motorista_cpf="529.982.247-25")
    assert r.status_code == 409

def test_mesmo_motorista_em_data_diferente_e_aceito(client):
    _criar(client, data_partida=_dias(2))
    assert _agendar(client, data_partida=_dias(3)).status_code == 201

def test_motoristas_diferentes_na_mesma_data_sao_aceitos(client):
    _criar(client, data_partida=_dias(2))
    assert _agendar(client, data_partida=_dias(2), motorista_cpf=CPF_B).status_code == 201

def test_viagem_cancelada_libera_o_motorista(client):
    vid = _criar(client, data_partida=_dias(2))
    _patch(client, vid, "CANCELADA")
    assert _agendar(client, data_partida=_dias(2)).status_code == 201

def test_viagem_entregue_libera_o_motorista(client):
    vid = _criar(client, data_partida=_dias(2))
    _patch(client, vid, "EM_TRANSITO")
    _patch(client, vid, "ENTREGUE")
    assert _agendar(client, data_partida=_dias(2)).status_code == 201

@_xfail("DEF-10: motorista EM_TRANSITO é ignorado na checagem de conflito de data")
def test_motorista_em_transito_bloqueia_nova_viagem_mesma_data(client):
    vid = _criar(client, data_partida=_dias(2))
    _patch(client, vid, "EM_TRANSITO")
    assert _agendar(client, data_partida=_dias(2)).status_code == 409

def test_validacao_422_tem_precedencia_sobre_conflito_409(client):
    _criar(client, data_partida=_dias(2))
    r = _agendar(client, data_partida=_dias(2), placa="INVALIDA")
    assert r.status_code == 422
    assert "placa" in _campos_com_erro(r)