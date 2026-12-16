
from datetime import date, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from main import app
from services.recorrencias import calcular_proxima_data


client = TestClient(app)


# ==========================================
# FUNCOES AUXILIARES
# ==========================================

def obter_headers_auth():
    email = f"recorrencia-{uuid4().hex}@teste.com"

    cadastro = client.post(
        "/usuarios",
        json={
            "nome": "Usuario Recorrencia",
            "email": email,
            "senha": "teste123",
        },
    )

    assert cadastro.status_code in (200, 201)

    login = client.post(
        "/login",
        json={
            "email": email,
            "senha": "teste123",
        },
    )

    assert login.status_code == 200

    return {
        "Authorization": (
            f"Bearer {login.json()['access_token']}"
        )
    }


@pytest.fixture
def headers():
    return obter_headers_auth()


def dados_recorrencia(**alteracoes):
    ontem = date.today() - timedelta(days=1)

    dados = {
        "descricao": "Internet Teste",
        "valor": 129.90,
        "categoria": "Casa",
        "tipo": "despesa",
        "frequencia": "mensal",
        "data_inicio": ontem.isoformat(),
        "data_fim": None,
    }

    dados.update(alteracoes)

    return dados


def criar_recorrencia(headers, **alteracoes):
    response = client.post(
        "/recorrencias",
        json=dados_recorrencia(**alteracoes),
        headers=headers,
    )

    assert response.status_code == 201

    return response.json()


def processar(headers):
    response = client.post(
        "/recorrencias/processar",
        headers=headers,
    )

    assert response.status_code == 200

    return response.json()


# ==========================================
# CADASTRO E CONSULTA
# ==========================================

def test_criar_recorrencia(headers):
    dados = criar_recorrencia(headers)

    assert dados["descricao"] == "Internet Teste"
    assert dados["valor"] == 129.90
    assert dados["tipo"] == "despesa"
    assert dados["frequencia"] == "mensal"
    assert dados["ativa"] is True
    assert "id" in dados
    assert "usuario_id" in dados

    assert (
        dados["proxima_execucao"]
        == dados["data_inicio"]
    )


def test_listar_recorrencias(headers):
    criada = criar_recorrencia(headers)

    response = client.get(
        "/recorrencias",
        headers=headers,
    )

    assert response.status_code == 200

    ids = [
        item["id"]
        for item in response.json()
    ]

    assert criada["id"] in ids


