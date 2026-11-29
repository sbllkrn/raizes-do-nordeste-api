import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database import Base, get_db
from app.infrastructure.seed import seed_database
from app.main import app

SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_database(db)
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200
    token = resp.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def test_01_login_sucesso_e_falha(client: TestClient):
    ok = client.post("/auth/login", json={"email": "karen@raizesdonordeste.com.br", "senha": "SenhaSegura@123"})
    assert ok.status_code == 200
    assert "accessToken" in ok.json()

    err = client.post("/auth/login", json={"email": "karen@raizesdonordeste.com.br", "senha": "errada"})
    assert err.status_code == 401
    assert err.json()["error"] == "NAO_AUTORIZADO"


def test_02_cadastro_usuario_e_ocultacao_senha(client: TestClient):
    resp = client.post(
        "/usuarios",
        json={
            "nome": "Francisca Souza",
            "email": "francisca@exemplo.com",
            "senha": "Senha@123",
            "consentimentoFidelidade": True,
            "versaoTermoLegal": "v1.0",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert "senha_hash" not in body
    assert "senha" not in body


def test_03_escopo_unidade_gerente_bloqueia_outra_filial(client: TestClient):
    headers_gerente = _login(client, "gerente@raizesdonordeste.com.br", "Gerente@123")
    resp = client.post(
        "/estoque/movimentacoes",
        headers=headers_gerente,
        json={"unidadeId": 2, "produtoId": 1, "tipo": "ENTRADA", "quantidade": 5, "motivo": "Teste filial"},
    )
    assert resp.status_code == 403
    assert resp.json()["error"] == "ACESSO_NEGADO"


def test_04_criar_pedido_exige_canal_valido(client: TestClient):
    headers = _login(client, "karen@raizesdonordeste.com.br", "SenhaSegura@123")
    resp = client.post(
        "/pedidos",
        headers=headers,
        json={
            "unidadeId": 1,
            "canalPedido": "WHATSAPP",
            "chaveIdempotencia": "idem-canal-inv",
            "itens": [{"produtoId": 1, "quantidade": 1}],
        },
    )
    assert resp.status_code == 422
    assert resp.json()["error"] == "ERRO_VALIDACAO"


def test_05_criar_pedido_com_descontos_em_ordem_e_baixa_estoque(client: TestClient):
    headers = _login(client, "karen@raizesdonordeste.com.br", "SenhaSegura@123")
    # 2x 24.90 = 49.80 | cupom NORDESTE10 (-5.00) -> 44.80 | 10 pontos (-1.00) -> 43.80
    resp = client.post(
        "/pedidos",
        headers=headers,
        json={
            "unidadeId": 1,
            "canalPedido": "TOTEM",
            "chaveIdempotencia": "idem-desc-01",
            "itens": [{"produtoId": 1, "quantidade": 2}],
            "codigoCupom": "NORDESTE10",
            "resgatarPontos": 10,
            "formaPagamento": "PIX",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "RECEBIDO"
    assert data["valorBruto"] == 49.80
    assert data["valorDesconto"] == 6.00
    assert data["valorFinal"] == 43.80

    cardapio = client.get("/unidades/1/cardapio", headers=headers).json()
    item_cuscuz = next(i for i in cardapio["items"] if i["produtoId"] == 1)
    assert item_cuscuz["quantidadeDisponivel"] == 16


def test_06_idempotencia_evita_duplicidade(client: TestClient):
    headers = _login(client, "karen@raizesdonordeste.com.br", "SenhaSegura@123")
    payload = {
        "unidadeId": 1,
        "canalPedido": "APP",
        "chaveIdempotencia": "idem-unica-99",
        "itens": [{"produtoId": 2, "quantidade": 1}],
        "formaPagamento": "PIX",
    }
    r1 = client.post("/pedidos", headers=headers, json=payload)
    r2 = client.post("/pedidos", headers=headers, json=payload)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["pedidoId"] == r2.json()["pedidoId"]


def test_07_bloqueio_estoque_insuficiente(client: TestClient):
    headers = _login(client, "karen@raizesdonordeste.com.br", "SenhaSegura@123")
    resp = client.post(
        "/pedidos",
        headers=headers,
        json={
            "unidadeId": 1,
            "canalPedido": "WEB",
            "chaveIdempotencia": "idem-sem-estoque",
            "itens": [{"produtoId": 1, "quantidade": 999}],
            "formaPagamento": "PIX",
        },
    )
    assert resp.status_code == 409
    assert resp.json()["error"] == "ESTOQUE_INSUFICIENTE"


def test_08_filtro_pedidos_por_canal(client: TestClient):
    headers = _login(client, "karen@raizesdonordeste.com.br", "SenhaSegura@123")
    client.post(
        "/pedidos",
        headers=headers,
        json={
            "unidadeId": 1,
            "canalPedido": "PICKUP",
            "chaveIdempotencia": "idem-pickup-1",
            "itens": [{"produtoId": 2, "quantidade": 1}],
        },
    )
    resp = client.get("/pedidos?canalPedido=PICKUP", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["total"] == 1
    assert resp.json()["items"][0]["canalPedido"] == "PICKUP"


def test_09_fluxo_status_e_transicao_invalida(client: TestClient):
    headers_cli = _login(client, "karen@raizesdonordeste.com.br", "SenhaSegura@123")
    pedido_id = client.post(
        "/pedidos",
        headers=headers_cli,
        json={
            "unidadeId": 1,
            "canalPedido": "TOTEM",
            "chaveIdempotencia": "idem-status-1",
            "itens": [{"produtoId": 2, "quantidade": 1}],
        },
    ).json()["pedidoId"]

    headers_ger = _login(client, "gerente@raizesdonordeste.com.br", "Gerente@123")
    invalido = client.patch(f"/pedidos/{pedido_id}/status", headers=headers_ger, json={"novoStatus": "ENTREGUE"})
    assert invalido.status_code == 409

    valido = client.patch(f"/pedidos/{pedido_id}/status", headers=headers_ger, json={"novoStatus": "EM_PREPARACAO"})
    assert valido.status_code == 200
    assert valido.json()["statusAtual"] == "EM_PREPARACAO"


def test_10_cancelamento_devolve_estoque_e_estorna_mock_e_simula_gateway(client: TestClient):
    headers = _login(client, "karen@raizesdonordeste.com.br", "SenhaSegura@123")
    pedido_id = client.post(
        "/pedidos",
        headers=headers,
        json={
            "unidadeId": 1,
            "canalPedido": "APP",
            "chaveIdempotencia": "idem-cancel-1",
            "itens": [{"produtoId": 1, "quantidade": 2}],
        },
    ).json()["pedidoId"]

    cancel = client.post(f"/pedidos/{pedido_id}/cancelar", headers=headers)
    assert cancel.status_code == 200
    assert cancel.json()["estoqueDevolvido"] is True
    assert cancel.json()["estorno"]["status"] == "ESTORNADO_MOCK"

    indisp = client.post(
        "/pagamentos/simular",
        headers=headers,
        json={"pedidoId": pedido_id, "formaPagamento": "CARTAO", "simularResultado": "INDISPONIVEL"},
    )
    assert indisp.status_code == 503
    assert indisp.json()["error"] == "GATEWAY_INDISPONIVEL"