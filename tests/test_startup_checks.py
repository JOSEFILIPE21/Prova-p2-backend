import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.core.startup_checks import (
    StartupError,
    executar_preflight,
    executar_verificacao_banco,
    executar_verificacoes_inicializacao,
    verificar_arquivo_env,
    verificar_conexao_banco,
    verificar_portas,
    verificar_urls,
)


@pytest.fixture
def settings():
    return get_settings()


def test_verificar_urls_validas(settings: Settings):
    assert verificar_urls(settings) == []


def test_verificar_urls_invalidas():
    config = Settings(
        database_url="mysql://localhost/db",
        test_database_url="sqlite:///test.db",
    )
    erros = verificar_urls(config)

    assert len(erros) == 2
    assert all("PostgreSQL" in erro for erro in erros)


def test_verificar_arquivo_env_existe():
    assert verificar_arquivo_env() == []


@patch("os.path.isfile", return_value=False)
def test_verificar_arquivo_env_ausente(_mock):
    avisos = verificar_arquivo_env()

    assert len(avisos) == 1
    assert ".env" in avisos[0]


@patch("app.core.startup_checks._porta_aberta", return_value=True)
def test_verificar_portas_em_uso(_mock, settings: Settings):
    avisos = verificar_portas(settings)

    assert len(avisos) == 2
    assert "5434" in avisos[0]
    assert "5433" in avisos[1]


@patch("app.core.startup_checks._porta_aberta", return_value=False)
def test_verificar_portas_livres(_mock, settings: Settings):
    assert verificar_portas(settings) == []


def test_verificar_conexao_banco_sucesso(settings: Settings):
    verificar_conexao_banco(settings.test_database_url)


def test_verificar_conexao_banco_falha():
    with pytest.raises(StartupError, match="Nao foi possivel conectar"):
        verificar_conexao_banco("postgresql://postgres:postgres@127.0.0.1:59999/inexistente")


@patch("app.core.startup_checks.verificar_conexao_banco")
@patch("app.core.startup_checks.verificar_portas", return_value=[])
@patch("app.core.startup_checks.verificar_arquivo_env", return_value=[])
def test_executar_verificacoes_inicializacao(
    _mock_env, _mock_portas, mock_conexao, settings: Settings
):
    executar_verificacoes_inicializacao(settings)
    mock_conexao.assert_called_once_with(settings.database_url)


def test_executar_verificacoes_inicializacao_url_invalida():
    config = Settings(database_url="mysql://x", test_database_url="postgresql://x")

    with pytest.raises(StartupError):
        executar_verificacoes_inicializacao(config)


@patch("os.system", return_value=0)
@patch("app.core.startup_checks.verificar_portas", return_value=[])
def test_executar_preflight_sucesso(_mock_portas, _mock_docker, settings: Settings):
    assert executar_preflight() == 0


@patch("os.system", return_value=1)
def test_executar_preflight_sem_docker(_mock_docker):
    assert executar_preflight() == 1


@patch("os.system", return_value=0)
def test_executar_preflight_urls_invalidas(_mock_docker):
    config_invalida = Settings(
        database_url="mysql://invalido",
        test_database_url="postgresql://postgres:postgres@127.0.0.1:5433/produtos_test",
    )

    with patch("app.config.get_settings", return_value=config_invalida):
        assert executar_preflight() == 1


@patch("app.core.startup_checks.verificar_conexao_banco")
def test_executar_verificacao_banco_sucesso(mock_conexao, settings: Settings):
    assert executar_verificacao_banco() == 0
    mock_conexao.assert_called_once()


@patch("app.core.startup_checks.verificar_conexao_banco", side_effect=StartupError("falhou"))
def test_executar_verificacao_banco_falha(_mock_conexao):
    assert executar_verificacao_banco() == 1


def test_lifespan_executa_verificacoes():
    with patch.dict(os.environ, {"SKIP_STARTUP_CHECKS": ""}, clear=False):
        os.environ.pop("SKIP_STARTUP_CHECKS", None)

        with patch("app.main.executar_verificacoes_inicializacao") as mock_check:
            from app.main import create_app

            app = create_app()
            with TestClient(app):
                pass

            mock_check.assert_called_once()


def test_handler_startup_error():
    import asyncio

    from starlette.requests import Request

    from app.main import create_app

    app = create_app()
    handler = app.exception_handlers[StartupError]

    request = Request({"type": "http", "method": "GET", "path": "/", "headers": []})

    async def run():
        return await handler(request, StartupError("Banco indisponivel"))

    response = asyncio.run(run())

    assert response.status_code == 503
    assert b"Banco indisponivel" in response.body


def test_redirect_raiz(client: TestClient):
    response = client.get("/", follow_redirects=False)

    assert response.status_code in (307, 302)
    assert response.headers["location"] == "/docs"