def test_consultar_recorrencia(headers):
    criada = criar_recorrencia(headers)

    response = client.get(
        f"/recorrencias/{criada['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == criada["id"]


# ==========================================
# AUTENTICACAO E ISOLAMENTO
# ==========================================

def test_recorrencia_sem_autenticacao():
    response = client.get("/recorrencias")

    assert response.status_code in (401, 403)


def test_criar_recorrencia_sem_token():
    response = client.post(
        "/recorrencias",
        json=dados_recorrencia(),
    )

    assert response.status_code in (401, 403)


def test_isolamento_listagem(headers):
    criada = criar_recorrencia(headers)

    outro_usuario = obter_headers_auth()

    response = client.get(
        "/recorrencias",
        headers=outro_usuario,
    )

    assert response.status_code == 200

    ids = [
        item["id"]
        for item in response.json()
    ]

    assert criada["id"] not in ids


def test_isolamento_consulta(headers):
    criada = criar_recorrencia(headers)

    response = client.get(
        f"/recorrencias/{criada['id']}",
        headers=obter_headers_auth(),
    )

    assert response.status_code == 404


def test_isolamento_edicao(headers):
    criada = criar_recorrencia(headers)

    payload = {
        **dados_recorrencia(
            data_inicio=criada["data_inicio"]
        ),
        "valor": 999,
        "ativa": True,
    }

    response = client.put(
        f"/recorrencias/{criada['id']}",
        json=payload,
        headers=obter_headers_auth(),
    )

    assert response.status_code == 404


def test_isolamento_status(headers):
    criada = criar_recorrencia(headers)

    response = client.patch(
        f"/recorrencias/{criada['id']}/status",
        json={"ativa": False},
        headers=obter_headers_auth(),
    )

    assert response.status_code == 404


def test_isolamento_processamento(headers):
    criar_recorrencia(headers)

    outro_usuario = obter_headers_auth()

    resultado = processar(outro_usuario)

    assert resultado["total_gerado"] == 0

    resultado = processar(headers)

    assert resultado["total_gerado"] == 1


# ==========================================
# VALIDACAO DOS DADOS
# ==========================================

@pytest.mark.parametrize(
    "alteracoes",
    [
        {"valor": -100},
        {"valor": 0},
        {"frequencia": "diaria"},
        {"tipo": "invalido"},
        {"descricao": ""},
        {"categoria": ""},
    ],
)
def test_recorrencia_invalida(headers, alteracoes):
    response = client.post(
        "/recorrencias",
        json=dados_recorrencia(**alteracoes),
        headers=headers,
    )

    assert response.status_code == 422


def test_data_final_invalida(headers):
    response = client.post(
        "/recorrencias",
        json=dados_recorrencia(
            data_inicio="2027-02-01",
            data_fim="2027-01-01",
        ),
        headers=headers,
    )

    assert response.status_code == 422


# ==========================================
# PROCESSAMENTO AUTOMATICO
# ==========================================

def test_processar_despesa_recorrente(headers):
    criada = criar_recorrencia(headers)

    resultado = processar(headers)

    assert resultado["despesas_geradas"] == 1
    assert resultado["receitas_geradas"] == 0
    assert resultado["total_gerado"] == 1

    response = client.get(
        "/despesas",
        headers=headers,
    )

    assert response.status_code == 200

    despesas = response.json()

    assert len(despesas) == 1
    assert despesas[0]["valor"] == 129.90
    assert (
        despesas[0]["recorrencia_id"]
        == criada["id"]
    )


def test_processar_receita_recorrente(headers):
    criada = criar_recorrencia(
        headers,
        descricao="Salario Teste",
        valor=5000,
        categoria="Salário",
        tipo="receita",
    )

    resultado = processar(headers)

    assert resultado["receitas_geradas"] == 1
    assert resultado["despesas_geradas"] == 0

    response = client.get(
        "/receitas",
        headers=headers,
    )

    assert response.status_code == 200

    receitas = response.json()

    assert len(receitas) == 1
    assert receitas[0]["valor"] == 5000
    assert (
        receitas[0]["recorrencia_id"]
        == criada["id"]
    )


def test_processamento_idempotente(headers):
    criar_recorrencia(headers)

    primeiro = processar(headers)
    segundo = processar(headers)

    assert primeiro["total_gerado"] == 1
    assert segundo["total_gerado"] == 0

    response = client.get(
        "/despesas",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_recorrencia_futura(headers):
    futuro = date.today() + timedelta(days=10)

    criar_recorrencia(
        headers,
        data_inicio=futuro.isoformat(),
    )

    resultado = processar(headers)

    assert resultado["total_gerado"] == 0


def test_recorrencia_encerrada(headers):
    ontem = date.today() - timedelta(days=1)

    criada = criar_recorrencia(
        headers,
        data_inicio=ontem.isoformat(),
        data_fim=ontem.isoformat(),
    )

    resultado = processar(headers)

    assert resultado["total_gerado"] == 1
    assert resultado["recorrencias_encerradas"] == 1

    response = client.get(
        f"/recorrencias/{criada['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["ativa"] is False

    segundo = processar(headers)

    assert segundo["total_gerado"] == 0


# ==========================================
# PAUSA E REATIVACAO
# ==========================================

def test_pausar_recorrencia(headers):
    criada = criar_recorrencia(headers)

    response = client.patch(
        f"/recorrencias/{criada['id']}/status",
        json={"ativa": False},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["ativa"] is False

    resultado = processar(headers)

    assert resultado["total_gerado"] == 0


def test_reativar_recorrencia(headers):
    criada = criar_recorrencia(headers)

    pausa = client.patch(
        f"/recorrencias/{criada['id']}/status",
        json={"ativa": False},
        headers=headers,
    )

    assert pausa.status_code == 200

    response = client.patch(
        f"/recorrencias/{criada['id']}/status",
        json={"ativa": True},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["ativa"] is True

    resultado = processar(headers)

    assert resultado["total_gerado"] == 1


def test_reativar_recorrencia_encerrada(headers):
    ontem = date.today() - timedelta(days=1)

    criada = criar_recorrencia(
        headers,
        data_inicio=ontem.isoformat(),
        data_fim=ontem.isoformat(),
    )

    processar(headers)

    response = client.patch(
        f"/recorrencias/{criada['id']}/status",
        json={"ativa": True},
        headers=headers,
    )

    assert response.status_code == 400


def test_filtrar_recorrencias_ativas(headers):
    criada = criar_recorrencia(headers)

    response = client.get(
        "/recorrencias?ativa=true",
        headers=headers,
    )

    assert response.status_code == 200

    ids = [
        item["id"]
        for item in response.json()
    ]

    assert criada["id"] in ids


# ==========================================
# EDICAO E HISTORICO FINANCEIRO
# ==========================================

def test_editar_recorrencia(headers):
    criada = criar_recorrencia(headers)

    payload = {
        "descricao": "Internet Atualizada",
        "valor": 149.90,
        "categoria": "Casa",
        "tipo": criada["tipo"],
        "frequencia": criada["frequencia"],
        "data_inicio": criada["data_inicio"],
        "data_fim": criada["data_fim"],
        "ativa": criada["ativa"],
    }

    response = client.put(
        f"/recorrencias/{criada['id']}",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["valor"] == 149.90
    assert (
        response.json()["descricao"]
        == "Internet Atualizada"
    )


def test_edicao_preserva_historico(headers):
    criada = criar_recorrencia(headers)

    resultado = processar(headers)

    assert resultado["total_gerado"] == 1

    payload = {
        "descricao": criada["descricao"],
        "valor": 149.90,
        "categoria": criada["categoria"],
        "tipo": criada["tipo"],
        "frequencia": criada["frequencia"],
        "data_inicio": criada["data_inicio"],
        "data_fim": criada["data_fim"],
        "ativa": criada["ativa"],
    }

    response = client.put(
        f"/recorrencias/{criada['id']}",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 200

    despesas = client.get(
        "/despesas",
        headers=headers,
    )

    assert despesas.status_code == 200

    assert len(despesas.json()) == 1
    assert despesas.json()[0]["valor"] == 129.90


def test_nao_permitir_alterar_frequencia(headers):
    criada = criar_recorrencia(headers)

    payload = {
        "descricao": criada["descricao"],
        "valor": criada["valor"],
        "categoria": criada["categoria"],
        "tipo": criada["tipo"],
        "frequencia": "semanal",
        "data_inicio": criada["data_inicio"],
        "data_fim": criada["data_fim"],
        "ativa": criada["ativa"],
    }

    response = client.put(
        f"/recorrencias/{criada['id']}",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 400


# ==========================================
# TESTES UNITARIOS DE CALENDARIO
# ==========================================

@pytest.mark.parametrize(
    "atual,frequencia,inicio,esperada",
    [
        (
            date(2027, 1, 31),
            "mensal",
            date(2027, 1, 31),
            date(2027, 2, 28),
        ),
        (
            date(2027, 2, 28),
            "mensal",
            date(2027, 1, 31),
            date(2027, 3, 31),
        ),
        (
            date(2028, 1, 31),
            "mensal",
            date(2028, 1, 31),
            date(2028, 2, 29),
        ),
        (
            date(2026, 12, 28),
            "semanal",
            date(2026, 12, 28),
            date(2027, 1, 4),
        ),
        (
            date(2028, 2, 29),
            "anual",
            date(2028, 2, 29),
            date(2029, 2, 28),
        ),
        (
            date(2029, 2, 28),
            "anual",
            date(2028, 2, 29),
            date(2030, 2, 28),
        ),
        (
            date(2027, 12, 31),
            "mensal",
            date(2027, 1, 31),
            date(2028, 1, 31),
        ),
    ],
)
def test_calcular_proxima_data(
    atual,
    frequencia,
    inicio,
    esperada,
):
    resultado = calcular_proxima_data(
        atual,
        frequencia,
        inicio,
    )

    assert resultado == esperada


def test_frequencia_invalida_motor():
    with pytest.raises(ValueError):
        calcular_proxima_data(
            date(2027, 1, 1),
            "invalida",
            date(2027, 1, 1),
        )
