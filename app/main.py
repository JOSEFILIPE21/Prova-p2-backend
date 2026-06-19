import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette import status

from app.api.routes.produtos import router as produtos_router
from app.config import get_settings
from app.core.exceptions import ProdutoNaoEncontradoError
from app.core.startup_checks import StartupError, executar_verificacoes_inicializacao
from app.database import get_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not os.getenv("SKIP_STARTUP_CHECKS"):
        settings = get_settings()
        executar_verificacoes_inicializacao(settings)
        print("[ok] Verificacoes de inicializacao concluidas")

    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="API REST para gerenciamento de catálogo de produtos.",
        lifespan=lifespan,
    )

    @app.exception_handler(ProdutoNaoEncontradoError)
    async def produto_nao_encontrado(_: Request, __: ProdutoNaoEncontradoError):
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "Produto não encontrado"},
        )

    @app.exception_handler(StartupError)
    async def erro_de_inicializacao(_: Request, exc: StartupError):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc)},
        )

    @app.get("/health", tags=["Sistema"])
    def health_check(db: Session = Depends(get_db)):
        db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "service": settings.app_name,
            "database": "connected",
        }

    @app.get("/", include_in_schema=False)
    def inicio():
        return RedirectResponse(url="/docs")

    app.include_router(produtos_router)

    return app
