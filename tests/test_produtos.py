import pytest
from fastapi.testclient import TestClient

from app.models.produto import Produto
from conftest import TestingSessionLocal


def buscar_no_banco(produto_id: int) -> Produto | None:
    db = TestingSessionLocal()
    try:
        return db.query(Produto).filter(Produto.id == produto_id).first()
    finally:
        db.close()


def post_produto(client: TestClient, **campos):
    payload = {"nome": "Produto", "preco": 10.0, "estoque": 0, "ativo": True, **campos}
    return client.post("/produtos", json=payload)


# --- Create ---


def test_listar_produtos_banco_vazio(client: TestClient):
    response = client.get("/produtos")

    assert response.status_code == 200
    assert response.json() == []


def test_criar_produto_persiste_no_banco(client: TestClient):
    payload = {"nome": "Tênis Esportivo", "preco": 199.99, "estoque": 5, "ativo": True}

    response = client.post("/produtos", json=payload)
    produto = response.json()

    assert response.status_code == 201
    assert produto["id"] is not None

    no_banco = buscar_no_banco(produto["id"])
    assert no_banco.nome == payload["nome"]
    assert no_banco.preco == payload["preco"]


def test_criar_produto_aparece_na_listagem(client: TestClient):
    criado = post_produto(client, nome="Mochila Escolar", preco=89.90, estoque=3).json()
    produtos = client.get("/produtos").json()

    assert any(p["id"] == criado["id"] for p in produtos)


@pytest.mark.parametrize(
    "payload",
    [
        {"nome": "", "preco": 10.0},
        {"nome": "Produto", "preco": 0},
        {"nome": "Produto", "preco": -5.0},
        {"preco": 10.0},
        {"nome": "Produto"},
        {"nome": "Produto", "preco": "invalido"},
    ],
)
def test_criar_produto_payload_invalido_retorna_422(client: TestClient, payload: dict):
    assert client.post("/produtos", json=payload).status_code == 422


# --- Read ---


def test_buscar_produto_por_id_sucesso(client: TestClient, produto_existente: dict):
    response = client.get(f"/produtos/{produto_existente['id']}")

    assert response.status_code == 200
    assert response.json() == produto_existente


def test_buscar_produto_id_inexistente_retorna_404(client: TestClient):
    response = client.get("/produtos/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Produto não encontrado"


def test_listar_produtos_filtra_por_ativo(client: TestClient):
    post_produto(client, nome="Ativo", ativo=True)
    post_produto(client, nome="Inativo", preco=20.0, ativo=False)

    produtos = client.get("/produtos", params={"ativo": True}).json()

    assert len(produtos) == 1
    assert produtos[0]["nome"] == "Ativo"


def test_listar_produtos_filtra_por_nome(client: TestClient):
    post_produto(client, nome="Camiseta Premium", preco=79.90)
    post_produto(client, nome="Calça Jeans", preco=129.90)

    produtos = client.get("/produtos", params={"nome": "camiseta"}).json()

    assert len(produtos) == 1
    assert "Camiseta" in produtos[0]["nome"]


# --- Update (PATCH) ---


def test_atualizar_produto_parcial_retorna_200(client: TestClient, produto_existente: dict):
    response = client.patch(
        f"/produtos/{produto_existente['id']}",
        json={"preco": 59.90, "estoque": 25},
    )
    produto = response.json()

    assert response.status_code == 200
    assert produto["nome"] == produto_existente["nome"]
    assert produto["preco"] == 59.90
    assert produto["estoque"] == 25


def test_atualizar_produto_persiste_no_banco(client: TestClient, produto_existente: dict):
    produto_id = produto_existente["id"]

    client.patch(f"/produtos/{produto_id}", json={"nome": "Camiseta Premium", "ativo": False})

    no_banco = buscar_no_banco(produto_id)
    assert no_banco.nome == "Camiseta Premium"
    assert no_banco.ativo is False
    assert no_banco.preco == produto_existente["preco"]


def test_atualizar_produto_id_inexistente_retorna_404(client: TestClient):
    response = client.patch("/produtos/9999", json={"preco": 99.90})

    assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [{"nome": ""}, {"preco": 0}, {"preco": -10.0}, {"estoque": -1}],
)
def test_atualizar_produto_payload_invalido_retorna_422(
    client: TestClient, produto_existente: dict, payload: dict
):
    assert client.patch(f"/produtos/{produto_existente['id']}", json=payload).status_code == 422


# --- Update (PUT) ---


def test_substituir_produto_retorna_200(client: TestClient, produto_existente: dict):
    payload = {
        "nome": "Camiseta Nova Coleção",
        "preco": 79.90,
        "estoque": 50,
        "ativo": False,
    }

    response = client.put(f"/produtos/{produto_existente['id']}", json=payload)
    produto = response.json()

    assert response.status_code == 200
    assert produto == {"id": produto_existente["id"], **payload}


def test_substituir_produto_persiste_no_banco(client: TestClient, produto_existente: dict):
    produto_id = produto_existente["id"]
    payload = {"nome": "Boné Esportivo", "preco": 39.90, "estoque": 15, "ativo": True}

    client.put(f"/produtos/{produto_id}", json=payload)

    no_banco = buscar_no_banco(produto_id)
    assert no_banco.nome == payload["nome"]
    assert no_banco.preco == payload["preco"]
    assert no_banco.estoque == payload["estoque"]
    assert no_banco.ativo == payload["ativo"]


def test_substituir_produto_id_inexistente_retorna_404(client: TestClient):
    payload = {"nome": "Produto", "preco": 10.0, "estoque": 1, "ativo": True}

    assert client.put("/produtos/9999", json=payload).status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"nome": "", "preco": 10.0, "estoque": 0, "ativo": True},
        {"nome": "Produto", "preco": 0, "estoque": 0, "ativo": True},
        {"preco": 10.0, "estoque": 0, "ativo": True},
        {"nome": "Produto", "estoque": 0, "ativo": True},
    ],
)
def test_substituir_produto_payload_invalido_retorna_422(
    client: TestClient, produto_existente: dict, payload: dict
):
    assert client.put(f"/produtos/{produto_existente['id']}", json=payload).status_code == 422


# --- Delete ---


def test_deletar_produto_retorna_204(client: TestClient, produto_existente: dict):
    response = client.delete(f"/produtos/{produto_existente['id']}")

    assert response.status_code == 204
    assert response.content == b""


def test_deletar_produto_remove_do_banco(client: TestClient, produto_existente: dict):
    produto_id = produto_existente["id"]

    client.delete(f"/produtos/{produto_id}")

    assert client.get(f"/produtos/{produto_id}").status_code == 404


def test_deletar_produto_inexistente_retorna_404(client: TestClient):
    assert client.delete("/produtos/9999").status_code == 404


# --- Isolamento e extras ---


def test_isolamento_entre_testes(client: TestClient, produto_existente: dict):
    produtos = client.get("/produtos").json()

    assert len(produtos) == 1
    assert produtos[0]["id"] == produto_existente["id"]


def test_isolamento_novo_teste_comeca_com_banco_limpo(client: TestClient):
    assert client.get("/produtos").json() == []


def test_health_check(client: TestClient):
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
