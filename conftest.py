import os

os.environ["SKIP_STARTUP_CHECKS"] = "1"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import Base, get_db
from main import app

get_settings.cache_clear()

settings = get_settings()

engine = create_engine(settings.test_database_url)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

PRODUTO_PADRAO = {
    "nome": "Camiseta Básica",
    "preco": 49.90,
    "estoque": 10,
    "ativo": True,
}


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def produto_existente(client: TestClient):
    response = client.post("/produtos", json=PRODUTO_PADRAO)
    assert response.status_code == 201
    return response.json()
