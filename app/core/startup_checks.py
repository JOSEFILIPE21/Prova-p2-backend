import os
import socket
import sys
from urllib.parse import urlparse

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url

from app.config import Settings


class StartupError(Exception):
    """Erro que impede a API de subir com segurança."""


def _porta_aberta(host: str, port: int, timeout: float = 1.0) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex((host, port)) == 0


def verificar_arquivo_env() -> list[str]:
    avisos = []
    if not os.path.isfile(".env"):
        avisos.append("Arquivo .env nao encontrado. Copie de .env.example: copy .env.example .env")
    return avisos


def verificar_urls(settings: Settings) -> list[str]:
    erros = []

    for nome, url in (
        ("DATABASE_URL", settings.database_url),
        ("TEST_DATABASE_URL", settings.test_database_url),
    ):
        if not url.startswith("postgresql"):
            erros.append(f"{nome} precisa ser uma URL PostgreSQL valida.")

    return erros


def verificar_portas(settings: Settings) -> list[str]:
    avisos = []

    for nome, url in (
        ("desenvolvimento", settings.database_url),
        ("testes", settings.test_database_url),
    ):
        host = urlparse(url).hostname or "127.0.0.1"
        port = urlparse(url).port

        if port and _porta_aberta(host, port):
            avisos.append(
                f"Porta {port} ({nome}) ja esta em uso em {host}. "
                "Pode ser o Docker ou outro PostgreSQL local."
            )

    return avisos


def verificar_conexao_banco(url: str, *, timeout: int = 5) -> None:
    engine: Engine | None = None

    try:
        engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": timeout})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        parsed = make_url(url)
        host = parsed.host or "localhost"
        port = parsed.port or 5432
        database = parsed.database or "?"

        raise StartupError(
            f"Nao foi possivel conectar ao banco '{database}' em {host}:{port}. "
            f"Verifique se o Docker esta rodando (docker-compose up -d db). "
            f"Detalhe: {exc.__class__.__name__}"
        ) from exc
    finally:
        if engine is not None:
            engine.dispose()


def executar_verificacoes_inicializacao(settings: Settings) -> None:
    erros = verificar_urls(settings)
    if erros:
        raise StartupError(" ".join(erros))

    avisos = verificar_arquivo_env() + verificar_portas(settings)
    for aviso in avisos:
        print(f"[aviso] {aviso}")

    verificar_conexao_banco(settings.database_url)


def executar_preflight() -> int:
    """Checagens antes de subir o Docker."""
    print("== Pre-flight: ambiente ==")

    avisos = verificar_arquivo_env()
    for aviso in avisos:
        print(f"[aviso] {aviso}")

    if os.system("docker info >nul 2>&1") != 0:
        print("[erro] Docker nao esta rodando. Abra o Docker Desktop e tente novamente.")
        return 1

    print("[ok] Docker esta rodando")

    from app.config import get_settings

    settings = get_settings()
    erros = verificar_urls(settings)

    if erros:
        for erro in erros:
            print(f"[erro] {erro}")
        return 1

    for aviso in verificar_portas(settings):
        print(f"[aviso] {aviso}")

    print("[ok] Variaveis de ambiente validas")
    return 0


def executar_verificacao_banco() -> int:
    """Checagens depois que o banco Docker ja subiu."""
    print("== Pre-flight: banco de dados ==")

    from app.config import get_settings

    settings = get_settings()

    try:
        verificar_conexao_banco(settings.database_url)
    except StartupError as exc:
        print(f"[erro] {exc}")
        return 1

    print(f"[ok] Conectado em {settings.database_url}")
    return 0


if __name__ == "__main__":
    comando = sys.argv[1] if len(sys.argv) > 1 else "all"

    if comando == "preflight":
        sys.exit(executar_preflight())
    if comando == "database":
        sys.exit(executar_verificacao_banco())

    sys.exit(executar_preflight() or executar_verificacao_banco())
